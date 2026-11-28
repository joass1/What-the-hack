"""Turns the stream of board lines into the dashboard's state message.

The board is the product: when it reports its own verdict ("det" lines), that
verdict is shown. The laptop adds the pictures the chip cannot draw (the
waterfall, the breathing trace) and, if the board is silent or runs older
firmware, falls back to its own detector with the same logic.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace

import numpy as np

from . import detector, pipeline, protocol
from .detector import Config, State
from .features import Baseline, NO_BREATH

CHIP_FRESH_S = 1.5              # a chip verdict older than this is ignored
LINK_STALE_S = 2.0
AUTO_CALIBRATE = True
CHIP_LABELS = (detector.EMPTY, detector.STILL, detector.MOVING, detector.UNKNOWN)
CALIB_NEEDED, CALIB_RUNNING, CALIB_DONE = "needed", "running", "done"
WAVE_DECIMALS = 3
SPECTRUM_DECIMALS = 3


@dataclass(frozen=True)
class ChipVerdict:
    """The board's own decision, from a `det` line."""

    received_at: float
    data: dict


class Engine:
    """Holds the live picture. Feed it lines; ask it for snapshots."""

    def __init__(self, config: Config | None = None, source_name: str = "serial",
                 port: str = "") -> None:
        self.config = config or Config()
        self.source_name = source_name
        self.port = port
        self._buffers: dict[str, pipeline.LinkBuffer] = {}
        self._baselines: dict[str, Baseline] = {}
        self._provisional: set[str] = set()
        self._state = State(pir_remaining_s=self.config.pir_timeout_s)
        self._chip: ChipVerdict | None = None
        self._board_id: dict = {}
        self._now = 0.0
        self._last_tick: float | None = None
        self._last_line_at: float | None = None
        self._calibrating_until: float | None = None
        self._calibrated_at: float | None = None
        self._message = "Waiting for the radio link."
        self._label: str | None = None
        self._recording = False

    # ---- input ----
    def on_line(self, t: float, line: str) -> None:
        """Take one raw line from the board, received at time `t`."""
        item = protocol.parse_line(line)
        if item is None:
            return
        self._now = max(self._now, t)
        self._last_line_at = t
        if isinstance(item, protocol.CsiFrame):
            buffer = self._buffers.get(item.link_id)
            if buffer is None:
                buffer = self._buffers[item.link_id] = pipeline.LinkBuffer(item.link_id)
            buffer.add(t, item.amplitude, item.rssi)
        else:
            self._on_event(t, item.data)

    def _on_event(self, t: float, data: dict) -> None:
        kind = data.get("ev")
        if kind == "det":
            self._chip = ChipVerdict(received_at=t, data=data)
        elif kind in ("id", "boot"):
            self._board_id = {**self._board_id, **data}

    # ---- commands ----
    def start_calibration(self) -> None:
        self._calibrating_until = self._now + pipeline.CALIBRATION_S
        self._message = "Learning the empty room. Step out of the radio path."

    def reset_ledger(self) -> None:
        self._state = detector.reset_ledger(self._state)

    def set_pir_timeout(self, seconds: float) -> None:
        self.config = replace(self.config, pir_timeout_s=float(seconds))
        self._state = replace(self._state, pir_remaining_s=min(self._state.pir_remaining_s,
                                                              float(seconds)))

    def set_label(self, label: str | None) -> None:
        self._label = label

    def set_recording(self, on: bool) -> None:
        self._recording = on

    # ---- output ----
    def primary_link(self) -> pipeline.LinkBuffer | None:
        """The busiest live link: Ripple nodes first, then ambient access points."""
        live = [b for b in self._buffers.values()
                if (last := b.last_frame_time()) is not None and self._now - last <= LINK_STALE_S]
        if not live:
            return None
        return max(live, key=lambda b: (not b.link_id.endswith("*"), b.rate(self._now)))

    def tick(self, t: float | None = None) -> dict:
        """Advance to time `t` and return the dashboard message."""
        if t is not None:
            self._now = max(self._now, t)
        dt = 0.0 if self._last_tick is None else max(self._now - self._last_tick, 0.0)
        self._last_tick = self._now
        buffer = self.primary_link()
        reading = None
        if buffer is not None:
            self._maybe_calibrate(buffer)
            reading = pipeline.read_link(buffer, self._baselines.get(buffer.link_id), self._now)
        chip = self._fresh_chip()
        timer_over = self._calibrating_until is not None and self._now >= self._calibrating_until
        if timer_over and buffer is None:
            self._calibrating_until = None          # the link vanished mid-calibration
        if chip is None and reading is None:
            self._state = replace(self._state, label=detector.UNKNOWN)   # nothing to go on
        if chip is None and reading is not None and dt > 0:
            inputs = detector.to_inputs(reading.motion_raw, reading.shadow_raw,
                                        reading.breath.quality,
                                        self._baselines.get(reading.link_id), self.config)
            previous = self._state
            self._state = detector.step(previous, inputs, min(dt, 1.0), self.config)
            self._narrate(previous.label, self._state.label)
        return self._snapshot(reading, chip)

    def _fresh_chip(self) -> ChipVerdict | None:
        if self._chip is None or self._now - self._chip.received_at > CHIP_FRESH_S:
            return None
        return self._chip

    def _maybe_calibrate(self, buffer: pipeline.LinkBuffer) -> None:
        link = buffer.link_id
        if self._calibrating_until is not None:
            if self._now < self._calibrating_until:
                return
            baseline = pipeline.calibrate(buffer)
            self._calibrating_until = None
            if baseline is None:
                self._message = "Calibration failed: the link dropped. Try again."
                return
            self._baselines = {**self._baselines, link: baseline}
            self._provisional = self._provisional - {link}
            self._calibrated_at = self._now
            self._message = "Empty room learned."
            return
        if AUTO_CALIBRATE and link not in self._baselines \
                and buffer.seconds_held() >= pipeline.CALIBRATION_S:
            baseline = pipeline.calibrate(buffer)
            if baseline is not None:
                self._baselines = {**self._baselines, link: baseline}
                self._provisional = self._provisional | {link}
                self._calibrated_at = self._now
                self._message = "Using the first 10 seconds as the empty room. Calibrate to be sure."

    def _narrate(self, before: str, after: str) -> None:
        if before == after:
            return
        self._message = {
            detector.MOVING: "Someone is moving in the room.",
            detector.STILL: "No movement, but the radio shadow of a person is still here.",
            detector.EMPTY: "The radio picture matches the empty room.",
            detector.UNKNOWN: "Waiting for a calibrated radio link.",
        }[after]

    def _calibration(self, link: str | None, chip: ChipVerdict | None) -> dict:
        if chip is not None and int(chip.data.get("cal", 0)) == 1:
            return {"state": CALIB_RUNNING, "progress": float(chip.data.get("cp", 0.0)), "age_s": 0}
        if self._calibrating_until is not None and chip is None:
            left = max(self._calibrating_until - self._now, 0.0)
            return {"state": CALIB_RUNNING, "progress": round(1.0 - left / pipeline.CALIBRATION_S, 2),
                    "age_s": 0}
        if chip is not None:
            state = (CALIB_NEEDED, CALIB_RUNNING, CALIB_DONE)[int(chip.data.get("cal", 0)) % 3]
            return {"state": state, "progress": float(chip.data.get("cp", 0.0)), "age_s": 0}
        age = 0 if self._calibrated_at is None else round(self._now - self._calibrated_at)
        done = link is not None and link in self._baselines and link not in self._provisional
        return {"state": CALIB_DONE if done else CALIB_NEEDED, "progress": 1.0 if done else 0.0,
                "age_s": age}

    def _snapshot(self, reading: pipeline.LinkReading | None, chip: ChipVerdict | None) -> dict:
        connected = self._last_line_at is not None and self._now - self._last_line_at <= LINK_STALE_S
        verdict = self._chip_verdict(chip) if chip is not None else self._own_verdict(reading)
        breath = reading.breath if reading is not None else NO_BREATH
        if chip is not None and "fol" in chip.data:      # a knob press can hand the room over
            follows = "motion" if int(chip.data["fol"]) else "ripple"
            verdict = {**verdict, "room": {**verdict["room"], "follows": follows}}
        link_id = reading.link_id if reading is not None else None
        return {
            "t": time.time(),
            "board": {"connected": connected, "port": self.port,
                      "fw": self._board_id.get("fw", ""), "source": self.source_name,
                      "decides": "chip" if chip is not None else "laptop"},
            "links": self._links(),
            **verdict,
            "breath": {"bpm": None if breath.bpm is None else round(breath.bpm, 1),
                       "quality": round(breath.quality, 2),
                       "wave": np.round(breath.wave, WAVE_DECIMALS).tolist()},
            "spectrum": [] if reading is None else np.round(reading.spectrum, SPECTRUM_DECIMALS).tolist(),
            "delta": [] if reading is None else np.round(reading.delta, SPECTRUM_DECIMALS).tolist(),
            "calib": self._calibration(link_id, chip),
            "env": self._env(chip),
            "rivals": _rivals(chip),
            "label": self._label,
            "recording": self._recording,
            "msg": self._message,
        }

    def _links(self) -> list[dict]:
        rows = []
        for buffer in self._buffers.values():
            last = buffer.last_frame_time()
            if last is None or self._now - last > LINK_STALE_S:
                continue
            _, rssi = buffer.recent(1.0)
            rows.append({"id": buffer.link_id, "hz": round(buffer.rate(self._now), 1),
                         "rssi": round(float(rssi.mean()), 1) if rssi.size else None,
                         "quality": round(buffer.quality(), 2)})
        return sorted(rows, key=lambda row: -row["hz"])[:6]

    def _own_verdict(self, reading: pipeline.LinkReading | None) -> dict:
        state, config = self._state, self.config
        baseline = self._baselines.get(reading.link_id) if reading is not None else None
        inputs = detector.Inputs(None, None)
        if reading is not None:
            inputs = detector.to_inputs(reading.motion_raw, reading.shadow_raw,
                                        reading.breath.quality, baseline, config)
        return _verdict(state.label, state.since_s, detector.confidence(inputs, state.label),
                        inputs.motion, inputs.presence, state.room_on, state.pir_on,
                        state.pir_remaining_s, state.pir_wrong, config, state.ledger)

    def _chip_verdict(self, chip: ChipVerdict) -> dict:
        data, config = chip.data, self.config
        label = CHIP_LABELS[int(data.get("st", 3)) % 4]
        if label != self._state.label:
            self._narrate(self._state.label, label)
            self._state = replace(self._state, label=label, since_s=0.0)
        else:
            self._state = replace(self._state, since_s=float(data.get("since", self._state.since_s)))
        load = float(data.get("load", config.load_w))
        ledger = detector.Ledger(
            session_s=float(data.get("es", 0)) + float(data.get("os", 0)),
            empty_s=float(data.get("es", 0)),
            occupied_s=float(data.get("os", 0)),
            saved_wh=load * float(data.get("es", 0)) / 3600.0,
            pir_wasted_wh=load * float(data.get("pws", 0)) / 3600.0,
            false_offs=int(data.get("fo", 0)),
        )
        known = label != detector.UNKNOWN            # the chip prints zeros when it has no inputs
        motion = _number(data.get("m")) if known else None
        presence = _number(data.get("p")) if known else None
        inputs = detector.Inputs(motion, presence)
        chip_config = replace(config, pir_timeout_s=float(data.get("tmo", config.pir_timeout_s)),
                              load_w=load)
        return _verdict(label, self._state.since_s, detector.confidence(inputs, label),
                        motion, presence, bool(data.get("room", 1)), bool(data.get("pir", 1)),
                        float(data.get("pr", 0.0)), bool(data.get("pw", 0)), chip_config, ledger)

    def _env(self, chip: ChipVerdict | None) -> dict | None:
        if chip is None or "tc" not in chip.data:
            return None
        return {"temp_c": chip.data.get("tc"), "humidity": chip.data.get("hu"),
                "light": chip.data.get("li")}


RIVAL_NAMES = ("sound", "shake", "near")


def _rivals(chip: ChipVerdict | None) -> list[dict]:
    """The ordinary kit sensors on the model room, each with its own lamp."""
    if chip is None or "rv" not in chip.data:
        return []
    bits = int(chip.data["rv"])
    return [{"name": name, "on": bool(bits >> i & 1), "hit": bool(bits >> (i + 4) & 1)}
            for i, name in enumerate(RIVAL_NAMES)]


def _number(value) -> float | None:
    if value is None:
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _verdict(label: str, since_s: float, confidence: float, motion: float | None,
             presence: float | None, room_on: bool, pir_on: bool, pir_remaining_s: float,
             pir_wrong: bool, config: Config, ledger: detector.Ledger) -> dict:
    return {
        "state": label,
        "since_s": round(since_s, 1),
        "confidence": round(confidence, 2),
        "motion": None if motion is None else round(motion, 3),
        "presence": None if presence is None else round(presence, 3),
        "pir": {"on": pir_on, "timeout_s": config.pir_timeout_s,
                "remaining_s": round(pir_remaining_s, 1), "wrong": pir_wrong},
        "room": {"lights": room_on, "aircon": room_on},
        "ledger": {"session_s": round(ledger.session_s), "empty_s": round(ledger.empty_s),
                   "occupied_s": round(ledger.occupied_s), "saved_wh": round(ledger.saved_wh, 1),
                   "pir_wasted_wh": round(ledger.pir_wasted_wh, 1),
                   "false_offs": ledger.false_offs, "assumed_load_w": config.load_w},
    }
