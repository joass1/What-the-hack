"""Signal features, as pure functions on numpy arrays.

Vocabulary used everywhere:
  shape    one frame's amplitudes divided by their own mean. This cancels the
           receiver's automatic gain, so only the *pattern* across sub-carriers
           is left.
  bins     shapes averaged into fixed time slots (BIN_HZ per second), which
           evens out packet jitter and cuts noise.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

BIN_HZ = 20.0
MOTION_WINDOW_S = 1.0
PRESENCE_WINDOW_S = 1.5

BREATH_HZ = 10.0
BREATH_WINDOW_S = 30.0
BREATH_MIN_S = 12.0
BREATH_BAND_BPM = (8.0, 30.0)
BREATH_FILTER_HZ = (0.1, 0.6)
BREATH_WAVE_POINTS = 300

MIN_SIGMA = 0.004          # floor for per-sub-carrier baseline spread
MIN_RSSI_SIGMA = 0.6       # dB
EPS = 1e-9


def to_shape(amplitude: np.ndarray) -> np.ndarray | None:
    """Amplitudes divided by their mean. None if the frame is blank."""
    mean = float(amplitude.mean())
    if mean < 1.0:
        return None
    return amplitude / mean


def motion_level(bins: np.ndarray) -> float:
    """How much the pattern is wobbling right now.

    `bins` is (time, sub-carrier), newest last. The level is the spread over
    time of each sub-carrier, averaged over sub-carriers. A slow straight
    drift is removed first so that a person settling does not read as motion
    for ever.
    """
    if bins.shape[0] < 4:
        return 0.0
    detrended = signal.detrend(bins, axis=0, type="linear")
    return float(detrended.std(axis=0).mean())


@dataclass(frozen=True)
class Baseline:
    """What the empty room looks like."""

    shape: np.ndarray          # mean shape, per sub-carrier
    sigma: np.ndarray          # natural spread of window means, per sub-carrier
    rssi: float
    rssi_sigma: float
    motion_mean: float         # motion level while empty
    motion_sigma: float
    shadow_scale: float        # typical shadow distance while empty


def window_means(bins: np.ndarray, window: int) -> np.ndarray:
    """Means of consecutive non-overlapping windows, shape (n_windows, sub-carriers)."""
    count = bins.shape[0] // window
    if count == 0:
        return np.empty((0, bins.shape[1]))
    return bins[: count * window].reshape(count, window, -1).mean(axis=1)


def build_baseline(bins: np.ndarray, rssi: np.ndarray) -> Baseline | None:
    """Summarise a stretch of empty-room bins. Needs a few seconds of data."""
    motion_win = int(MOTION_WINDOW_S * BIN_HZ)
    presence_win = int(PRESENCE_WINDOW_S * BIN_HZ)
    if bins.shape[0] < 4 * presence_win:
        return None
    means = window_means(bins, presence_win)
    shape = bins.mean(axis=0)
    sigma = np.maximum(means.std(axis=0), MIN_SIGMA)
    rssi_means = window_means(rssi.reshape(-1, 1), presence_win).ravel()
    rssi_base = float(rssi.mean())
    rssi_sigma = max(float(rssi_means.std()), MIN_RSSI_SIGMA)
    motions = np.array([
        motion_level(bins[i:i + motion_win])
        for i in range(0, bins.shape[0] - motion_win + 1, motion_win // 2)
    ])
    distances = np.array([
        _shadow_raw(m, r, shape, sigma, rssi_base, rssi_sigma)
        for m, r in zip(means, rssi_means)
    ])
    return Baseline(
        shape=shape,
        sigma=sigma,
        rssi=rssi_base,
        rssi_sigma=rssi_sigma,
        motion_mean=float(motions.mean()),
        motion_sigma=float(motions.std()),
        shadow_scale=max(float(np.percentile(distances, 95)), 0.5),
    )


def _shadow_raw(mean_shape: np.ndarray, mean_rssi: float, base_shape: np.ndarray,
                sigma: np.ndarray, base_rssi: float, rssi_sigma: float) -> float:
    shape_term = float(np.sqrt(np.mean(((mean_shape - base_shape) / sigma) ** 2)))
    rssi_term = abs(mean_rssi - base_rssi) / rssi_sigma
    return float(np.hypot(shape_term, rssi_term))


def shadow_distance(bins: np.ndarray, rssi: np.ndarray, baseline: Baseline) -> float:
    """How far the settled pattern is from the empty room, in baseline spreads.

    A body in or near the radio path casts a "shadow": the pattern across
    sub-carriers and the received power both shift and stay shifted, whether
    or not the person moves.
    """
    return _shadow_raw(bins.mean(axis=0), float(rssi.mean()), baseline.shape,
                       baseline.sigma, baseline.rssi, baseline.rssi_sigma)


def delta_row(shape: np.ndarray, baseline: Baseline | None) -> np.ndarray:
    """Per-sub-carrier deviation from the empty room, clipped to -1..1 for drawing."""
    if baseline is None or baseline.shape.shape != shape.shape:
        return np.zeros_like(shape)
    return np.clip((shape - baseline.shape) / (8.0 * baseline.sigma), -1.0, 1.0)


@dataclass(frozen=True)
class Breath:
    bpm: float | None
    quality: float             # 0..1, how much of the band's energy is in one peak
    wave: np.ndarray           # -1..1, newest last


NO_BREATH = Breath(bpm=None, quality=0.0, wave=np.zeros(0))


def breathing(series: np.ndarray, hz: float = BREATH_HZ) -> Breath:
    """Estimate breathing from (time, sub-carrier) shapes sampled at `hz`.

    Chest movement changes path lengths by millimetres, which shows up as a
    slow, regular rise and fall on some sub-carriers. Steps: band-pass each
    sub-carrier to 0.1-0.6 Hz, take the strongest common component (first
    principal component), find the dominant frequency inside 8-30 breaths per
    minute. Quality is the share of in-band energy sitting at that peak.
    """
    if series.shape[0] < int(BREATH_MIN_S * hz):
        return NO_BREATH
    sos = signal.butter(2, BREATH_FILTER_HZ, btype="bandpass", fs=hz, output="sos")
    filtered = signal.sosfiltfilt(sos, series - series.mean(axis=0), axis=0)
    component = _first_component(filtered)
    peak = float(np.abs(component).max())
    if peak < EPS:
        return NO_BREATH
    wave = (component / peak)[-BREATH_WAVE_POINTS:]

    window = component * np.hanning(component.size)
    padded = max(2048, 1 << int(np.ceil(np.log2(component.size * 4))))
    power = np.abs(np.fft.rfft(window, padded)) ** 2
    freqs_bpm = np.fft.rfftfreq(padded, 1.0 / hz) * 60.0
    band = (freqs_bpm >= BREATH_BAND_BPM[0]) & (freqs_bpm <= BREATH_BAND_BPM[1])
    wide = (freqs_bpm >= 3.0) & (freqs_bpm <= 60.0)
    if not band.any() or power[wide].sum() < EPS:
        return Breath(bpm=None, quality=0.0, wave=wave)
    peak_index = int(np.argmax(np.where(band, power, 0.0)))
    resolution = freqs_bpm[1] - freqs_bpm[0]
    half_width = max(1, int(round(2.5 / resolution)))
    near = slice(max(peak_index - half_width, 0), peak_index + half_width + 1)
    quality = float(power[near].sum() / power[wide].sum())
    return Breath(bpm=float(freqs_bpm[peak_index]), quality=min(quality, 1.0), wave=wave)


def _first_component(matrix: np.ndarray) -> np.ndarray:
    """Projection of the rows onto the direction of greatest variance."""
    _, _, vt = np.linalg.svd(matrix, full_matrices=False)
    return matrix @ vt[0]
