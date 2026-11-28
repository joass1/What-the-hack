"""A physics-flavoured fake radio link, for tests and for running with no board.

The channel is a handful of paths (direct plus reflections). A person adds one
more reflected path and dims the direct one. When they move, their path length
changes quickly; when they sit still, it only changes by millimetres as they
breathe. Output is the same `CsiFrame` the real board produces.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

import numpy as np

from .detector import EMPTY, MOVING, STILL
from .protocol import CsiFrame

CARRIER_HZ = 2.462e9            # Wi-Fi channel 11
SUBCARRIER_SPACING_HZ = 312_500.0
LIGHT_SPEED = 299_792_458.0
SUBCARRIER_INDEX = np.array(list(range(-28, 0)) + list(range(1, 29)))
STATIC_PATHS_M = ((1.5, 1.0), (2.9, 0.45), (4.3, 0.3), (6.1, 0.2))   # (length, gain)
PERSON_PATH_M = 2.1
PERSON_GAIN = 0.35
DIRECT_DIMMING = 0.7            # a body in the way blocks part of the direct path
BREATH_TRAVEL_M = 0.006
WALK_SPEED_M_S = 0.6
AMPLITUDE_COUNTS = 34.0
NOISE_COUNTS = 0.7
GAIN_JITTER = 0.03


@dataclass(frozen=True)
class Scene:
    """One stretch of the story: what is in the room, and for how long."""

    label: str
    seconds: float
    breath_bpm: float = 14.0


def frames(scenes: list[Scene], rate_hz: float = 100.0, seed: int = 7,
           src: str = "51b0") -> Iterator[tuple[float, CsiFrame, str]]:
    """Yield (time, frame, true label) for the given story."""
    rng = np.random.default_rng(seed)
    freqs = CARRIER_HZ + SUBCARRIER_INDEX * SUBCARRIER_SPACING_HZ
    t = 0.0
    seq = 0
    walk_offset = 0.0
    for scene in scenes:
        steps = int(scene.seconds * rate_hz)
        for _ in range(steps):
            person_path = None
            if scene.label == MOVING:
                walk_offset += rng.normal(WALK_SPEED_M_S, 0.3) / rate_hz
                person_path = PERSON_PATH_M + 0.8 * np.sin(walk_offset * 2.0) + walk_offset * 0.05
            elif scene.label == STILL:
                breath = np.sin(2 * np.pi * scene.breath_bpm / 60.0 * t)
                person_path = PERSON_PATH_M + BREATH_TRAVEL_M * breath
            amplitude, rssi = _measure(freqs, person_path, rng)
            yield t, CsiFrame(src=src, seq=seq & 0xFFFF, board_ms=int(t * 1000),
                              rssi=rssi, amplitude=amplitude), scene.label
            t += 1.0 / rate_hz
            seq += 1


def _measure(freqs: np.ndarray, person_path: float | None,
             rng: np.random.Generator) -> tuple[np.ndarray, int]:
    response = np.zeros(freqs.size, dtype=complex)
    for index, (length, gain) in enumerate(STATIC_PATHS_M):
        dimming = DIRECT_DIMMING if (index == 0 and person_path is not None) else 1.0
        response += gain * dimming * np.exp(-2j * np.pi * freqs * length / LIGHT_SPEED)
    if person_path is not None:
        response += PERSON_GAIN * np.exp(-2j * np.pi * freqs * person_path / LIGHT_SPEED)
    power_db = 10 * np.log10(np.mean(np.abs(response) ** 2))
    rssi = int(round(-42.0 + power_db + rng.normal(0.0, 0.4)))
    # The chip's automatic gain puts every frame at about the same level.
    scaled = response / np.mean(np.abs(response)) * AMPLITUDE_COUNTS
    scaled = scaled * (1.0 + rng.normal(0.0, GAIN_JITTER))
    noisy = scaled + rng.normal(0.0, NOISE_COUNTS, freqs.size) + 1j * rng.normal(0.0, NOISE_COUNTS, freqs.size)
    quantised = np.round(noisy.real) + 1j * np.round(noisy.imag)
    return np.abs(quantised).astype(np.float32), rssi


DEMO_STORY = [
    Scene(EMPTY, 14.0),
    Scene(MOVING, 6.0),
    Scene(STILL, 30.0),
    Scene(MOVING, 5.0),
    Scene(EMPTY, 25.0),
]
