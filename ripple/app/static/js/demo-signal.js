// Synthetic radio frames for demo mode: spectrum, delta and a breathing sample.
import { clamp } from './format.js';

export const SUBCARRIERS = 56;
export const BREATH_BPM = 14.2;

const NOISE_FLOOR = 0.035;
const CHURN_NOISE = 0.12;
const SPECTRUM_COUPLING = 0.3;
const BREATH_MOD = 0.18;

// Roughly gaussian noise with standard deviation close to `scale`.
export function noise(scale) {
  return (Math.random() + Math.random() + Math.random() - 1.5) * scale * 2;
}

function baseline(x) {
  return 0.55 + 0.18 * Math.sin(x * 7.1 + 0.6) + 0.09 * Math.cos(x * 17.3);
}

// A still body: a fixed "shadow" on some channels, fixed for a given seat.
function shadow(x) {
  const bump = 0.46 * Math.exp(-((x - 0.32) ** 2) / 0.008);
  const dip = -0.34 * Math.exp(-((x - 0.71) ** 2) / 0.012);
  return bump + dip + 0.1 * Math.sin(x * 11);
}

// A moving body: travelling interference across all channels.
function churn(x, t) {
  return 0.62 * Math.sin(x * 9 + t * 5.3) * Math.cos(t * 1.7 + x * 4) + 0.3 * Math.sin(x * 23 - t * 8.1);
}

// body = { m: motion 0..1, p: presence 0..1, phase: breathing phase in radians }
export function makeFrame(body, t) {
  const swell = 1 + BREATH_MOD * Math.sin(body.phase);
  const noiseScale = NOISE_FLOOR + CHURN_NOISE * body.m;
  const delta = Array.from({ length: SUBCARRIERS }, (_, k) => {
    const x = k / (SUBCARRIERS - 1);
    const v = body.p * shadow(x) * swell + body.m * churn(x, t) + noise(noiseScale);
    return clamp(v, -1, 1);
  });
  const spectrum = delta.map((d, k) => clamp(baseline(k / (SUBCARRIERS - 1)) + SPECTRUM_COUPLING * d, 0, 1));
  return Object.freeze({ spectrum: Object.freeze(spectrum), delta: Object.freeze(delta) });
}

export function breathSample(body) {
  const still = body.p * (1 - body.m) * 0.85 * Math.sin(body.phase);
  const thrash = body.m * noise(0.6);
  return clamp(still + thrash + noise(0.05), -1, 1);
}

export function motionValue(body) {
  const breathing = body.p * 0.16 * (0.5 + 0.5 * Math.sin(body.phase));
  return Math.max(0, 0.06 + body.m * 1.75 + breathing + noise(0.03 + 0.15 * body.m));
}

export function presenceValue(body) {
  return Math.max(0, 0.3 + body.p * 1.5 + body.m * 0.6 + noise(0.04));
}
