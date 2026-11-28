"""An optional second serial link, write-only, to the infrared node (`--aux COM5`).

The port is opened the same way `sources.SerialSource` opens the board: both
DTR and RTS held low before opening, so opening it does not restart the node.
"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

log = logging.getLogger("ripple.aux")

BAUD = 921600
WRITE_TIMEOUT_S = 1.0
IR_COMMANDS: dict[str, str] = {
    "learn_off": "ir learn off", "learn_on": "ir learn on",
    "send_off": "ir send off", "send_on": "ir send on",
    "clear_off": "ir clear off", "clear_on": "ir clear on",
}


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
