// Small pure helpers for numbers and text. No DOM access here.

const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;
const WH_PER_KWH = 1000;
const SMALL_ENERGY_WH = 10;

export const isNum = (v) => typeof v === 'number' && Number.isFinite(v);

export const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

export function formatDuration(seconds) {
  if (!isNum(seconds) || seconds < 0) return '—';
  if (seconds < SECONDS_PER_MINUTE) return `${Math.floor(seconds)} s`;
  if (seconds < SECONDS_PER_HOUR) {
    const m = Math.floor(seconds / SECONDS_PER_MINUTE);
    const s = Math.floor(seconds % SECONDS_PER_MINUTE);
    return `${m} min ${String(s).padStart(2, '0')} s`;
  }
  const h = Math.floor(seconds / SECONDS_PER_HOUR);
  const m = Math.floor((seconds % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE);
  return `${h} h ${String(m).padStart(2, '0')} min`;
}

export function formatEnergy(wh) {
  if (!isNum(wh)) return Object.freeze({ value: '—', unit: '' });
  if (Math.abs(wh) >= WH_PER_KWH) {
    return Object.freeze({ value: (wh / WH_PER_KWH).toFixed(2), unit: 'kWh' });
  }
  const digits = Math.abs(wh) < SMALL_ENERGY_WH ? 1 : 0;
  return Object.freeze({ value: wh.toFixed(digits), unit: 'Wh' });
}

export function formatEnergyText(wh) {
  const e = formatEnergy(wh);
  return e.unit ? `${e.value} ${e.unit}` : e.value;
}

export function formatFixed(v, digits) {
  return isNum(v) ? v.toFixed(digits) : '—';
}

export function formatPercent(fraction) {
  return isNum(fraction) ? `${Math.round(clamp(fraction, 0, 1) * 100)}%` : '—';
}
