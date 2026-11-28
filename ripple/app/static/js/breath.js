// Breathing trace: the breath.wave line, big bpm numerals and a quality meter.
// Below the quality floor (or with no bpm) it greys out and says so.
import { createSurface } from './canvas.js';
import { byId, cssVar, setData, setScaleX, setText } from './dom.js';
import { isNum } from './format.js';

export const QUALITY_FLOOR = 0.4;
const WAVE_SAMPLES = 300;
const SAMPLE_HZ = 10;
const WINDOW_S = WAVE_SAMPLES / SAMPLE_HZ;
const LABEL_PX = 11;
const PAD = Object.freeze({ left: 4, right: 40, top: 6, bottom: 6 });
const TICK_S = 10;

function drawGuides(ctx, area, colors, font) {
  ctx.strokeStyle = colors.hair;
  ctx.lineWidth = 1;
  ctx.setLineDash([3, 4]);
  ctx.beginPath();
  ctx.moveTo(area.x, area.mid);
  ctx.lineTo(area.x + area.w, area.mid);
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.font = font;
  ctx.fillStyle = colors.label;
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  for (let s = 0; s <= WINDOW_S; s += TICK_S) {
    const x = area.x + area.w - (s / WINDOW_S) * area.w;
    ctx.fillRect(Math.round(x), area.y + area.h - 4, 1, 4);
  }
  ctx.fillText('now', area.x + area.w + 6, area.mid);
}

function drawWave(ctx, area, wave, color, lineWidth) {
  if (wave.length < 2) return;
  const step = area.w / (WAVE_SAMPLES - 1);
  const offset = WAVE_SAMPLES - wave.length;
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineJoin = 'round';
  ctx.beginPath();
  wave.forEach((v, i) => {
    const x = area.x + (offset + i) * step;
    const y = area.mid - v * (area.h / 2) * 0.92;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
}

// A rate is only shown when the signal is good and Ripple thinks someone is here:
// an "empty" verdict next to a breathing rate would contradict itself.
export function isBreathClear(breath, state) {
  if (state === 'empty') return false;
  return Boolean(breath) && isNum(breath.bpm) && isNum(breath.quality) && breath.quality >= QUALITY_FLOOR;
}

export function createBreath() {
  const root = byId('breath');
  const els = Object.freeze({
    bpm: byId('breath-bpm'),
    unit: byId('breath-unit'),
    fill: byId('breath-quality'),
    qnum: byId('breath-quality-num'),
  });
  const colors = Object.freeze({
    ink: cssVar('--ink', '#13233a'),
    inert: cssVar('--inert', '#9aa0a8'),
    hair: cssVar('--ink-line', 'rgba(19,35,58,0.22)'),
    label: cssVar('--ink-soft', '#3c4a60'),
  });
  const font = `${LABEL_PX}px ${cssVar('--font-mono', 'Consolas, monospace')}`;
  let lastWave = null;
  let lastClear = null;
  let dirty = true;
  const surface = createSurface(byId('breath-canvas'), () => { dirty = true; });

  const drawCanvas = () => {
    const { ctx } = surface;
    const { w, h } = surface.getSize();
    const areaH = Math.max(1, h - PAD.top - PAD.bottom);
    const area = Object.freeze({
      x: PAD.left, y: PAD.top, w: Math.max(1, w - PAD.left - PAD.right), h: areaH, mid: PAD.top + areaH / 2,
    });
    surface.clear();
    drawGuides(ctx, area, colors, font);
    drawWave(ctx, area, lastWave ?? [], lastClear ? colors.ink : colors.inert, lastClear ? 2.2 : 1.4);
  };

  const render = (breath, state) => {
    const clear = isBreathClear(breath, state);
    setData(root, 'clear', clear);
    setText(els.bpm, clear ? breath.bpm.toFixed(1) : '—');
    setText(els.unit, clear ? 'breaths per minute' : 'no clear breathing signal');
    const q = breath && isNum(breath.quality) ? breath.quality : 0;
    setScaleX(els.fill, q);
    setText(els.qnum, breath && isNum(breath.quality) ? q.toFixed(2) : '—');
    const wave = breath ? breath.wave : null;
    if (wave !== lastWave || clear !== lastClear) {
      lastWave = wave;
      lastClear = clear;
      dirty = true;
    }
  };

  const draw = () => {
    if (!dirty) return;
    dirty = false;
    drawCanvas();
  };

  return Object.freeze({ render, draw });
}
