// Demo mode: the kit sensors on the model room (sound, shake, near) and its
// temperature / humidity / light. Pure functions; each step returns new objects.
import { clamp } from './format.js';
import { noise } from './demo-signal.js';

const HIT_WINDOW_S = 0.3;
const HIT_RATE_PER_S = Object.freeze({ sound: 2.6, shake: 1.3, near: 0 });
const RIVAL_NAMES = Object.freeze(['sound', 'shake', 'near']);
const TEMP_C = 24;
const HUMIDITY = 60;
const LIGHT_ON = 1800;
const LIGHT_OFF = 300;
const LIGHT_RATE = 1.6;
const TEMP_SWING = 0.4;
const HUMIDITY_SWING = 1.5;
const TEMP_PERIOD_S = 40;
const HUMIDITY_PERIOD_S = 55;

export function initialRivals() {
  return Object.freeze(RIVAL_NAMES.map((name) => Object.freeze({ name, remaining_s: 0, lastHit: -Infinity })));
}

export function initialEnv() {
  return Object.freeze({ light: LIGHT_OFF });
}

// Like the simulated motion sensor, each kit sensor holds its lamp for the same
// timeout after the last time it could notice the person, so all of them give up
// together once the person sits still. Hits are random flashes while moving.
export function stepRivals(rivals, { moving, timeoutS, clock, dt }) {
  return Object.freeze(rivals.map((r) => {
    const rate = HIT_RATE_PER_S[r.name];
    const notices = moving && rate > 0;
    const hit = notices && Math.random() < 1 - Math.exp(-rate * dt);
    return Object.freeze({
      name: r.name,
      remaining_s: notices ? timeoutS : Math.max(0, r.remaining_s - dt),
      lastHit: hit ? clock : r.lastHit,
    });
  }));
}

export function rivalsOut(rivals, clock) {
  return rivals.map((r) => ({ name: r.name, on: r.remaining_s > 0, hit: clock - r.lastHit < HIT_WINDOW_S }));
}

export function stepEnv(env, roomOn, dt) {
  const target = roomOn ? LIGHT_ON : LIGHT_OFF;
  return Object.freeze({ light: env.light + (target - env.light) * clamp(LIGHT_RATE * dt, 0, 1) });
}

export function envOut(env, clock) {
  return {
    temp_c: Math.round((TEMP_C + TEMP_SWING * Math.sin(clock / TEMP_PERIOD_S)) * 10) / 10,
    humidity: Math.round(HUMIDITY + HUMIDITY_SWING * Math.sin(clock / HUMIDITY_PERIOD_S) + noise(0.2)),
    light: Math.round(env.light + noise(8)),
  };
}
