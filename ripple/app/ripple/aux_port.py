"""An optional second serial link to the infrared node (`--aux COM5`).

Commands go out; the node's infrared reports ({"ev":"ir",...}) come back.
The port is opened the same way `sources.SerialSource` opens the board: both
DTR and RTS held low before opening, so opening it does not restart the node.
"""
from __future__ import annotations

import json
import logging
import threading
import time
from collections.abc import Callable
from typing import Any

log = logging.getLogger("ripple.aux")

BAUD = 921600
WRITE_TIMEOUT_S = 1.0
IR_COMMANDS: dict[str, str] = {
    "learn_off": "ir learn off", "learn_on": "ir learn on",
    "send_off": "ir send off", "send_on": "ir send on",
    "clear_off": "ir clear off", "clear_on": "ir clear on",
    "status": "ir", "flash": "ir flash",
}


MAX_PENDING_CHARS = 4096
REOPEN_EVERY_S = 2.0


def _ir_event(line: str) -> dict | None:
    """The node's infrared report on this line, if it is one."""
    line = line.strip()
    if not line.startswith('{"ev":"ir"'):
        return None
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        return None
    return event if isinstance(event, dict) else None


def open_serial(port: str) -> Any:
    import serial   # imported here so the rest of the app works without pyserial

    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout, ser.write_timeout = port, BAUD, 0, WRITE_TIMEOUT_S
    ser.dtr = False
    ser.rts = False
    ser.open()
    return ser


class AuxPort:
    """Writes text commands to the infrared node; reopens the port after a failure."""

    def __init__(self, port: str, opener: Callable[[str], Any] = open_serial) -> None:
        self.port = port
        self._opener = opener
        self._serial: Any = None
        self._lock = threading.Lock()
        self._pending = ""
        self._last_retry = 0.0

    def open(self) -> bool:
        with self._lock:
            return self._ensure_open()

    def send(self, line: str) -> bool:
        with self._lock:
            if not self._ensure_open():
                return False
            try:
                self._serial.write((line + "\n").encode("ascii"))
                return True
            except (OSError, ValueError) as error:
                log.warning("could not write %r to %s: %s", line, self.port, error)
                self._close_locked()
                return False

    def read_events(self) -> list[dict]:
        """Infrared events the node has printed since the last call. Never blocks."""
        with self._lock:
            if self._serial is None and not self._retry_due():
                return []
            if not self._ensure_open():       # the cable was pulled: try again now and then
                return []
            try:
                waiting = int(getattr(self._serial, "in_waiting", 0) or 0)
                data = self._serial.read(waiting) if waiting else b""
            except (OSError, ValueError, AttributeError) as error:
                log.warning("could not read %s: %s", self.port, error)
                self._close_locked()
                return []
        text = self._pending + data.decode("ascii", "replace")
        lines = text.split("\n")
        self._pending = lines[-1] if len(lines[-1]) <= MAX_PENDING_CHARS else ""
        return [event for event in (_ir_event(line) for line in lines[:-1]) if event is not None]

    def _retry_due(self) -> bool:
        now = time.monotonic()
        if now - self._last_retry < REOPEN_EVERY_S:
            return False
        self._last_retry = now
        return True

    def close(self) -> None:
        with self._lock:
            self._close_locked()

    def _ensure_open(self) -> bool:
        if self._serial is not None:
            return True
        try:
            self._serial = self._opener(self.port)
            log.info("opened infrared node on %s", self.port)
            return True
        except (OSError, ImportError, ValueError) as error:
            log.warning("infrared node port %s unavailable: %s", self.port, error)
            return False

    def _close_locked(self) -> None:
        ser, self._serial = self._serial, None
        if ser is not None:
            try:
                ser.close()
            except OSError as error:
                log.warning("closing %s: %s", self.port, error)
