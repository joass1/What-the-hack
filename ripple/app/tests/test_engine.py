"""Tests for the engine (lines in, dashboard message out) and the sources' line format."""
import json

import pytest

from ripple import detector, protocol, sim, sources
from ripple.engine import Engine


def _feed(engine, scenes, start=0.0, seed=7):
    """Feed a simulated story; tick at 10 Hz; return every snapshot with its truth."""
    snaps, last_tick = [], start
    for t, frame, truth in sim.frames(scenes, seed=seed):
        engine.on_line(start + t, sources.encode_frame(frame))
        if start + t - last_tick >= 0.1:
            last_tick = start + t
            snaps.append((truth, engine.tick(last_tick)))
    return snaps


def test_encoded_frame_round_trips_through_the_parser():
    _, frame, _ = next(sim.frames([sim.Scene(detector.EMPTY, 1)]))
    parsed = protocol.parse_line(sources.encode_frame(frame))
    assert parsed.src == frame.src and parsed.rssi == frame.rssi
    assert parsed.amplitude.size == 56
    assert abs(parsed.amplitude - frame.amplitude).max() <= 0.5


def test_snapshot_has_the_contract_shape_and_is_json():
    engine = Engine(source_name="sim")
    snaps = _feed(engine, [sim.Scene(detector.EMPTY, 13)])
    snap = snaps[-1][1]
    json.dumps(snap)
    for key in ("t", "board", "links", "state", "since_s", "confidence", "motion", "presence",
                "breath", "spectrum", "delta", "pir", "room", "ledger", "calib", "msg"):
        assert key in snap
    assert snap["board"]["source"] == "sim" and snap["board"]["connected"]
    assert snap["links"][0]["id"] == "51b0" and snap["links"][0]["hz"] > 80
    assert len(snap["spectrum"]) == 56 and len(snap["delta"]) == 56
    assert snap["state"] == detector.EMPTY


def test_empty_snapshot_before_any_data():
    snap = Engine().tick(0.0)
    assert snap["state"] == detector.UNKNOWN and snap["links"] == [] and snap["spectrum"] == []
    assert snap["board"]["connected"] is False
    assert snap["breath"]["bpm"] is None


def test_laptop_detector_follows_the_story_and_room_switches_off():
    engine = Engine()
    snaps = _feed(engine, [sim.Scene(detector.EMPTY, 13), sim.Scene(detector.MOVING, 5),
                           sim.Scene(detector.STILL, 12), sim.Scene(detector.MOVING, 4),
                           sim.Scene(detector.EMPTY, 12)])
    states = [snap["state"] for _, snap in snaps]
    assert detector.MOVING in states and detector.STILL in states
    final = snaps[-1][1]
    assert final["state"] == detector.EMPTY
    assert final["room"] == {"lights": False, "aircon": False}
    assert final["ledger"]["saved_wh"] > 0
    assert final["board"]["decides"] == "laptop"


def test_manual_calibration_replaces_the_provisional_baseline():
    engine = Engine()
    _feed(engine, [sim.Scene(detector.EMPTY, 12)])
    assert engine.tick()["calib"]["state"] == "needed"

    engine.start_calibration()
    assert engine.tick()["calib"]["state"] == "running"
    _feed(engine, [sim.Scene(detector.EMPTY, 11)], start=12.0)

    assert engine.tick()["calib"]["state"] == "done"


def test_chip_verdict_overrides_the_laptop_and_goes_stale():
    engine = Engine()
    _feed(engine, [sim.Scene(detector.EMPTY, 12)])
    det = {"ev": "det", "st": 1, "m": 0.2, "p": 2.5, "room": 1, "pir": 0, "pr": 0, "pw": 1,
           "tmo": 30, "cal": 2, "cp": 1.0, "es": 360, "os": 720, "fo": 3, "pws": 36,
           "tc": 23.5, "hu": 61, "li": 1800, "rv": 0b0010_0101, "fol": 1}
    engine.on_line(12.05, json.dumps(det))

    snap = engine.tick(12.1)
    assert snap["board"]["decides"] == "chip"
    assert snap["state"] == detector.STILL
    assert snap["pir"] == {"on": False, "timeout_s": 30.0, "remaining_s": 0.0, "wrong": True}
    assert snap["ledger"]["false_offs"] == 3
    assert snap["ledger"]["saved_wh"] == pytest.approx(1500 * 360 / 3600)
    assert snap["env"] == {"temp_c": 23.5, "humidity": 61, "light": 1800}
    assert snap["calib"]["state"] == "done"
    assert snap["room"]["follows"] == "motion"
    assert snap["rivals"] == [{"name": "sound", "on": True, "hit": False},
                              {"name": "shake", "on": False, "hit": True},
                              {"name": "near", "on": True, "hit": False}]

    stale = engine.tick(20.0)
    assert stale["board"]["decides"] == "laptop" and stale["env"] is None and stale["rivals"] == []


def test_ambient_frames_from_one_access_point_share_a_link():
    _, frame, _ = next(sim.frames([sim.Scene(detector.EMPTY, 1)]))
    line = sources.encode_frame(frame)
    a = protocol.parse_line("A" + line[1:].replace("51b0", "8600", 1))
    b = protocol.parse_line("A" + line[1:].replace("51b0", "8605", 1))
    assert a.ambient and a.link_id == b.link_id == "860*"


def test_commands_change_settings():
    engine = Engine()
    engine.set_pir_timeout(15)
    engine.set_label("still")
    engine.set_recording(True)
    snap = engine.tick(0.0)
    assert snap["pir"]["timeout_s"] == 15 and snap["label"] == "still" and snap["recording"] is True
    engine.reset_ledger()
    assert engine.tick(0.1)["ledger"]["session_s"] == 0
