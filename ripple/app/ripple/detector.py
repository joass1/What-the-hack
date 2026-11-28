"""Decide empty / still / moving, and keep the energy ledger.

Everything here is a pure function over frozen dataclasses: `step(state,
inputs, dt)` returns a new state. No clocks, no I/O.

How the decision is made, in plain words:
  moving  the radio pattern is wobbling more than the empty room ever did.
  still   it is not wobbling, but the settled pattern is not the empty room's:
          a body is casting a radio shadow (and, when we can see it, breathing).
  empty   quiet, and the pattern matches the empty room.
A motion-only sensor (PIR) is simulated alongside, so its timeouts and its
mistakes with still people can be shown and counted.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from .features import Baseline

EMPTY, STILL, MOVING, UNKNOWN = "empty", "still", "moving", "unknown"


@dataclass(frozen=True)
class Config:
    motion_factor: float = 2.2        # threshold = factor * empty-room motion + sigmas
    motion_sigmas: float = 5.0
    shadow_factor: float = 3.0        # threshold = factor * empty-room shadow spread
    motion_exit_ratio: float = 0.65   # hysteresis: leave "moving" below this
    shadow_exit_ratio: float = 0.7
    moving_enter_s: float = 0.15
    moving_exit_s: float = 0.7
    still_exit_s: float = 2.5         # shadow must be gone this long before "empty"
    breath_quality: float = 0.55      # breathing this clear counts as presence
    breath_shadow_floor: float = 0.45 # ...but only with at least this much shadow
    room_release_s: float = 4.0       # empty this long before the room switches off
    pir_timeout_s: float = 60.0
    load_w: float = 1500.0            # assumed room load (air-con + lights)


@dataclass(frozen=True)
class Inputs:
    motion: float | None       # ratio to the moving threshold (1.0 = threshold)
    presence: float | None     # ratio to the shadow threshold
    breath_quality: float = 0.0


@dataclass(frozen=True)
class Ledger:
    session_s: float = 0.0
    empty_s: float = 0.0          # time Ripple had the room switched off
    occupied_s: float = 0.0
    saved_wh: float = 0.0         # versus a room that is simply left on
    pir_wasted_wh: float = 0.0    # motion sensor still on while the room was empty
    false_offs: int = 0           # motion sensor switched off on a person


@dataclass(frozen=True)
class State:
    label: str = UNKNOWN
    since_s: float = 0.0
    above_s: float = 0.0          # how long motion has been above the enter threshold
    below_s: float = 0.0          # how long motion has been below the exit threshold
    clear_s: float = 0.0          # how long the shadow has been gone
    room_on: bool = True
    empty_for_s: float = 0.0
    pir_on: bool = True
    pir_remaining_s: float = 60.0
    pir_wrong: bool = False
    ledger: Ledger = Ledger()


def motion_threshold(baseline: Baseline, config: Config) -> float:
    return config.motion_factor * baseline.motion_mean + config.motion_sigmas * baseline.motion_sigma


def shadow_threshold(baseline: Baseline, config: Config) -> float:
    return config.shadow_factor * baseline.shadow_scale


def to_inputs(motion_raw: float, shadow_raw: float | None, breath_quality: float,
              baseline: Baseline | None, config: Config) -> Inputs:
    """Scale raw link numbers by the baseline's thresholds."""
    if baseline is None or shadow_raw is None:
        return Inputs(motion=None, presence=None, breath_quality=breath_quality)
    return Inputs(
        motion=motion_raw / max(motion_threshold(baseline, config), 1e-9),
        presence=shadow_raw / max(shadow_threshold(baseline, config), 1e-9),
        breath_quality=breath_quality,
    )


def confidence(inputs: Inputs, label: str) -> float:
    """A rough 0..1 for how far the inputs are from the nearest threshold."""
    if inputs.motion is None or inputs.presence is None:
        return 0.0
    if label == MOVING:
        margin = inputs.motion - 1.0
    elif label == STILL:
        margin = min(inputs.presence - 1.0, 1.0 - inputs.motion)
    else:
        margin = min(1.0 - inputs.presence, 1.0 - inputs.motion)
    return float(min(max(0.5 + margin, 0.0), 1.0))


def step(state: State, inputs: Inputs, dt: float, config: Config) -> State:
    """Advance the detector by `dt` seconds."""
    if inputs.motion is None or inputs.presence is None:
        return replace(state, label=UNKNOWN, since_s=state.since_s + dt
                       if state.label == UNKNOWN else 0.0)
    label, timers = _next_label(state, inputs, dt, config)
    since = state.since_s + dt if label == state.label else 0.0
    progressed = replace(state, label=label, since_s=since, **timers)
    with_room = _update_room(progressed, dt, config)
    with_pir = _update_pir(with_room, inputs, dt, config)
    return replace(with_pir, ledger=_update_ledger(with_pir, state, dt, config))


def _next_label(state: State, inputs: Inputs, dt: float, config: Config) -> tuple[str, dict]:
    above = state.above_s + dt if inputs.motion >= 1.0 else 0.0
    below = state.below_s + dt if inputs.motion < config.motion_exit_ratio else 0.0
    shadow_gone = inputs.presence < (config.shadow_exit_ratio if state.label == STILL else 1.0)
    breathing_here = (inputs.breath_quality >= config.breath_quality
                      and inputs.presence >= config.breath_shadow_floor)
    present = (not shadow_gone) or breathing_here
    clear = 0.0 if present else state.clear_s + dt
    timers = {"above_s": above, "below_s": below, "clear_s": clear}

    if state.label == MOVING:
        if below < config.moving_exit_s:
            return MOVING, timers
        return (STILL if present else EMPTY), timers
    if above >= config.moving_enter_s:
        return MOVING, timers
    if present:
        return STILL, timers
    if state.label == STILL and clear < config.still_exit_s:
        return STILL, timers
    return EMPTY, timers


def _update_room(state: State, dt: float, config: Config) -> State:
    if state.label != EMPTY:
        return replace(state, room_on=True, empty_for_s=0.0)
    empty_for = state.empty_for_s + dt
    return replace(state, empty_for_s=empty_for, room_on=empty_for < config.room_release_s)


def _update_pir(state: State, inputs: Inputs, dt: float, config: Config) -> State:
    """A motion-only sensor: any motion restarts its timer; it never sees stillness."""
    if inputs.motion is not None and inputs.motion >= 1.0:
        return replace(state, pir_on=True, pir_remaining_s=config.pir_timeout_s, pir_wrong=False)
    remaining = max(state.pir_remaining_s - dt, 0.0)
    pir_on = remaining > 0.0
    wrong = (not pir_on) and state.label == STILL
    return replace(state, pir_on=pir_on, pir_remaining_s=remaining, pir_wrong=wrong)


def _update_ledger(state: State, previous: State, dt: float, config: Config) -> Ledger:
    ledger = state.ledger
    hours = dt / 3600.0
    room_off = not state.room_on
    pir_idle_burn = state.pir_on and room_off
    new_false_off = state.pir_wrong and not previous.pir_wrong
    return Ledger(
        session_s=ledger.session_s + dt,
        empty_s=ledger.empty_s + (dt if room_off else 0.0),
        occupied_s=ledger.occupied_s + (0.0 if room_off else dt),
        saved_wh=ledger.saved_wh + (config.load_w * hours if room_off else 0.0),
        pir_wasted_wh=ledger.pir_wasted_wh + (config.load_w * hours if pir_idle_burn else 0.0),
        false_offs=ledger.false_offs + (1 if new_false_off else 0),
    )


def reset_ledger(state: State) -> State:
    return replace(state, ledger=Ledger())
