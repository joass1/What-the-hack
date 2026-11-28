"""Tests for parsing, features, the detector and the end-to-end chain on simulated radio."""
import base64

import numpy as np
import pytest

from ripple import detector, features, pipeline, protocol, sim
from ripple.detector import EMPTY, MOVING, STILL, UNKNOWN, Config, Inputs, State


def _csi_line(raw: np.ndarray, src: str = "a1b2", rssi: int = -40) -> str:
    payload = base64.b64encode(raw.astype(np.int8).tobytes()).decode()
    return f"C,{src},7,1234,{rssi},-95,{raw.size},{payload}"


# ---------- protocol ----------

def test_parses_ht_frame_and_keeps_56_subcarriers_in_frequency_order():
    # Arrange: L-LTF half zeros, HT-LTF half with amplitude equal to its slot number
    raw = np.zeros(256, dtype=np.int8)
    for slot in range(64):
        raw[128 + 2 * slot] = slot

    # Act
    frame = protocol.parse_line(_csi_line(raw))

    # Assert: -28..-1 are slots 36..63, then +1..+28 are slots 1..28
    assert isinstance(frame, protocol.CsiFrame)
    assert frame.src == "a1b2" and frame.rssi == -40 and frame.seq == 7
    assert frame.amplitude.size == 56
    assert list(frame.amplitude[:3]) == [36, 37, 38]
    assert list(frame.amplitude[-2:]) == [27, 28]


def test_parses_legacy_frame_and_skips_the_unreliable_first_subcarrier():
    raw = np.zeros(128, dtype=np.int8)
    for slot in range(64):
        raw[2 * slot] = slot

    frame = protocol.parse_line(_csi_line(raw))

    assert frame.amplitude.size == 51
    assert frame.amplitude[0] == 38 and frame.amplitude[-1] == 26
    assert 1 not in frame.amplitude


@pytest.mark.parametrize("line", [
    "", "garbage", "C,a1b2,1,2,3", "C,a1b2,x,2,-40,-95,128,AAAA",
    "C,a1b2,1,2,-40,-95,128,!!!notbase64", "C,a1b2,1,2,-40,-95,64," + base64.b64encode(bytes(64)).decode(),
    "{not json", "[1,2]",
])
def test_returns_none_for_malformed_lines(line):
    assert protocol.parse_line(line) is None


def test_length_field_must_match_payload():
    raw = np.zeros(128, dtype=np.int8)
    line = _csi_line(raw).replace(",128,", ",256,")
    assert protocol.parse_line(line) is None


def test_parses_board_event():
    event = protocol.parse_line('{"ev":"stat","ch":11}')
    assert isinstance(event, protocol.BoardEvent) and event.data["ch"] == 11


# ---------- features ----------

def test_shape_cancels_receiver_gain():
    amplitude = np.linspace(10, 40, 56)
    assert np.allclose(features.to_shape(amplitude), features.to_shape(amplitude * 3.7))


def test_shape_is_none_for_blank_frame():
    assert features.to_shape(np.zeros(56)) is None


def test_motion_ignores_slow_drift_but_sees_wobble():
    rng = np.random.default_rng(1)
    base = np.ones((20, 56))
    drift = base + np.linspace(0, 0.05, 20)[:, None]
    wobble = base + 0.05 * rng.standard_normal((20, 56))

    assert features.motion_level(drift) < 1e-6
    assert features.motion_level(wobble) > 0.03
    assert features.motion_level(base[:2]) == 0.0


def test_baseline_needs_enough_data():
    assert features.build_baseline(np.ones((10, 56)), np.full(10, -40.0)) is None


def test_shadow_distance_grows_when_pattern_or_power_shifts():
    rng = np.random.default_rng(2)
    quiet = 1.0 + 0.004 * rng.standard_normal((200, 56))
    rssi = -40.0 + 0.3 * rng.standard_normal(200)
    baseline = features.build_baseline(quiet, rssi)

    same = features.shadow_distance(quiet[:30], rssi[:30], baseline)
    shifted_pattern = quiet[:30].copy()
    shifted_pattern[:, :20] += 0.05
    darker = rssi[:30] - 4.0

    assert same < 2.0
    assert features.shadow_distance(shifted_pattern, rssi[:30], baseline) > 5 * same
    assert features.shadow_distance(quiet[:30], darker, baseline) > 5 * same


def test_delta_row_is_zero_without_baseline_and_clipped_with_one():
    shape = np.ones(56)
    assert not features.delta_row(shape, None).any()
    rng = np.random.default_rng(3)
    quiet = 1.0 + 0.004 * rng.standard_normal((200, 56))
    baseline = features.build_baseline(quiet, np.full(200, -40.0))
    row = features.delta_row(shape + 10.0, baseline)
    assert row.max() == 1.0 and row.min() >= -1.0


def test_breathing_finds_rate_of_a_clean_swell():
    t = np.arange(0, 30, 0.1)
    rng = np.random.default_rng(4)
    weights = rng.uniform(0.5, 1.5, 56)
    series = 1.0 + 0.01 * np.sin(2 * np.pi * (15 / 60) * t)[:, None] * weights
    series += 0.001 * rng.standard_normal(series.shape)

    breath = features.breathing(series)

    assert breath.bpm == pytest.approx(15.0, abs=1.0)
    assert breath.quality > 0.6
    assert breath.wave.size <= features.BREATH_WAVE_POINTS and np.abs(breath.wave).max() <= 1.0


def test_breathing_reports_low_quality_on_noise_and_nothing_when_short():
    rng = np.random.default_rng(5)
    noise = 1.0 + 0.01 * rng.standard_normal((300, 56))
    assert features.breathing(noise).quality < 0.5
    assert features.breathing(noise[:50]).bpm is None


# ---------- detector ----------

CFG = Config()
QUIET = Inputs(motion=0.2, presence=0.2)
SHADOW = Inputs(motion=0.2, presence=2.0)
BUSY = Inputs(motion=3.0, presence=3.0)


def _run(state: State, inputs: Inputs, seconds: float, config: Config = CFG) -> State:
    for _ in range(int(seconds * 10)):
        state = detector.step(state, inputs, 0.1, config)
    return state


def test_unknown_until_inputs_exist():
    state = _run(State(), Inputs(motion=None, presence=None), 1.0)
    assert state.label == UNKNOWN


def test_quiet_room_is_empty_and_switches_off_after_release_delay():
    state = _run(State(), QUIET, CFG.room_release_s - 0.5)
    assert state.label == EMPTY and state.room_on
    state = _run(state, QUIET, 1.0)
    assert not state.room_on


def test_motion_then_shadow_reads_moving_then_still():
    state = _run(State(), BUSY, 1.0)
    assert state.label == MOVING and state.room_on
    state = _run(state, SHADOW, 2.0)
    assert state.label == STILL and state.room_on


def test_still_person_is_held_long_after_a_motion_sensor_gives_up():
    config = Config(pir_timeout_s=5.0)
    state = _run(State(), BUSY, 1.0, config)
    state = _run(state, SHADOW, 20.0, config)

    assert state.label == STILL and state.room_on
    assert not state.pir_on and state.pir_wrong
    assert state.ledger.false_offs == 1


def test_leaving_releases_the_room_and_the_ledger_counts_savings():
    state = _run(State(), BUSY, 1.0)
    state = _run(state, QUIET, 60.0)

    assert state.label == EMPTY and not state.room_on
    assert state.ledger.empty_s > 50
    assert state.ledger.saved_wh == pytest.approx(CFG.load_w * state.ledger.empty_s / 3600, rel=1e-6)
    # the motion sensor was still burning for most of its timeout
    assert state.ledger.pir_wasted_wh > 0


def test_clear_breathing_holds_presence_when_shadow_is_weak():
    weak_shadow_breathing = Inputs(motion=0.2, presence=0.6, breath_quality=0.8)
    state = _run(State(), BUSY, 1.0)
    state = _run(state, weak_shadow_breathing, 10.0)
    assert state.label == STILL


def test_brief_dropout_of_shadow_does_not_release_a_still_person():
    state = _run(State(), BUSY, 1.0)
    state = _run(state, SHADOW, 3.0)
    state = _run(state, QUIET, CFG.still_exit_s - 0.5)
    assert state.label == STILL
    state = _run(state, QUIET, 1.0)
    assert state.label == EMPTY


def test_reset_ledger_zeroes_counts_only():
    state = _run(State(), QUIET, 30.0)
    cleared = detector.reset_ledger(state)
    assert cleared.ledger.session_s == 0 and cleared.label == state.label


def test_confidence_is_bounded_and_zero_without_inputs():
    assert detector.confidence(Inputs(None, None), UNKNOWN) == 0.0
    for inputs, label in ((BUSY, MOVING), (SHADOW, STILL), (QUIET, EMPTY)):
        assert 0.5 < detector.confidence(inputs, label) <= 1.0


# ---------- end to end on simulated radio ----------

def _play(scenes, seed=7):
    """Run a story through the whole chain; calibrate on the first 10 s."""
    buffer = pipeline.LinkBuffer("sim")
    state, baseline, last_tick = State(), None, 0.0
    truth_and_label = []
    for t, frame, truth in sim.frames(scenes, seed=seed):
        buffer.add(t, frame.amplitude, frame.rssi)
        if t - last_tick < 0.1:
            continue
        dt, last_tick = t - last_tick, t
        if baseline is None and buffer.seconds_held() >= pipeline.CALIBRATION_S:
            baseline = pipeline.calibrate(buffer)
        reading = pipeline.read_link(buffer, baseline, t)
        if reading is None:
            continue
        inputs = detector.to_inputs(reading.motion_raw, reading.shadow_raw,
                                    reading.breath.quality, baseline, CFG)
        state = detector.step(state, inputs, dt, CFG)
        truth_and_label.append((t, truth, state.label, reading))
    return truth_and_label, state


def test_simulated_story_is_labelled_correctly_away_from_transitions():
    scenes = [sim.Scene(EMPTY, 14), sim.Scene(MOVING, 6), sim.Scene(STILL, 30),
              sim.Scene(MOVING, 5), sim.Scene(EMPTY, 20)]
    results, final = _play(scenes)

    # ignore the calibration period and 3 s after each change of scene
    edges = np.cumsum([s.seconds for s in scenes])
    settled = [(truth, label) for t, truth, label, _ in results
               if t > 11 and all(not (edge <= t < edge + 3.5) for edge in edges)]
    correct = sum(truth == label for truth, label in settled)

    assert correct / len(settled) > 0.95
    assert final.label == EMPTY and not final.room_on


def test_simulated_breathing_rate_is_recovered_while_still():
    scenes = [sim.Scene(EMPTY, 12), sim.Scene(MOVING, 3), sim.Scene(STILL, 40, breath_bpm=16.0)]
    results, _ = _play(scenes)
    reading = results[-1][3]
    assert reading.breath.bpm == pytest.approx(16.0, abs=1.5)
    assert reading.breath.quality > 0.5


def test_link_buffer_fills_gaps_and_reports_quality():
    buffer = pipeline.LinkBuffer("gap")
    amplitude = np.full(56, 30.0)
    for i in range(40):
        buffer.add(i * 0.01, amplitude, -40)
    buffer.add(1.4, amplitude, -40)          # one second of silence, then a frame
    buffer.add(1.46, amplitude, -40)
    assert buffer.seconds_held() > 1.0
    assert buffer.quality() < 0.6
    assert pipeline.read_link(buffer, None, 1.46).shadow_raw is None
