"""Which smart devices Ripple may switch, and switching them when the room empties.

Safety rules, enforced here:
  * A scan only lists devices. On a shared network it will list other people's too.
  * Nothing is ever switched unless the owner has enrolled that device by its id.
    There is deliberately no "control everything found" option.
  * Automatic switching (`apply`) also needs the master switch, which starts off.

Enrolment is kept in a small JSON file holding only ids and names.
"""
from __future__ import annotations

import json
import logging
import os
import queue
import threading
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from .smart_protocols import (CATEGORY_BY_KIND, DEVICE_ID_RE, MAX_NAME, DaikinProtocol, Device,
                              SmartProtocol, WizProtocol, YeelightProtocol)

log = logging.getLogger("ripple.smart")

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "devices.json"
SCAN_TIMEOUT_S = 1.5
QUEUE_MAX = 64
CLOSE_WAIT_S = 2.0

Job = Callable[[], None]


def default_protocols() -> tuple[SmartProtocol, ...]:
    return (WizProtocol(), YeelightProtocol(), DaikinProtocol())


def load_enrolled(path: Path) -> dict[str, str]:
    """Read `{id: name}` from the enrolment file; a missing or broken file enrols nothing."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        log.warning("could not read %s (%s); no devices enrolled", path, error)
        return {}
    entries = raw.get("enrolled", []) if isinstance(raw, dict) else []
    valid = [entry for entry in entries if isinstance(entry, dict)
             and isinstance(entry.get("id"), str) and DEVICE_ID_RE.match(entry["id"])]
    return {entry["id"]: str(entry.get("name", ""))[:MAX_NAME] for entry in valid}


def save_enrolled(path: Path, enrolled: dict[str, str]) -> bool:
    body = {"enrolled": [{"id": device_id, "name": name} for device_id, name in sorted(enrolled.items())]}
    temporary = path.with_name(path.name + ".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(json.dumps(body, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, path)
        return True
    except OSError as error:
        log.error("could not save %s: %s", path, error)
        return False


def _safe_discover(protocol: SmartProtocol, timeout: float) -> list[Device]:
    try:
        return list(protocol.discover(timeout))
    except Exception:                   # one broken protocol must not hide the others
        log.exception("%s discovery failed", protocol.kind)
        return []


def _safe_set_power(protocol: SmartProtocol, device: Device, on: bool) -> bool:
    try:
        return bool(protocol.set_power(device, on))
    except Exception:
        log.exception("switching %s failed", device.id)
        return False


def _row(device_id: str, device: Device | None, enrolled: dict[str, str],
         online: frozenset[str], last: dict[str, dict]) -> dict:
    kind = device_id.partition(":")[0]
    known = asdict(device) if device is not None else {
        "id": device_id, "kind": kind, "category": CATEGORY_BY_KIND.get(kind, "light"),
        "name": enrolled.get(device_id) or device_id, "host": None, "model": "", "is_on": None, "port": 0}
    return {**known, "enrolled": device_id in enrolled, "online": device_id in online,
            "last": last.get(device_id)}


class Registry:
    """The last scan, the enrolled ids, and one background worker that does the switching."""

    def __init__(self, path: Path = DEFAULT_PATH, protocols: Sequence[SmartProtocol] | None = None,
                 scan_timeout: float = SCAN_TIMEOUT_S) -> None:
        chosen = tuple(protocols) if protocols is not None else default_protocols()
        self._path = Path(path)
        self._protocols: dict[str, SmartProtocol] = {protocol.kind: protocol for protocol in chosen}
        self._scan_timeout = scan_timeout
        self._lock = threading.Lock()
        self._found: dict[str, Device] = {}          # shared dicts are replaced, never edited
        self._online: frozenset[str] = frozenset()
        self._enrolled: dict[str, str] = load_enrolled(self._path)
        self._last: dict[str, dict] = {}
        self._enabled = False
        self._room_on: bool | None = None
        self._jobs: queue.Queue[Job | None] = queue.Queue(maxsize=QUEUE_MAX)
        self._worker = threading.Thread(target=self._work, name="smart-devices", daemon=True)
        self._worker.start()

    # ------------------------------------------------------------ owner actions

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, on: bool) -> None:
        """The master switch for automatic switching. Off until the owner turns it on."""
        self._enabled = bool(on)
        log.info("automatic device switching %s", "enabled" if on else "disabled")

    def is_enrolled(self, device_id: str) -> bool:
        return device_id in self._enrolled

    def scan(self, timeout: float = SCAN_TIMEOUT_S) -> list[Device]:
        """List what answers on the network. Never switches anything."""
        protocols = list(self._protocols.values())
        with ThreadPoolExecutor(max_workers=max(1, len(protocols))) as pool:
            batches = list(pool.map(lambda protocol: _safe_discover(protocol, timeout), protocols))
        fresh = {device.id: device for batch in batches for device in batch}
        with self._lock:
            kept = {key: device for key, device in self._found.items()
                    if key in self._enrolled and key not in fresh}     # remember enrolled ones gone quiet
            self._found = {**kept, **fresh}
            self._online = frozenset(fresh)
        log.info("scan found %d device(s)", len(fresh))
        return list(fresh.values())

    def enroll(self, device_id: str, enrolled: bool) -> bool:
        """Allow (or stop allowing) one device to be switched. Only devices seen in a scan can be enrolled."""
        with self._lock:
            if enrolled and device_id not in self._found:
                log.warning("cannot enrol %s: not seen in a scan", device_id)
                return False
            updated = ({**self._enrolled, device_id: self._found[device_id].name} if enrolled
                       else {key: name for key, name in self._enrolled.items() if key != device_id})
            if not save_enrolled(self._path, updated):
                return False
            self._enrolled = updated
        log.info("%s %s", "enrolled" if enrolled else "unenrolled", device_id)
        return True

    def devices(self) -> list[dict]:
        """Every device found or enrolled, each with an `enrolled` flag and its last action."""
        with self._lock:
            found, online, enrolled, last = self._found, self._online, self._enrolled, self._last
        rows = [_row(key, found.get(key), enrolled, online, last) for key in {*found, *enrolled}]
        return sorted(rows, key=lambda row: (not row["enrolled"], row["category"], row["name"], row["id"]))

    def set_power(self, device_id: str, on: bool) -> bool:
        """Switch one enrolled device now (blocking). Refuses with False if it is not enrolled."""
        return self._switch(device_id, on, reason="test", rescan=True)

    # ------------------------------------------------------------ automatic switching

    def apply(self, room_on: bool) -> None:
        """Follow the room: act only when `room_on` changes, only on enrolled devices, never blocking."""
        previous, self._room_on = self._room_on, bool(room_on)
        if previous is None or previous == self._room_on or not self._enabled:
            return                      # first sight, no change, or master switch off
        targets = tuple(sorted(self._enrolled))
        if not targets:
            return
        for device_id in targets:
            self._record(device_id, self._room_on, None, "auto")      # pending until the worker reports
        on = self._room_on
        if not self._submit(lambda: self._apply_job(targets, on)):
            for device_id in targets:
                self._record(device_id, on, False, "auto")

    def wait_idle(self, timeout: float = 5.0) -> bool:
        """Block until queued work is done (for tests and shutdown)."""
        done = threading.Event()
        return self._submit(done.set) and done.wait(timeout)

    def close(self) -> None:
        try:
            self._jobs.put(None, timeout=CLOSE_WAIT_S)
        except queue.Full:
            log.warning("device worker busy at shutdown")
        self._worker.join(CLOSE_WAIT_S)

    # ------------------------------------------------------------ internals

    def _apply_job(self, targets: tuple[str, ...], on: bool) -> None:
        if any(device_id not in self._found for device_id in targets):
            self.scan(self._scan_timeout)   # e.g. after a restart: enrolled ids, hosts not yet known
        for device_id in targets:
            self._switch(device_id, on, reason="auto", rescan=False)

    def _switch(self, device_id: str, on: bool, reason: str, rescan: bool) -> bool:
        if device_id not in self._enrolled:            # checked again at send time
            log.warning("refusing to switch %s: not enrolled", device_id)
            return False
        if rescan and device_id not in self._found:
            self.scan(self._scan_timeout)
        device = self._found.get(device_id)
        protocol = self._protocols.get(device.kind) if device is not None else None
        ok = device is not None and protocol is not None and _safe_set_power(protocol, device, on)
        if ok:
            with self._lock:
                self._found = {**self._found, device_id: replace(device, is_on=on)}
        self._record(device_id, on, ok, reason)
        log.info("%s %s -> %s (%s)", reason, device_id, "on" if on else "off", "ok" if ok else "FAILED")
        return ok

    def _record(self, device_id: str, on: bool, ok: bool | None, reason: str) -> None:
        entry = {"action": "on" if on else "off", "ok": ok, "reason": reason, "at": round(time.time(), 1)}
        with self._lock:
            self._last = {**self._last, device_id: entry}

    def _submit(self, job: Job) -> bool:
        try:
            self._jobs.put_nowait(job)
            return True
        except queue.Full:
            log.error("device worker queue full; dropping a job")
            return False

    def _work(self) -> None:
        while True:
            job = self._jobs.get()
            if job is None:
                return
            try:
                job()
            except Exception:           # the worker must survive any one failure
                log.exception("device job failed")
