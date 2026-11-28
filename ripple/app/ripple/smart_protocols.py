"""Local-network smart devices: find them and switch them. No accounts, no cloud.

Three unauthenticated LAN protocols are spoken here:

    WiZ bulbs        JSON over UDP, port 38899
    Yeelight bulbs   SSDP-style search on 239.255.255.250:1982, JSON lines over TCP
                     ("LAN control" must be switched on in the Yeelight app)
    Daikin adapters  UDP search on port 30050, plain HTTP control (BRP069-type)

Discovery only lists devices. Whether a device may be switched is decided by
`smart.Registry`, which refuses anything the owner has not enrolled.
Every network call is short, never raises, and answers [] or False on trouble.
"""
from __future__ import annotations

import http.client
import ipaddress
import json
import logging
import re
import socket
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Literal, Protocol

log = logging.getLogger("ripple.smart")

NET_TIMEOUT_S = 1.0
MAX_REPLY = 4096
MAX_NAME = 40
BROADCAST = "255.255.255.255"
WIZ_PORT = 38899
YEELIGHT_ADDRESS = "239.255.255.250"
YEELIGHT_PORT = 1982
DAIKIN_PORT = 30050
DAIKIN_REPLY_PORT = 30000       # adapters are known to answer searches sent from this port
HTTP_PORT = 80

Kind = Literal["wiz", "yeelight", "daikin"]
Category = Literal["light", "aircon"]
CATEGORY_BY_KIND: dict[str, str] = {"wiz": "light", "yeelight": "light", "daikin": "aircon"}
DEVICE_ID_RE = re.compile(r"^(?:(?:wiz|daikin):[0-9a-f]{12}|yeelight:0x[0-9a-f]{1,16})$")
MAC_RE = re.compile(r"^[0-9a-fA-F]{12}$")
YEELIGHT_ID_RE = re.compile(r"^0x[0-9a-fA-F]{1,16}$")
LOCATION_RE = re.compile(r"^yeelight://([0-9.]{7,15}):(\d{1,5})$")

WIZ_SEARCH = b'{"method":"getPilot","params":{}}'
YEELIGHT_SEARCH = (b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1982\r\n'
                   b'MAN: "ssdp:discover"\r\nST: wifi_bulb\r\n')
DAIKIN_SEARCH = b"DAIKIN_UDP/common/basic_info"
DAIKIN_KEPT = ("mode", "stemp", "shum", "f_rate", "f_dir")   # re-sent unchanged; only pow changes


@dataclass(frozen=True)
class Device:
    """One device seen on the network. `port` is the control port (0 means the protocol default)."""

    id: str
    kind: Kind
    category: Category
    name: str
    host: str
    model: str
    is_on: bool | None
    port: int = 0


class SmartProtocol(Protocol):
    kind: str

    def discover(self, timeout: float) -> list[Device]: ...

    def set_power(self, device: Device, on: bool) -> bool: ...


# ---------------------------------------------------------------- shared helpers

def compact_json(value: object) -> bytes:
    return json.dumps(value, separators=(",", ":")).encode("ascii")


def parse_json(data: bytes) -> dict | None:
    try:
        value = json.loads(data.decode("utf-8", "replace"))
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def clean_name(text: str, fallback: str) -> str:
    printable = "".join(ch for ch in text if ch.isprintable()).strip()
    return printable[:MAX_NAME] or fallback


def is_ipv4(text: str) -> bool:
    try:
        return isinstance(ipaddress.ip_address(text), ipaddress.IPv4Address)
    except ValueError:
        return False


def unique(devices: list[Device | None]) -> list[Device]:
    """Drop failed parses and repeated answers, keeping the first answer per id."""
    seen: dict[str, Device] = {}
    for device in devices:
        if device is not None and device.id not in seen:
            seen = {**seen, device.id: device}
    return list(seen.values())


def _udp_socket(bind_port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
        sock.bind(("", bind_port))
        return sock
    except OSError:
        sock.close()
        raise


def _open_search_socket(bind_port: int) -> socket.socket | None:
    try:
        return _udp_socket(bind_port)
    except OSError as error:
        if bind_port == 0:
            log.warning("could not open a UDP socket: %s", error)
            return None
        log.warning("UDP port %d unavailable (%s); searching from a free port", bind_port, error)
        return _open_search_socket(0)


def _gather(sock: socket.socket, timeout: float) -> list[tuple[bytes, str]]:
    replies: list[tuple[bytes, str]] = []
    deadline = time.monotonic() + timeout
    while (left := deadline - time.monotonic()) > 0:
        sock.settimeout(left)
        try:
            data, address = sock.recvfrom(MAX_REPLY)
        except TimeoutError:
            break
        except ConnectionResetError:    # Windows reports an ICMP "port unreachable" this way
            continue
        except OSError as error:
            log.warning("search interrupted: %s", error)
            break
        replies = [*replies, (data, address[0])]
    return replies


def udp_search(payload: bytes, target: tuple[str, int], timeout: float,
               bind_port: int = 0) -> list[tuple[bytes, str]]:
    """Send one datagram (broadcast or multicast) and collect every `(answer, sender)` until `timeout`."""
    sock = _open_search_socket(bind_port)
    if sock is None:
        return []
    with sock:
        try:
            sock.sendto(payload, target)
        except OSError as error:
            log.warning("could not send search to %s:%d: %s", target[0], target[1], error)
            return []
        return _gather(sock, timeout)


def udp_request(payload: bytes, target: tuple[str, int], timeout: float) -> bytes | None:
    """Send one datagram to one device and wait for its answer."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.connect(target)
            sock.send(payload)
            return sock.recv(MAX_REPLY)
    except OSError as error:            # timeouts, unreachable hosts, Windows ICMP resets
        log.warning("no answer from %s:%d: %s", target[0], target[1], error)
        return None


# ---------------------------------------------------------------- WiZ

class WizProtocol:
    """Philips WiZ bulbs: unauthenticated JSON datagrams on port 38899."""

    kind = "wiz"

    def __init__(self, port: int = WIZ_PORT, broadcast_address: str = BROADCAST,
                 timeout: float = NET_TIMEOUT_S, attempts: int = 2) -> None:
        self.port = port
        self.broadcast_address = broadcast_address
        self.timeout = timeout
        self.attempts = max(1, attempts)

    def discover(self, timeout: float) -> list[Device]:
        replies = udp_search(WIZ_SEARCH, (self.broadcast_address, self.port), timeout)
        return unique([self._parse(data, host) for data, host in replies])

    def _parse(self, data: bytes, host: str) -> Device | None:
        result = (parse_json(data) or {}).get("result")
        mac = result.get("mac") if isinstance(result, dict) else None
        if not isinstance(mac, str) or not MAC_RE.match(mac) or not is_ipv4(host):
            log.debug("ignoring WiZ answer from %s", host)
            return None
        state = result.get("state")
        return Device(id=f"wiz:{mac.lower()}", kind="wiz", category="light",
                      name=f"WiZ bulb {mac[-6:].lower()}", host=host, model="",
                      is_on=state if isinstance(state, bool) else None, port=self.port)

    def set_power(self, device: Device, on: bool) -> bool:
        payload = compact_json({"method": "setPilot", "params": {"state": bool(on)}})
        target = (device.host, device.port or self.port)
        for _ in range(self.attempts):          # UDP over Wi-Fi drops packets; setPilot is idempotent
            reply = udp_request(payload, target, self.timeout)
            if reply is not None:
                result = (parse_json(reply) or {}).get("result")
                return isinstance(result, dict) and result.get("success") is True
        return False


# ---------------------------------------------------------------- Yeelight

def parse_headers(text: str) -> dict[str, str]:
    pairs = (line.partition(":") for line in text.splitlines())
    return {key.strip().lower(): value.strip() for key, sep, value in pairs if sep}


class YeelightProtocol:
    """Yeelight bulbs with LAN control on: multicast search, then JSON lines over TCP."""

    kind = "yeelight"

    def __init__(self, port: int = YEELIGHT_PORT, multicast_address: str = YEELIGHT_ADDRESS,
                 timeout: float = NET_TIMEOUT_S) -> None:
        self.port = port
        self.multicast_address = multicast_address
        self.timeout = timeout

    def discover(self, timeout: float) -> list[Device]:
        replies = udp_search(YEELIGHT_SEARCH, (self.multicast_address, self.port), timeout)
        return unique([self._parse(data) for data, _host in replies])

    @staticmethod
    def _parse(data: bytes) -> Device | None:
        headers = parse_headers(data.decode("ascii", "replace"))
        location = LOCATION_RE.match(headers.get("location", ""))
        bulb_id = headers.get("id", "")
        if location is None or not YEELIGHT_ID_RE.match(bulb_id) or not is_ipv4(location.group(1)):
            log.debug("ignoring Yeelight answer")
            return None
        port = int(location.group(2))
        if not 0 < port < 65536:
            return None
        return Device(id=f"yeelight:{bulb_id.lower()}", kind="yeelight", category="light",
                      name=clean_name(headers.get("name", ""), f"Yeelight {bulb_id[-4:].lower()}"),
                      host=location.group(1), model=clean_name(headers.get("model", ""), ""),
                      is_on={"on": True, "off": False}.get(headers.get("power", "")), port=port)

    def set_power(self, device: Device, on: bool) -> bool:
        command = compact_json({"id": 1, "method": "set_power",
                                "params": ["on" if on else "off", "smooth", 500]}) + b"\r\n"
        try:
            with socket.create_connection((device.host, device.port), timeout=self.timeout) as sock:
                sock.sendall(command)
                return self._confirmed(sock)
        except OSError as error:
            log.warning("Yeelight %s unreachable: %s", device.host, error)
            return False

    def _confirmed(self, sock: socket.socket) -> bool:
        """Read lines until the answer to command id 1; bulbs may send a 'props' notice first."""
        pending = b""
        deadline = time.monotonic() + self.timeout
        while (left := deadline - time.monotonic()) > 0 and len(pending) < MAX_REPLY:
            sock.settimeout(left)
            chunk = sock.recv(MAX_REPLY)
            if not chunk:
                break
            *lines, pending = (pending + chunk).split(b"\n")
            answers = [reply for reply in map(parse_json, lines) if reply and reply.get("id") == 1]
            if answers:
                return answers[0].get("result") == ["ok"]
        log.warning("Yeelight did not confirm the command")
        return False


# ---------------------------------------------------------------- Daikin

def parse_daikin(text: str) -> dict[str, str]:
    pairs = (item.partition("=") for item in text.strip().split(","))
    return {key.strip(): value.strip() for key, sep, value in pairs if sep}


class DaikinProtocol:
    """Daikin Wi-Fi adapters with the unauthenticated local HTTP API (BRP069-type)."""

    kind = "daikin"

    def __init__(self, port: int = DAIKIN_PORT, broadcast_address: str = BROADCAST,
                 reply_port: int = DAIKIN_REPLY_PORT, http_port: int = HTTP_PORT,
                 timeout: float = NET_TIMEOUT_S) -> None:
        self.port = port
        self.broadcast_address = broadcast_address
        self.reply_port = reply_port
        self.http_port = http_port
        self.timeout = timeout
        self._http = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # LAN only, never a proxy

    def discover(self, timeout: float) -> list[Device]:
        replies = udp_search(DAIKIN_SEARCH, (self.broadcast_address, self.port), timeout,
                             bind_port=self.reply_port)
        return unique([self._parse(data, host) for data, host in replies])

    def _parse(self, data: bytes, host: str) -> Device | None:
        fields = parse_daikin(data.decode("ascii", "replace"))
        mac = fields.get("mac", "")
        if fields.get("ret") != "OK" or not MAC_RE.match(mac) or not is_ipv4(host):
            log.debug("ignoring Daikin answer from %s", host)
            return None
        name = urllib.parse.unquote(fields.get("name", ""), errors="replace")
        return Device(id=f"daikin:{mac.lower()}", kind="daikin", category="aircon",
                      name=clean_name(name, f"Daikin {mac[-6:].lower()}"), host=host,
                      model=clean_name(fields.get("type", ""), ""),
                      is_on={"1": True, "0": False}.get(fields.get("pow", "")), port=self.http_port)

    def set_power(self, device: Device, on: bool) -> bool:
        base = f"http://{device.host}:{device.port or self.http_port}/aircon"
        current = parse_daikin(self._get(f"{base}/get_control_info") or "")
        if current.get("ret") != "OK" or any(key not in current for key in DAIKIN_KEPT):
            log.warning("Daikin %s gave no usable control info; not switching", device.host)
            return False
        query = urllib.parse.urlencode({"pow": "1" if on else "0",
                                        **{key: current[key] for key in DAIKIN_KEPT}})
        answer = self._get(f"{base}/set_control_info?{query}")
        return answer is not None and answer.startswith("ret=OK")

    def _get(self, url: str) -> str | None:
        try:
            with self._http.open(url, timeout=self.timeout) as response:
                return response.read(MAX_REPLY).decode("ascii", "replace").strip()
        except (OSError, ValueError, http.client.HTTPException) as error:
            log.warning("Daikin request %s failed: %s", url, error)
            return None
