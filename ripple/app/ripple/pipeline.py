"""Streaming side of the signal chain: frames in, link readings out.

One `LinkBuffer` per radio link collects frames into fixed time bins and
keeps the last 45 seconds. `read_link` turns a buffer into the numbers the
detector needs. Time always comes from the caller (frame timestamps), never
from the wall clock, so a recording replays exactly as it happened.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np

from . import features
from .features import Baseline, Breath

HISTORY_S = 45.0
RATE_WINDOW_S = 2.0
CALIBRATION_S = 10.0


@dataclass(frozen=True)
class LinkReading:
    """Everything known about one link at one moment."""

    link_id: str
    hz: float                  # frames per second
    rssi: float
    quality: float             # share of recent time bins that held a real frame
    motion_raw: float
    shadow_raw: float | None   # None until there is a baseline
    spectrum: np.ndarray       # latest shape, scaled 0..1 for drawing
    delta: np.ndarray          # deviation from the empty room, -1..1
    breath: Breath


class LinkBuffer:
    """Time-binned recent history of one radio link."""

    def __init__(self, link_id: str) -> None:
        self.link_id = link_id
        maxlen = int(HISTORY_S * features.BIN_HZ)
        self._bins: deque[np.ndarray] = deque(maxlen=maxlen)
        self._rssi: deque[float] = deque(maxlen=maxlen)
        self._real: deque[bool] = deque(maxlen=maxlen)
        self._times: deque[float] = deque(maxlen=int(RATE_WINDOW_S * 400))
        self._slot: int | None = None
        self._sum: np.ndarray | None = None
        self._rssi_sum = 0.0
        self._count = 0

    def add(self, t: float, amplitude: np.ndarray, rssi: float) -> None:
        """Add one frame received at time `t` (seconds)."""
        shape = features.to_shape(amplitude)
        if shape is None:
            return
        if self._sum is not None and shape.shape != self._sum.shape:
            self._reset()
        slot = int(t * features.BIN_HZ)
        if self._slot is None:
            self._slot = slot
        elif slot > self._slot:
            self._close_slots(slot)
        elif slot < self._slot:
            return                      # out-of-order frame: drop
        self._sum = shape.copy() if self._sum is None or self._count == 0 else self._sum + shape
        self._rssi_sum += rssi
        self._count += 1
        self._times.append(t)

    def _reset(self) -> None:
        self._bins.clear()
        self._rssi.clear()
        self._real.clear()
        self._slot = None
        self._sum = None
        self._rssi_sum = 0.0
        self._count = 0

    def _close_slots(self, new_slot: int) -> None:
        """Finish the open slot and fill any skipped ones with the last value."""
        if self._count > 0 and self._sum is not None:
            self._bins.append(self._sum / self._count)
            self._rssi.append(self._rssi_sum / self._count)
            self._real.append(True)
        gap = min(new_slot - self._slot - 1, self._bins.maxlen or 0)
        if self._bins:
            for _ in range(gap):
                self._bins.append(self._bins[-1])
                self._rssi.append(self._rssi[-1])
                self._real.append(False)
        self._slot = new_slot
        self._rssi_sum = 0.0
        self._count = 0

    def seconds_held(self) -> float:
        return len(self._bins) / features.BIN_HZ

    def recent(self, seconds: float) -> tuple[np.ndarray, np.ndarray]:
        """Last `seconds` of (bins, rssi); may be shorter early on."""
        count = min(int(seconds * features.BIN_HZ), len(self._bins))
        if count == 0:
            return np.empty((0, 0)), np.empty(0)
        bins = np.array([self._bins[i] for i in range(len(self._bins) - count, len(self._bins))])
        rssi = np.array([self._rssi[i] for i in range(len(self._rssi) - count, len(self._rssi))])
        return bins, rssi

    def rate(self, now: float) -> float:
        recent = sum(1 for t in self._times if now - t <= RATE_WINDOW_S)
        return recent / RATE_WINDOW_S

    def quality(self) -> float:
        count = min(int(RATE_WINDOW_S * features.BIN_HZ), len(self._real))
        if count == 0:
            return 0.0
        return sum(list(self._real)[-count:]) / count

    def last_frame_time(self) -> float | None:
        return self._times[-1] if self._times else None


def read_link(buffer: LinkBuffer, baseline: Baseline | None, now: float) -> LinkReading | None:
    """Compute the current reading for one link, or None if it has no data yet."""
    motion_bins, _ = buffer.recent(features.MOTION_WINDOW_S)
    if motion_bins.shape[0] < 4:
        return None
    presence_bins, presence_rssi = buffer.recent(features.PRESENCE_WINDOW_S)
    latest = motion_bins[-1]
    usable = baseline is not None and baseline.shape.shape == latest.shape
    shadow = features.shadow_distance(presence_bins, presence_rssi, baseline) if usable else None
    return LinkReading(
        link_id=buffer.link_id,
        hz=buffer.rate(now),
        rssi=float(presence_rssi.mean()),
        quality=buffer.quality(),
        motion_raw=features.motion_level(motion_bins),
        shadow_raw=shadow,
        spectrum=np.clip(latest / (2.0 * max(float(latest.mean()), features.EPS)), 0.0, 1.0),
        delta=features.delta_row(latest, baseline if usable else None),
        breath=_breath_of(buffer),
    )


def _breath_of(buffer: LinkBuffer) -> Breath:
    bins, _ = buffer.recent(features.BREATH_WINDOW_S)
    step = int(round(features.BIN_HZ / features.BREATH_HZ))
    if bins.shape[0] < step * 2:
        return features.NO_BREATH
    usable = (bins.shape[0] // step) * step
    downsampled = bins[-usable:].reshape(usable // step, step, -1).mean(axis=1)
    return features.breathing(downsampled, features.BREATH_HZ)


def calibrate(buffer: LinkBuffer, seconds: float = CALIBRATION_S) -> Baseline | None:
    """Build an empty-room baseline from the buffer's most recent `seconds`."""
    bins, rssi = buffer.recent(seconds)
    if bins.shape[0] < int(seconds * features.BIN_HZ * 0.8):
        return None
    return features.build_baseline(bins, rssi)
