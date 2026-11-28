// The pond: the metaphor made literal. Movement throws ripples whose size and
// energy follow `motion`; a still person makes a slow swell at the breathing rate.
import { createSurface } from './canvas.js';
import { cssVar, prefersReducedMotion } from './dom.js';
import { clamp, isNum } from './format.js';

const RIPPLE_LIFE_MS = 2800;
const SPAWN_GAIN_MS = 420;
const MIN_SPAWN_MS = 150;
const MAX_SPAWN_MS = 2400;
const QUIET_MOTION = 0.12;
const MAX_ENERGY = 2.5;
const CONTOURS = 4;
const COMPASS_TICKS = 72;
const MAJOR_TICK_EVERY = 6;
const SWELL_DEPTH = 0.2;
const CORE_FRACTION = 0.13;
const HALO_FRACTION = 0.34;
const STATIC_RINGS_PER_MOTION = 3;
const MS_PER_MIN = 60000;

function palette() {
  return Object.freeze({
    ink: cssVar('--ink', '#13233a'),
    hair: cssVar('--ink-hair', 'rgba(19,35,58,0.09)'),
    signal: cssVar('--signal', '#d4500f'),
    sea: cssVar('--sea', '#0e7c66'),
    inert: cssVar('--inert', '#9aa0a8'),
  });
}

function drawChart(ctx, geo, colors) {
  ctx.strokeStyle = colors.hair;
  ctx.lineWidth = 1;
  ctx.setLineDash([2, 4]);
  for (let i = 1; i <= CONTOURS; i += 1) {
    ctx.beginPath();
    ctx.arc(geo.cx, geo.cy, (geo.r * i) / (CONTOURS + 1), 0, 2 * Math.PI);
    ctx.stroke();
  }
  ctx.setLineDash([]);
  ctx.strokeStyle = colors.ink;
  for (let i = 0; i < COMPASS_TICKS; i += 1) {
    const a = (i / COMPASS_TICKS) * 2 * Math.PI;
    const len = i % MAJOR_TICK_EVERY === 0 ? 9 : 4;
    ctx.beginPath();
    ctx.moveTo(geo.cx + Math.cos(a) * geo.r, geo.cy + Math.sin(a) * geo.r);
    ctx.lineTo(geo.cx + Math.cos(a) * (geo.r - len), geo.cy + Math.sin(a) * (geo.r - len));
    ctx.stroke();
  }
}

function drawRipples(ctx, geo, ripples, now, color) {
  ctx.strokeStyle = color;
  ripples.forEach((rp) => {
    const age = clamp((now - rp.born) / RIPPLE_LIFE_MS, 0, 1);
    const eased = 1 - (1 - age) ** 2;
    const strength = clamp(rp.energy / MAX_ENERGY, 0.15, 1);
    ctx.globalAlpha = (1 - age) ** 1.4 * (0.35 + 0.65 * strength);
    ctx.lineWidth = 1 + 3 * strength;
    ctx.beginPath();
    ctx.arc(geo.cx, geo.cy, geo.r * (0.08 + 0.9 * eased), 0, 2 * Math.PI);
    ctx.stroke();
  });
  ctx.globalAlpha = 1;
}

function coreColor(state, colors) {
  if (state === 'empty') return colors.sea;
  if (state === 'still' || state === 'moving') return colors.signal;
  return colors.inert;
}

function drawCore(ctx, geo, params, swell, colors) {
  const color = coreColor(params.state, colors);
  if (params.state === 'still') {
    ctx.globalAlpha = 0.18 + 0.12 * swell;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(geo.cx, geo.cy, geo.r * HALO_FRACTION * (1 + SWELL_DEPTH * swell), 0, 2 * Math.PI);
    ctx.fill();
    ctx.globalAlpha = 1;
  }
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(geo.cx, geo.cy, geo.r * CORE_FRACTION * (1 + SWELL_DEPTH * swell * 0.6), 0, 2 * Math.PI);
  ctx.fill();
}

function geometry(size) {
  const r = Math.max(1, Math.min(size.w, size.h) / 2 - 1);
  return Object.freeze({ cx: size.w / 2, cy: size.h / 2, r });
}

function spawnInterval(motion) {
  if (!isNum(motion) || motion < QUIET_MOTION) return Infinity;
  return clamp(SPAWN_GAIN_MS / motion, MIN_SPAWN_MS, MAX_SPAWN_MS);
}

function swellAt(params, now) {
  if (params.state !== 'still' || !isNum(params.bpm)) return 0;
  return Math.sin((2 * Math.PI * params.bpm * now) / MS_PER_MIN);
}

export function createPond(canvas) {
  const reduced = prefersReducedMotion();
  const colors = palette();
  let params = Object.freeze({ motion: 0, state: 'unknown', bpm: null });
  let ripples = Object.freeze([]);
  let lastSpawn = 0;
  let running = false;
  let kick = () => {};
  const surface = createSurface(canvas, () => kick());

  const paint = (now, swell, rings) => {
    const { ctx } = surface;
    const geo = geometry(surface.getSize());
    surface.clear();
    drawChart(ctx, geo, colors);
    drawRipples(ctx, geo, rings, now, params.state === 'empty' ? colors.ink : colors.signal);
    drawCore(ctx, geo, params, swell, colors);
  };

  const staticRings = () => {
    const count = Math.round(clamp(params.motion ?? 0, 0, 2) * STATIC_RINGS_PER_MOTION);
    return Array.from({ length: count }, (_, i) => ({ born: -((i + 1) / (count + 1)) * RIPPLE_LIFE_MS, energy: params.motion }));
  };

  const frame = (now) => {
    if (reduced) { paint(0, params.state === 'still' ? 1 : 0, staticRings()); running = false; return; }
    const alive = ripples.filter((rp) => now - rp.born < RIPPLE_LIFE_MS);
    const due = now - lastSpawn >= spawnInterval(params.motion);
    if (due) lastSpawn = now;
    const energy = clamp(params.motion ?? 0, 0, MAX_ENERGY);
    ripples = Object.freeze(due ? [...alive, Object.freeze({ born: now, energy })] : alive);
    paint(now, swellAt(params, now), ripples);
    running = ripples.length > 0 || swellAt(params, now + 1) !== 0 || spawnInterval(params.motion) !== Infinity;
    if (running) requestAnimationFrame(frame);
  };

  kick = () => {
    if (running) return;
    running = true;
    requestAnimationFrame(frame);
  };

  const set = (next) => {
    const same = next.state === params.state && next.motion === params.motion && next.bpm === params.bpm;
    if (same) return;
    params = Object.freeze({ ...next });
    kick();
  };

  return Object.freeze({ set });
}
