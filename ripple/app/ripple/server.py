"""The laptop program: reads the board, serves the dashboard.

    python -m ripple.server --port COM4          real board
    python -m ripple.server --replay file.rpl    saved session
    python -m ripple.server --sim                simulator (labelled as such)

Then open http://localhost:8000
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

from .engine import Engine
from .sources import ReplaySource, SerialSource, SimSource, Source

log = logging.getLogger("ripple.server")

TICK_S = 0.1
SEND_TIMEOUT_S = 0.5
BPM_RELAY_S = 1.0               # how often the breathing rate is passed to the board
BPM_RELAY_QUALITY = 0.55        # only a clear breathing signal is passed on
MAX_LINES_PER_TICK = 2000
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
RECORDINGS_DIR = Path(__file__).resolve().parent.parent.parent / "recordings"


class PirBody(BaseModel):
    timeout_s: float = Field(ge=2, le=3600)


class BoardBody(BaseModel):
    """One command line for the board, such as 'set mf 2.0' or 'log on'."""

    line: str = Field(min_length=1, max_length=60, pattern=r"^[ -~]+$")


class RecordBody(BaseModel):
    on: bool


class LabelBody(BaseModel):
    label: Literal["empty", "still", "moving"] | None = None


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


def create_app(engine: Engine, source: Source, recorder: Recorder) -> FastAPI:
    clients: set[WebSocket] = set()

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

    async def pump() -> None:
        last_bpm_at = 0.0
        while True:
            await asyncio.sleep(TICK_S)
            try:
                drain()
                snapshot = engine.tick(time.monotonic())
                if time.monotonic() - last_bpm_at >= BPM_RELAY_S:
                    last_bpm_at = time.monotonic()
                    source.send(f"bpm {breath_to_relay(snapshot)}")
                await broadcast(json.dumps(snapshot))
            except Exception:           # one bad line must never freeze the screen
                log.exception("pump step failed")

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        source.start()
        task = asyncio.create_task(pump())
        yield
        task.cancel()
        source.stop()
        recorder.stop()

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
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    source = _build_source(args)
    engine = Engine(source_name=source.name_for_ui, port="" if (args.sim or args.replay) else args.port)
    app = create_app(engine, source, Recorder(RECORDINGS_DIR))
    uvicorn.run(app, host="127.0.0.1", port=args.http, log_level="warning")


if __name__ == "__main__":
    main()
