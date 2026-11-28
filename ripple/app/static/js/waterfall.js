// The "sea": a scrolling waterfall of per-sub-carrier deviation from the empty room.
// x = sub-carrier, y = time (newest at the top), colour = diverging scale centred on 0.
import { createSurface, hexToRgb } from './canvas.js';
import { cssVar } from './dom.js';
import { clamp } from './format.js';

const ROWS_PER_S = 10;
const HISTORY_S = 25;
const HISTORY_ROWS = ROWS_PER_S * HISTORY_S;
const LUT_SIZE = 256;
const GAMMA = 0.65;
const RGBA = 4;
const OPAQUE = 255;
const MARGIN = Object.freeze({ left: 44, right: 6, top: 6, bottom: 22 });
const TIME_TICK_S = 5;
const CHANNEL_TICKS = 4;
const MIN_COL_PX_FOR_RULES = 6;
const LABEL_PX = 11;

function buildLut() {
  const neg = hexToRgb(cssVar('--wf-neg', '#1f5296'));
  const zero = hexToRgb(cssVar('--wf-zero', '#f6f2e8'));
  const pos = hexToRgb(cssVar('--wf-pos', '#d4500f'));
  const lut = new Uint8ClampedArray(LUT_SIZE * 3);
  for (let i = 0; i < LUT_SIZE; i += 1) {
    const v = (i / (LUT_SIZE - 1)) * 2 - 1;
    const t = Math.abs(v) ** GAMMA;
    const end = v < 0 ? neg : pos;
    for (let c = 0; c < 3; c += 1) lut[i * 3 + c] = zero[c] + (end[c] - zero[c]) * t;
  }
  return Object.freeze({ lut, zero });
}

function plotRect(w, h) {
  return Object.freeze({
    x: MARGIN.left,
    y: MARGIN.top,
    w: Math.max(1, w - MARGIN.left - MARGIN.right),
    h: Math.max(1, h - MARGIN.top - MARGIN.bottom),
  });
}

function drawTimeAxis(ctx, plot, ink) {
  ctx.fillStyle = ink;
  ctx.textAlign = 'right';
  ctx.textBaseline = 'middle';
  for (let s = 0; s <= HISTORY_S; s += TIME_TICK_S) {
    const y = plot.y + (s / HISTORY_S) * plot.h;
    ctx.fillRect(plot.x - 5, Math.round(y), 5, 1);
    ctx.fillText(s === 0 ? 'now' : `−${s} s`, plot.x - 8, clamp(y, plot.y + 5, plot.y + plot.h - 5));
  }
}

function drawChannelAxis(ctx, plot, cols, ink) {
  if (cols < 2) return;
  ctx.fillStyle = ink;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  const colW = plot.w / cols;
  const ticks = Array.from({ length: CHANNEL_TICKS + 1 }, (_, i) => Math.round((i / CHANNEL_TICKS) * (cols - 1)));
  ticks.forEach((k) => {
    const x = plot.x + (k + 0.5) * colW;
    ctx.fillRect(Math.round(x), plot.y + plot.h, 1, 4);
    ctx.fillText(k === 0 ? 'ch 1' : String(k + 1), x, plot.y + plot.h + 6);
  });
}

function drawColumnRules(ctx, plot, cols, paper) {
  const colW = plot.w / cols;
  if (colW < MIN_COL_PX_FOR_RULES) return;
  ctx.fillStyle = paper;
  for (let k = 1; k < cols; k += 1) ctx.fillRect(Math.round(plot.x + k * colW), plot.y, 1, plot.h);
}

export function createWaterfall(canvas, onCount) {
  let dirty = true;
  const surface = createSurface(canvas, () => { dirty = true; });
  const buffer = document.createElement('canvas');
  const bctx = buffer.getContext('2d');
  const { lut, zero } = buildLut();
  const ink = cssVar('--ink-soft', '#3c4a60');
  const frameInk = cssVar('--ink', '#13233a');
  const font = `${LABEL_PX}px ${cssVar('--font-mono', 'Consolas, monospace')}`;
  let cols = 0;
  let image = null;

  const reset = (n) => {
    cols = n;
    buffer.width = n;
    buffer.height = HISTORY_ROWS;
    image = bctx.createImageData(n, HISTORY_ROWS);
    for (let i = 0; i < image.data.length; i += RGBA) {
      image.data.set([zero[0], zero[1], zero[2], OPAQUE], i);
    }
    if (onCount) onCount(n);
  };

  const push = (row) => {
    if (!row || row.length === 0) return;
    if (row.length !== cols) reset(row.length);
    const data = image.data;
    const stride = cols * RGBA;
    data.copyWithin(stride, 0, data.length - stride);
    row.forEach((v, k) => {
      const i = clamp(Math.round(((v + 1) / 2) * (LUT_SIZE - 1)), 0, LUT_SIZE - 1) * 3;
      data.set([lut[i], lut[i + 1], lut[i + 2], OPAQUE], k * RGBA);
    });
    dirty = true;
  };

  const draw = () => {
    if (!dirty) return;
    dirty = false;
    const { ctx } = surface;
    const { w, h } = surface.getSize();
    const plot = plotRect(w, h);
    ctx.clearRect(0, 0, w, h);
    ctx.font = font;
    if (image) {
      bctx.putImageData(image, 0, 0);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(buffer, plot.x, plot.y, plot.w, plot.h);
      drawColumnRules(ctx, plot, cols, `rgba(${zero.join(',')},0.35)`);
    }
    ctx.strokeStyle = frameInk;
    ctx.lineWidth = 1;
    ctx.strokeRect(plot.x - 0.5, plot.y - 0.5, plot.w + 1, plot.h + 1);
    drawTimeAxis(ctx, plot, ink);
    drawChannelAxis(ctx, plot, cols, ink);
  };

  const clear = () => {
    cols = 0;
    image = null;
    dirty = true;
  };

  return Object.freeze({ push, draw, clear });
}
