"""Where board lines come from: a real board, a saved recording, or the simulator.

Every source is a background thread that puts `(seconds, line)` tuples on a
queue. `seconds` is `time.monotonic()` at the moment the line was delivered.
"""
from __future__ import annotations

import base64
import logging
import queue
import threading
import time
from pathlib import Path

import numpy as np

from . import sim
from .protocol import CsiFrame

log = logging.getLogger("ripple.source")

BAUD = 921600
RECONNECT_S = 2.0
QUEUE_MAX = 4000
Line = tuple[float, str]


class Source(threading.Thread):
    """Base class: a thread feeding a bounded queue."""

    name_for_ui = "source"

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.lines: queue.Queue[Line] = queue.Queue(maxsize=QUEUE_MAX)
        self._stop_event = threading.Event()

    def stop(self) -> None:
        self._stop_event.set()

    def send(self, line: str) -> bool:
        """Send a command to the board. Sources with no board ignore it."""
        return False

    def _emit(self, line: str) -> None:
        try:
            self.lines.put_nowait((time.monotonic(), line))
        except queue.Full:
            pass    # the reader is behind: drop the newest line rather than block the port


class SerialSource(Source):
    """A Ripple node on a USB serial port. Reconnects if the cable is pulled."""

    name_for_ui = "serial"

    def __init__(self, port: str) -> None:
        super().__init__()
        self.port = port
        self._serial = None
        self._write_lock = threading.Lock()

    def run(self) -> None:
        import serial   # imported here so replay and sim work without pyserial

        while not self._stop_event.is_set():
            try:
                ser = serial.Serial()
                ser.port, ser.baudrate, ser.timeout = self.port, BAUD, 0.2
                ser.dtr = False               # keep both lines low so that opening the port
                ser.rts = False               # does not restart the board and lose its state
                ser.open()
                with ser:
                    self._serial = ser
                    log.info("opened %s", self.port)
                    ser.write(b"id\n")            # ask who it is: the board no longer restarts
                    self._read_loop(ser)
            except (serial.SerialException, OSError) as error:
                log.warning("serial port %s unavailable: %s", self.port, error)
            finally:
                self._serial = None
            self._stop_event.wait(RECONNECT_S)

    def _read_loop(self, ser) -> None:
        while not self._stop_event.is_set():
            raw = ser.readline()
            if raw:
                self._emit(raw.decode("ascii", "replace").strip())

    def send(self, line: str) -> bool:
        ser = self._serial
        if ser is None:
            return False
        try:
            with self._write_lock:
                ser.write((line + "\n").encode("ascii"))
            return True
        except OSError as error:
            log.warning("could not send %r: %s", line, error)
            return False


class ReplaySource(Source):
    """Plays a `.rpl` recording back at its original pace, looping."""

    name_for_ui = "replay"

    def __init__(self, path: Path, speed: float = 1.0) -> None:
        super().__init__()
        self.path = Path(path)
        self.speed = speed

    def run(self) -> None:
        while not self._stop_event.is_set():
            started = time.monotonic()
            first = None
            with self.path.open(encoding="ascii", errors="replace") as handle:
                for row in handle:
                    stamp, _, line = row.rstrip("\n").partition("\t")
                    try:
                        offset = float(stamp)
                    except ValueError:
                        continue
                    first = offset if first is None else first
                    wait = (offset - first) / self.speed - (time.monotonic() - started)
                    if wait > 0 and self._stop_event.wait(wait):
                        return
                    self._emit(line)


class SimSource(Source):
    """The built-in simulator, looping its story. Clearly labelled as simulated in the UI."""

    name_for_ui = "sim"

    def run(self) -> None:
        while not self._stop_event.is_set():
            started = time.monotonic()
            for t, frame, _truth in sim.frames(sim.DEMO_STORY):
                wait = t - (time.monotonic() - started)
                if wait > 0 and self._stop_event.wait(wait):
                    return
                self._emit(encode_frame(frame))


def encode_frame(frame: CsiFrame) -> str:
    """Write a frame the way the board would print it (amplitude in the real part)."""
    raw = np.zeros(256, dtype=np.int8)
    slots = list(range(36, 64)) + list(range(1, 29))
    for slot, value in zip(slots, frame.amplitude):
        raw[128 + 2 * slot] = int(np.clip(round(float(value)), 0, 127))
    payload = base64.b64encode(raw.tobytes()).decode("ascii")
    return f"C,{frame.src},{frame.seq},{frame.board_ms},{frame.rssi},-95,256,{payload}"
