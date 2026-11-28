// Demo mode: a built-in simulator that emits contract-shaped messages at 10 Hz
// and answers the same REST calls as the real server.
import {
  initialSim, stepSim, toMessage, startCalibration, resetLedger, setPirTimeout, setRecording, setLabel,
} from './demo-sim.js';
import { isNum } from './format.js';

const TICK_MS = 100;
const MAX_STEP_S = 0.5;
const MIN_TIMEOUT_S = 1;
const MAX_TIMEOUT_S = 3600;
const LABELS = Object.freeze(['empty', 'still', 'moving', null]);

const ok = () => Object.freeze({ success: true, error: null });
const fail = (error) => Object.freeze({ success: false, error });

export function createDemo({ onMessage }) {
  let sim = initialSim();
  let timer = null;
  let last = 0;

  const tick = () => {
    const now = performance.now();
    const dt = Math.min(MAX_STEP_S, (now - last) / 1000);
    last = now;
    sim = stepSim(sim, dt);
    onMessage(toMessage(sim));
  };

  const start = () => {
    if (timer) return;
    last = performance.now();
    timer = setInterval(tick, TICK_MS);
  };

  const stop = () => {
    if (timer) clearInterval(timer);
    timer = null;
  };

  const handlers = {
    '/api/calibrate': () => { sim = startCalibration(sim); return ok(); },
    '/api/reset': () => { sim = resetLedger(sim); return ok(); },
    '/api/pir': (body) => {
      const t = body && body.timeout_s;
      if (!isNum(t) || t < MIN_TIMEOUT_S || t > MAX_TIMEOUT_S) return fail('timeout_s must be 1..3600');
      sim = setPirTimeout(sim, t);
      return ok();
    },
    '/api/record': (body) => {
      if (typeof (body && body.on) !== 'boolean') return fail('on must be true or false');
      sim = setRecording(sim, body.on);
      return ok();
    },
    '/api/label': (body) => {
      if (!body || !LABELS.includes(body.label)) return fail('unknown label');
      sim = setLabel(sim, body.label);
      return ok();
    },
  };

  const handle = (path, body) => {
    const fn = handlers[path];
    return Promise.resolve(fn ? fn(body) : fail(`unknown endpoint ${path}`));
  };

  return Object.freeze({ start, stop, handle, isRunning: () => timer !== null });
}
