"""The laptop program: reads the board, serves the dashboard.

    python -m ripple.server --port COM4          real board
    python -m ripple.server --replay file.rpl    saved session
    python -m ripple.server --sim                simulator (labelled as such)
    ... --aux COM5                               also drive the infrared node

Then open http://localhost:8000

Smart devices: POST /api/devices/scan, then /api/devices/enroll the ones that
are yours, /api/devices/test one, and /api/devices/enable to let the room drive
them. Nothing is switched before that, and never a device that is not enrolled.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import logging
import queue
import time
from datetime import datetime
from pathlib import Path
from typing import Literal

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .aux_port import IR_COMMANDS, AuxPort
from .detector import UNKNOWN
from .engine import Engine
from .smart import Registry
from .smart_protocols import DEVICE_ID_RE
from .sources import ReplaySource, SerialSource, SimSource, Source

log = logging.getLogger("ripple.server")

TICK_S = 0.1
SEND_TIMEOUT_S = 0.5
BPM_RELAY_S = 1.0               # how often the breathing rate is passed to the board
BPM_RELAY_QUALITY = 0.55        # only a clear breathing signal is passed on
MAX_LINES_PER_TICK = 2000
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
RECORDINGS_DIR = Path(__file__).resolve().parent.parent.parent / "recordings"
SCAN_TIMEOUT_S = 2.0


class PirBody(BaseModel):
    timeout_s: float = Field(ge=2, le=3600)


class BoardBody(BaseModel):
    """One command line for the board, such as 'set mf 2.0' or 'log on'."""

    line: str = Field(min_length=1, max_length=60, pattern=r"^[ -~]+$")


class RecordBody(BaseModel):
    on: bool


class LabelBody(BaseModel):
    label: Literal["empty", "still", "moving"] | None = None


class EnrollBody(BaseModel):
    id: str = Field(min_length=5, max_length=40, pattern=DEVICE_ID_RE.pattern)
    enrolled: bool


class DeviceTestBody(BaseModel):
    id: str = Field(min_length=5, max_length=40, pattern=DEVICE_ID_RE.pattern)
    on: bool


class EnableBody(BaseModel):
    on: bool


class IrBody(BaseModel):
    action: Literal["learn_off", "learn_on", "send_off", "send_on", "clear_off", "clear_on", "status", "flash"]


class Recorder:
    """Writes raw board lines to a file so a session can be replayed and studied."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        self._handle = None
        self._started = 0.0
        self.path: Path | None = None

    @property
    def active(self) -> bool:
        return self._handle is not None

    def start(self) -> Path:
        self.stop()
        self._folder.mkdir(parents=True, exist_ok=True)
        self.path = self._folder / f"session_{datetime.now():%Y%m%d_%H%M%S}.rpl"
        self._handle = self.path.open("w", encoding="ascii", errors="replace")
        self._started = time.monotonic()
        return self.path

    def stop(self) -> None:
        if self._handle is not None:
            self._handle.close()
            self._handle = None

    def write(self, t: float, line: str) -> None:
        if self._handle is not None:
            self._handle.write(f"{t - self._started:.4f}\t{line}\n")

    def mark(self, text: str) -> None:
        self.write(time.monotonic(), f"#{text}")


def breath_to_relay(snapshot: dict) -> int:
    """Breaths per minute to show on the model room; 0 when there is no clear signal."""
    breath = snapshot.get("breath", {})
    clear = snapshot.get("state") == "still" and breath.get("quality", 0.0) >= BPM_RELAY_QUALITY
    return int(round(breath["bpm"])) if clear and breath.get("bpm") else 0


def _ok(data=None) -> dict:
    return {"success": True, "data": data, "error": None}


def _fail(error: str, data=None) -> dict:
    return {"success": False, "data": data, "error": error}


def with_devices(snapshot: dict, registry: Registry) -> dict:
    """Let the room drive enrolled devices, and add the device list to the dashboard message."""
    try:
        if snapshot.get("state") != UNKNOWN:
            registry.apply(bool(snapshot["room"]["lights"]))
        return {**snapshot, "devices": registry.devices(), "devices_enabled": registry.enabled}
    except Exception:                   # smart devices must never freeze the screen
        log.exception("smart-device step failed")
        return snapshot


def create_app(engine: Engine, source: Source, recorder: Recorder,
               registry: Registry | None = None, aux: AuxPort | None = None) -> FastAPI:
    clients: set[WebSocket] = set()
    registry = registry if registry is not None else Registry()

    def drain() -> None:
        for _ in range(MAX_LINES_PER_TICK):
            try:
                t, line = source.lines.get_nowait()
            except queue.Empty:
                return
            recorder.write(t, line)
            engine.on_line(t, line)

    async def broadcast(message: str) -> None:
        for client in list(clients):
            try:
                await asyncio.wait_for(client.send_text(message), SEND_TIMEOUT_S)
            except Exception:           # a dead or stuck browser tab must not stop the others
                clients.discard(client)

    def infrared_news(ir_state: dict) -> dict:
        """Fold the infrared node's latest reports into what the screen is told."""
        for event in aux.read_events() if aux is not None else []:
            log.info("infrared node: %s", json.dumps(event))
            key = "status" if event.get("what") == "status" else "last"
            ir_state = {**ir_state, key: {**event, "at": time.time()}}
        return ir_state

    async def pump() -> None:
        last_bpm_at = 0.0
        ir_state: dict = {}
        while True:
            await asyncio.sleep(TICK_S)
            try:
                drain()
                snapshot = engine.tick(time.monotonic())
                if time.monotonic() - last_bpm_at >= BPM_RELAY_S:
                    last_bpm_at = time.monotonic()
                    source.send(f"bpm {breath_to_relay(snapshot)}")
                snapshot = with_devices(snapshot, registry)
                ir_state = infrared_news(ir_state)
                snapshot = {**snapshot, "ir": ir_state}
                await broadcast(json.dumps(snapshot))
            except Exception:           # one bad line must never freeze the screen
                log.exception("pump step failed")

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        source.start()
        if aux is not None:
            aux.open()
        task = asyncio.create_task(pump())
        yield
        task.cancel()
        source.stop()
        recorder.stop()
        registry.close()
        if aux is not None:
            aux.close()

    app = FastAPI(title="Ripple", lifespan=lifespan)

    @app.websocket("/ws")
    async def socket(ws: WebSocket) -> None:
        await ws.accept()
        clients.add(ws)
        try:
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            clients.discard(ws)

    @app.post("/api/calibrate")
    async def calibrate() -> dict:
        engine.start_calibration()
        source.send("cal")
        recorder.mark("calibrate")
        return _ok()

    @app.post("/api/reset")
    async def reset() -> dict:
        engine.reset_ledger()
        source.send("ledger 0")
        return _ok()

    @app.post("/api/pir")
    async def pir(body: PirBody) -> dict:
        engine.set_pir_timeout(body.timeout_s)
        source.send(f"pir {int(body.timeout_s)}")
        return _ok({"timeout_s": body.timeout_s})

    @app.post("/api/board")
    async def board(body: BoardBody) -> dict:
        sent = source.send(body.line)
        recorder.mark(f"board\t{body.line}")
        return {"success": sent, "data": {"line": body.line},
                "error": None if sent else "no board on this source"}

    @app.post("/api/record")
    async def record(body: RecordBody) -> dict:
        path = None
        if body.on:
            path = str(recorder.start())
        else:
            recorder.stop()
        engine.set_recording(recorder.active)
        return _ok({"path": path})

    @app.post("/api/label")
    async def label(body: LabelBody) -> dict:
        engine.set_label(body.label)
        recorder.mark(f"label\t{body.label or 'none'}")
        return _ok({"label": body.label})

    @app.post("/api/devices/scan")
    async def devices_scan() -> dict:
        await asyncio.to_thread(registry.scan, SCAN_TIMEOUT_S)
        return _ok(registry.devices())

    @app.post("/api/devices/enroll")
    async def devices_enroll(body: EnrollBody) -> dict:
        if not registry.enroll(body.id, body.enrolled):
            return _fail("unknown device id (scan first) or devices.json could not be saved",
                         {"id": body.id})
        return _ok({"id": body.id, "enrolled": registry.is_enrolled(body.id)})

    @app.post("/api/devices/test")
    async def devices_test(body: DeviceTestBody) -> dict:
        data = {"id": body.id, "on": body.on}
        if not registry.is_enrolled(body.id):
            return _fail("device is not enrolled; only enrolled devices are ever switched", data)
        if not await asyncio.to_thread(registry.set_power, body.id, body.on):
            return _fail("device did not confirm the command (offline, or LAN control off?)", data)
        return _ok(data)

    @app.post("/api/devices/enable")
    async def devices_enable(body: EnableBody) -> dict:
        registry.set_enabled(body.on)
        return _ok({"enabled": registry.enabled})

    @app.post("/api/ir")
    async def ir(body: IrBody) -> dict:
        line = IR_COMMANDS[body.action]
        if aux is None:
            return _fail("no infrared node: start the server with --aux COMx", {"line": line})
        if not await asyncio.to_thread(aux.send, line):
            return _fail(f"could not write to {aux.port}", {"line": line})
        return _ok({"line": line})

    if STATIC_DIR.is_dir():
        app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


def _build_source(args: argparse.Namespace) -> Source:
    if args.sim:
        return SimSource()
    if args.replay:
        return ReplaySource(Path(args.replay), speed=args.speed)
    return SerialSource(args.port)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ripple laptop program")
    parser.add_argument("--port", default="COM4", help="serial port of the board")
    parser.add_argument("--replay", help="play a .rpl recording instead of a board")
    parser.add_argument("--speed", type=float, default=1.0, help="replay speed")
    parser.add_argument("--sim", action="store_true", help="use the built-in simulator")
    parser.add_argument("--http", type=int, default=8000, help="web port")
    parser.add_argument("--aux", default=None, help="serial port of the infrared node, e.g. COM5")
    args = parser.parse_args()
    if args.aux and not (args.sim or args.replay) and args.aux.upper() == args.port.upper():
        parser.error("--aux must be a different port from --port")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    source = _build_source(args)
    engine = Engine(source_name=source.name_for_ui, port="" if (args.sim or args.replay) else args.port)
    aux = AuxPort(args.aux) if args.aux else None
    app = create_app(engine, source, Recorder(RECORDINGS_DIR), Registry(), aux)
    uvicorn.run(app, host="127.0.0.1", port=args.http, log_level="warning")


if __name__ == "__main__":
    main()
