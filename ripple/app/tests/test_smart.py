"""Smart-device control, tested against loopback fakes (no real bulb or air-conditioner).

Covers each protocol's discovery and switching, timeouts and garbage, and the
safety rules: nothing is switched unless enrolled, `apply` is edge-triggered,
and the enrolment file holds only ids and names.
"""
from __future__ import annotations

import json
import socket
import threading
import time
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ripple.aux_port import AuxPort
from ripple.engine import Engine
from ripple.server import Recorder, create_app
from ripple.smart import Registry
from ripple.smart_protocols import DaikinProtocol, Device, WizProtocol, YeelightProtocol
from ripple.sources import Source

FAST_S = 0.3
LOOPBACK = "127.0.0.1"
Reply = Callable[[bytes], bytes | None]


# ---------------------------------------------------------------- loopback fakes

class UdpFake:
    """A UDP device on 127.0.0.1 that answers each datagram with `reply(payload)`."""

    def __init__(self, reply: Reply) -> None:
        self.received: list[bytes] = []
        self._reply = reply
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.bind((LOOPBACK, 0))
        self._sock.settimeout(0.05)
        self.port = self._sock.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                data, address = self._sock.recvfrom(4096)
            except OSError:
                continue
            self.received.append(data)
            answer = self._reply(data)
            if answer is not None:
                self._sock.sendto(answer, address)

    def close(self) -> None:
        self._stop.set()
        self._thread.join(1)
        self._sock.close()


class TcpFake:
    """A Yeelight-style TCP device: reads one line per connection, sends `answer`, hangs up."""

    def __init__(self, answer: bytes) -> None:
        self.received: list[bytes] = []
        self._answer = answer
        self._server = socket.create_server((LOOPBACK, 0))
        self._server.settimeout(0.05)
        self.port = self._server.getsockname()[1]
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._server.accept()
            except OSError:
                continue
            with conn:
                conn.settimeout(1)
                data = b""
                while not data.endswith(b"\r\n"):
                    chunk = conn.recv(1024)
                    if not chunk:
                        break
                    data += chunk
                self.received.append(data)
                conn.sendall(self._answer)

    def close(self) -> None:
        self._stop.set()
        self._thread.join(1)
        self._server.close()


class DaikinHttpFake:
    """A Daikin adapter's HTTP API on 127.0.0.1, recording every request path."""

    def __init__(self, control: str, set_answer: str = "ret=OK,adv=") -> None:
        self.paths: list[str] = []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                fake.paths.append(self.path)
                body = control if self.path.startswith("/aircon/get_control_info") else set_answer
                payload = body.encode("ascii")
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args: object) -> None:
                pass

        self._server = ThreadingHTTPServer((LOOPBACK, 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, args=(0.05,), daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()


@pytest.fixture
def fakes() -> Iterator[list]:
    created: list = []
    yield created
    for fake in created:
        fake.close()


def dead_port(kind: int) -> int:
    """A loopback port with nothing listening on it."""
    with socket.socket(socket.AF_INET, kind) as sock:
        sock.bind((LOOPBACK, 0))
        return sock.getsockname()[1]


def device(kind: str, port: int, device_id: str | None = None) -> Device:
    category = "aircon" if kind == "daikin" else "light"
    return Device(id=device_id or f"{kind}:aabbccddeeff", kind=kind, category=category,
                  name="test", host=LOOPBACK, model="", is_on=None, port=port)


# ---------------------------------------------------------------- WiZ

WIZ_PILOT = b'{"method":"getPilot","env":"pro","result":{"mac":"A8BB50AABBCC","rssi":-61,"state":true,"dimming":80}}'


def test_wiz_discovery_parses_bulb_answer_into_device(fakes: list) -> None:
    fake = UdpFake(lambda _data: WIZ_PILOT)
    fakes.append(fake)
    protocol = WizProtocol(port=fake.port, broadcast_address=LOOPBACK)

    found = protocol.discover(FAST_S)

    assert fake.received == [b'{"method":"getPilot","params":{}}']
    assert found == [Device(id="wiz:a8bb50aabbcc", kind="wiz", category="light", name="WiZ bulb aabbcc",
                            host=LOOPBACK, model="", is_on=True, port=fake.port)]


def test_wiz_set_power_sends_exact_setpilot_and_reports_success(fakes: list) -> None:
    fake = UdpFake(lambda _data: b'{"method":"setPilot","env":"pro","result":{"success":true}}')
    fakes.append(fake)

    ok = WizProtocol(timeout=FAST_S).set_power(device("wiz", fake.port), False)

    assert ok is True
    assert fake.received == [b'{"method":"setPilot","params":{"state":false}}']


def test_wiz_set_power_reports_failure_when_bulb_refuses(fakes: list) -> None:
    fake = UdpFake(lambda _data: b'{"method":"setPilot","result":{"success":false}}')
    fakes.append(fake)

    assert WizProtocol(timeout=FAST_S).set_power(device("wiz", fake.port), True) is False


def test_wiz_garbage_answers_give_no_devices_and_no_success(fakes: list) -> None:
    fake = UdpFake(lambda _data: b"\x00\xffnot json{")
    fakes.append(fake)
    protocol = WizProtocol(port=fake.port, broadcast_address=LOOPBACK, timeout=FAST_S)

    assert protocol.discover(FAST_S) == []
    assert protocol.set_power(device("wiz", fake.port), True) is False


def test_wiz_silence_and_dead_ports_time_out_quickly_without_raising(fakes: list) -> None:
    silent = UdpFake(lambda _data: None)
    fakes.append(silent)
    protocol = WizProtocol(port=dead_port(socket.SOCK_DGRAM), broadcast_address=LOOPBACK, timeout=FAST_S)
    started = time.monotonic()

    found = protocol.discover(FAST_S)
    ok_silent = protocol.set_power(device("wiz", silent.port), True)
    ok_dead = protocol.set_power(device("wiz", dead_port(socket.SOCK_DGRAM)), True)

    assert (found, ok_silent, ok_dead) == ([], False, False)
    assert time.monotonic() - started < 3.0
    assert len(silent.received) == 2                      # one retry, then give up


# ---------------------------------------------------------------- Yeelight

def yeelight_answer(tcp_port: int) -> bytes:
    return ("HTTP/1.1 200 OK\r\nCache-Control: max-age=3600\r\nDate: \r\nExt: \r\n"
            f"Location: yeelight://127.0.0.1:{tcp_port}\r\nServer: POSIX UPnP/1.0 YGLC/1\r\n"
            "id: 0x000000000015243f\r\nmodel: color\r\nfw_ver: 18\r\npower: off\r\n"
            "bright: 100\r\nname: Desk\r\n").encode("ascii")


def test_yeelight_discovery_parses_search_answer_into_device(fakes: list) -> None:
    fake = UdpFake(lambda _data: yeelight_answer(55443))
    fakes.append(fake)
    protocol = YeelightProtocol(port=fake.port, multicast_address=LOOPBACK)

    found = protocol.discover(FAST_S)

    assert fake.received == [b'M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1982\r\n'
                             b'MAN: "ssdp:discover"\r\nST: wifi_bulb\r\n']
    assert found == [Device(id="yeelight:0x000000000015243f", kind="yeelight", category="light",
                            name="Desk", host=LOOPBACK, model="color", is_on=False, port=55443)]


def test_yeelight_set_power_sends_exact_line_and_skips_props_notice(fakes: list) -> None:
    fake = TcpFake(b'{"method":"props","params":{"power":"on"}}\r\n{"id":1,"result":["ok"]}\r\n')
    fakes.append(fake)

    ok = YeelightProtocol(timeout=FAST_S).set_power(device("yeelight", fake.port, "yeelight:0x1"), True)

    assert ok is True
    assert fake.received == [b'{"id":1,"method":"set_power","params":["on","smooth",500]}\r\n']


def test_yeelight_set_power_reports_failure_on_error_or_garbage(fakes: list) -> None:
    refusing = TcpFake(b'{"id":1,"error":{"code":-1,"message":"unsupported method"}}\r\n')
    garbage = TcpFake(b"nonsense\r\n")
    fakes.extend([refusing, garbage])
    protocol = YeelightProtocol(timeout=FAST_S)

    assert protocol.set_power(device("yeelight", refusing.port, "yeelight:0x1"), False) is False
    assert protocol.set_power(device("yeelight", garbage.port, "yeelight:0x1"), False) is False


def test_yeelight_unreachable_bulb_and_silent_search_return_false_and_empty() -> None:
    protocol = YeelightProtocol(port=dead_port(socket.SOCK_DGRAM), multicast_address=LOOPBACK,
                                timeout=FAST_S)

    assert protocol.discover(FAST_S) == []
    assert protocol.set_power(device("yeelight", dead_port(socket.SOCK_STREAM), "yeelight:0x1"), True) is False


# ---------------------------------------------------------------- Daikin

DAIKIN_BASIC = (b"ret=OK,type=aircon,reg=eu,dst=1,ver=1_2_51,rev=D3A0C9F,pow=0,err=0,location=0,"
                b"name=%4c%69%76%69%6e%67,icon=0,method=home only,port=30050,id=,pw=,lpw_flag=0,"
                b"adp_kind=3,pv=2,cpv=2,cpv_minor=00,led=1,en_setzone=1,mac=A408EACC91D4,adp_mode=run")
DAIKIN_CONTROL = "ret=OK,pow=1,mode=3,adv=,stemp=24.0,shum=0,dt1=25.0,f_rate=A,f_dir=0,b_mode=3"


def test_daikin_discovery_decodes_name_and_power(fakes: list) -> None:
    fake = UdpFake(lambda _data: DAIKIN_BASIC)
    fakes.append(fake)
    protocol = DaikinProtocol(port=fake.port, broadcast_address=LOOPBACK, reply_port=0, http_port=8080)

    found = protocol.discover(FAST_S)

    assert fake.received == [b"DAIKIN_UDP/common/basic_info"]
    assert found == [Device(id="daikin:a408eacc91d4", kind="daikin", category="aircon", name="Living",
                            host=LOOPBACK, model="aircon", is_on=False, port=8080)]


def test_daikin_set_power_changes_only_pow_and_reports_success(fakes: list) -> None:
    fake = DaikinHttpFake(DAIKIN_CONTROL)
    fakes.append(fake)

    ok = DaikinProtocol(timeout=FAST_S).set_power(device("daikin", fake.port), False)

    assert ok is True
    assert fake.paths == ["/aircon/get_control_info",
                          "/aircon/set_control_info?pow=0&mode=3&stemp=24.0&shum=0&f_rate=A&f_dir=0"]


def test_daikin_set_power_reports_failure_when_adapter_refuses(fakes: list) -> None:
    fake = DaikinHttpFake(DAIKIN_CONTROL, set_answer="ret=PARAM NG,msg=404 Not Found")
    fakes.append(fake)

    assert DaikinProtocol(timeout=FAST_S).set_power(device("daikin", fake.port), True) is False


def test_daikin_garbage_control_info_sends_nothing(fakes: list) -> None:
    fake = DaikinHttpFake("<html>login</html>")
    fakes.append(fake)

    ok = DaikinProtocol(timeout=FAST_S).set_power(device("daikin", fake.port), True)

    assert ok is False
    assert fake.paths == ["/aircon/get_control_info"]


def test_daikin_unreachable_and_garbage_search_return_false_and_empty(fakes: list) -> None:
    fake = UdpFake(lambda _data: b"ret=OK,type=aircon,mac=nope")
    fakes.append(fake)
    protocol = DaikinProtocol(port=fake.port, broadcast_address=LOOPBACK, reply_port=0, timeout=FAST_S)

    assert protocol.discover(FAST_S) == []
    assert protocol.set_power(device("daikin", dead_port(socket.SOCK_STREAM)), True) is False


# ---------------------------------------------------------------- registry and safety rules

MINE = Device("wiz:aaaaaaaaaaaa", "wiz", "light", "My lamp", LOOPBACK, "", True)
THEIRS = Device("wiz:bbbbbbbbbbbb", "wiz", "light", "Neighbour lamp", LOOPBACK, "", True)


class FakeProtocol:
    """Stands in for the network: canned discovery, recorded switch calls."""

    kind = "wiz"

    def __init__(self, devices: list[Device], ok: bool = True, delay_s: float = 0.0) -> None:
        self.devices, self.ok, self.delay_s = devices, ok, delay_s
        self.calls: list[tuple[str, bool]] = []
        self.scans = 0

    def discover(self, timeout: float) -> list[Device]:
        self.scans += 1
        return list(self.devices)

    def set_power(self, device: Device, on: bool) -> bool:
        time.sleep(self.delay_s)
        self.calls.append((device.id, on))
        return self.ok


@pytest.fixture
def registry_parts(tmp_path: Path) -> Iterator[tuple[Registry, FakeProtocol, Path]]:
    protocol = FakeProtocol([MINE, THEIRS])
    path = tmp_path / "devices.json"
    registry = Registry(path, protocols=[protocol], scan_timeout=FAST_S)
    yield registry, protocol, path
    registry.close()


def test_scan_lists_every_device_but_switches_nothing(registry_parts) -> None:
    registry, protocol, path = registry_parts

    registry.scan(FAST_S)
    rows = registry.devices()

    assert {row["id"] for row in rows} == {MINE.id, THEIRS.id}
    assert not any(row["enrolled"] for row in rows)
    assert protocol.calls == [] and not path.exists() and registry.enabled is False


def test_registry_refuses_to_switch_a_device_that_is_not_enrolled(registry_parts) -> None:
    registry, protocol, _ = registry_parts
    registry.scan(FAST_S)

    ok = registry.set_power(THEIRS.id, False)

    assert ok is False
    assert protocol.calls == []


def test_enroll_rejects_an_id_never_seen_in_a_scan(registry_parts) -> None:
    registry, _, path = registry_parts

    assert registry.enroll("wiz:cccccccccccc", True) is False
    assert not path.exists()


def test_apply_is_edge_triggered_and_touches_only_enrolled_devices(registry_parts) -> None:
    registry, protocol, _ = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)
    registry.set_enabled(True)

    for room_on in (True, True, False, False, False, True, True):
        registry.apply(room_on)
    registry.wait_idle()

    assert protocol.calls == [(MINE.id, False), (MINE.id, True)]
    rows = {row["id"]: row for row in registry.devices()}
    assert rows[MINE.id]["last"]["action"] == "on" and rows[MINE.id]["last"]["ok"] is True
    assert rows[THEIRS.id]["last"] is None


def test_apply_does_nothing_while_the_master_switch_is_off(registry_parts) -> None:
    registry, protocol, _ = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)

    for room_on in (True, False, True, False):
        registry.apply(room_on)
    registry.wait_idle()

    assert protocol.calls == []


def test_apply_returns_at_once_while_a_slow_device_is_switched(tmp_path: Path) -> None:
    protocol = FakeProtocol([MINE], delay_s=0.5)
    registry = Registry(tmp_path / "devices.json", protocols=[protocol])
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)
    registry.set_enabled(True)
    registry.apply(True)

    started = time.monotonic()
    registry.apply(False)
    elapsed = time.monotonic() - started
    pending = registry.devices()[0]["last"]
    registry.wait_idle()
    registry.close()

    assert elapsed < 0.1
    assert pending["ok"] is None and pending["action"] == "off"
    assert protocol.calls == [(MINE.id, False)]


def test_enrolment_persists_to_the_file_and_reloads(registry_parts, tmp_path: Path) -> None:
    registry, _, path = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)

    reloaded = Registry(path, protocols=[FakeProtocol([])])
    rows = reloaded.devices()
    reloaded.close()

    assert reloaded.is_enrolled(MINE.id) and not reloaded.is_enrolled(THEIRS.id)
    assert rows == [{"id": MINE.id, "kind": "wiz", "category": "light", "name": "My lamp", "host": None,
                     "model": "", "is_on": None, "port": 0, "enrolled": True, "online": False, "last": None}]


def test_devices_file_contains_only_ids_and_names(registry_parts) -> None:
    registry, _, path = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)
    registry.enroll(THEIRS.id, True)
    registry.enroll(THEIRS.id, False)

    saved = json.loads(path.read_text(encoding="utf-8"))

    assert saved == {"enrolled": [{"id": MINE.id, "name": "My lamp"}]}


def test_unenrolled_device_is_no_longer_switched(registry_parts) -> None:
    registry, protocol, _ = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)
    registry.enroll(MINE.id, False)

    assert registry.set_power(MINE.id, True) is False
    assert protocol.calls == []


def test_reloaded_registry_rescans_before_switching_an_enrolled_device(registry_parts) -> None:
    registry, _, path = registry_parts
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)
    protocol = FakeProtocol([MINE, THEIRS])
    reloaded = Registry(path, protocols=[protocol], scan_timeout=FAST_S)
    reloaded.set_enabled(True)

    reloaded.apply(True)
    reloaded.apply(False)
    reloaded.wait_idle()
    reloaded.close()

    assert protocol.scans == 1
    assert protocol.calls == [(MINE.id, False)]


def test_failed_switch_is_reported_and_recorded(tmp_path: Path) -> None:
    registry = Registry(tmp_path / "devices.json", protocols=[FakeProtocol([MINE], ok=False)])
    registry.scan(FAST_S)
    registry.enroll(MINE.id, True)

    ok = registry.set_power(MINE.id, True)
    last = registry.devices()[0]["last"]
    registry.close()

    assert ok is False
    assert last["ok"] is False and last["action"] == "on" and last["reason"] == "test"


def test_broken_devices_file_enrols_nothing(tmp_path: Path) -> None:
    path = tmp_path / "devices.json"
    path.write_text('{"enrolled": [{"id": "not-an-id"}, 5, {"id": "wiz:aaaaaaaaaaaa", "name": "x"}', "utf-8")

    registry = Registry(path, protocols=[FakeProtocol([])])
    registry.close()

    assert registry.devices() == []


# ---------------------------------------------------------------- server endpoints

class FakeSerial:
    def __init__(self) -> None:
        self.written: list[bytes] = []

    def write(self, data: bytes) -> int:
        self.written.append(data)
        return len(data)

    def close(self) -> None:
        pass


def make_client(tmp_path: Path, aux: AuxPort | None = None) -> tuple[TestClient, FakeProtocol, Registry]:
    protocol = FakeProtocol([MINE, THEIRS])
    registry = Registry(tmp_path / "devices.json", protocols=[protocol])
    app = create_app(Engine(source_name="sim"), Source(), Recorder(tmp_path), registry, aux)
    return TestClient(app), protocol, registry        # no `with`: the board pump is not started


def test_device_endpoints_enforce_enrolment_and_master_switch(tmp_path: Path) -> None:
    client, protocol, registry = make_client(tmp_path)

    scanned = client.post("/api/devices/scan").json()
    refused = client.post("/api/devices/test", json={"id": THEIRS.id, "on": False}).json()
    enrolled = client.post("/api/devices/enroll", json={"id": MINE.id, "enrolled": True}).json()
    tested = client.post("/api/devices/test", json={"id": MINE.id, "on": False}).json()
    enabled_before = registry.enabled
    enabled = client.post("/api/devices/enable", json={"on": True}).json()
    bad_id = client.post("/api/devices/enroll", json={"id": "../etc", "enrolled": True})
    registry.close()

    assert scanned["success"] is True and len(scanned["data"]) == 2
    assert refused == {"success": False, "data": {"id": THEIRS.id, "on": False},
                       "error": "device is not enrolled; only enrolled devices are ever switched"}
    assert enrolled["success"] is True and tested["success"] is True
    assert enabled_before is False and enabled["data"] == {"enabled": True}
    assert bad_id.status_code == 422
    assert protocol.calls == [(MINE.id, False)]


def test_ir_endpoint_without_aux_port_fails_clearly(tmp_path: Path) -> None:
    client, _, registry = make_client(tmp_path)

    answer = client.post("/api/ir", json={"action": "learn_off"}).json()
    invalid = client.post("/api/ir", json={"action": "blast_everything"})
    registry.close()

    assert answer["success"] is False and "--aux" in answer["error"]
    assert invalid.status_code == 422


def test_ir_endpoint_writes_the_command_line_to_the_aux_port(tmp_path: Path) -> None:
    serial_port = FakeSerial()
    client, _, registry = make_client(tmp_path, AuxPort("COM99", opener=lambda _port: serial_port))

    answer = client.post("/api/ir", json={"action": "send_off"}).json()
    registry.close()

    assert answer == {"success": True, "data": {"line": "ir send off"}, "error": None}
    assert serial_port.written == [b"ir send off\n"]


def test_aux_port_reports_failure_when_the_port_cannot_open() -> None:
    def refuse(_port: str) -> FakeSerial:
        raise OSError("could not open port")

    assert AuxPort("COM99", opener=refuse).send("ir learn on") is False


# ---------- infrared node replies ----------

class _FakeNodePort:
    """Stands in for the infrared node's serial port: returns queued bytes."""

    def __init__(self, chunks: list[bytes]) -> None:
        self._chunks = list(chunks)

    @property
    def in_waiting(self) -> int:
        return len(self._chunks[0]) if self._chunks else 0

    def read(self, size: int) -> bytes:
        return self._chunks.pop(0) if self._chunks else b""

    def write(self, data: bytes) -> int:
        return len(data)

    def close(self) -> None:
        pass


def test_aux_port_returns_infrared_reports_and_ignores_other_lines():
    # Arrange: a stats line, a report split across two reads, and junk
    from ripple.aux_port import AuxPort
    chunks = [b'{"ev":"stat","ms":1}\n{"ev":"ir","what":"lea', b'rned","slot":"off","len":292}\nnoise\n']
    port = AuxPort("FAKE", opener=lambda _name: _FakeNodePort(chunks))
    assert port.open()

    # Act
    first = port.read_events()
    second = port.read_events()

    # Assert
    assert first == []
    assert second == [{"ev": "ir", "what": "learned", "slot": "off", "len": 292}]


def test_aux_port_read_is_empty_when_the_port_is_closed():
    from ripple.aux_port import AuxPort
    port = AuxPort("FAKE", opener=lambda _name: (_ for _ in ()).throw(OSError("gone")))
    assert port.read_events() == []
