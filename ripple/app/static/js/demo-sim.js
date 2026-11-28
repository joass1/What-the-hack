// Pure simulation step for demo mode. stepSim(sim, dt) returns a new sim object.
import { clamp } from './format.js';
import { phaseAt, lineFor, SETTLE_FOR_BREATH_S } from './demo-story.js';
import {
  BREATH_BPM, makeFrame, breathSample, motionValue, presenceValue, noise,
} from './demo-signal.js';
import { initialRivals, initialEnv, stepRivals, rivalsOut, stepEnv, envOut } from './demo-room.js';

export const DEMO_PIR_TIMEOUT_S = 20;
const RELEASE_S = 3;
const LOAD_W = 1500;
const SECONDS_PER_HOUR = 3600;
const CALIB_S = 10;
const WAVE_LEN = 300;
const BODY_RATE = 2.2;          // how fast motion/presence settle, per second
const QUALITY_RATE = 0.35;
const QUALITY_HIGH = 0.82;
const QUALITY_LOW = 0.05;
const MOTION_SEEN = 0.5;        // the simulated PIR "sees" motion above this
const CONF_RAMP_S = 2;

const ZERO_LEDGER = Object.freeze({
  session_s: 0, empty_s: 0, occupied_s: 0, saved_wh: 0, pir_wasted_wh: 0, false_offs: 0,
});

export function initialSim() {
  return Object.freeze({
    clock: 0,
    state: 'empty',
    stateSince: -RELEASE_S * 10,
    body: Object.freeze({ m: 0, p: 0, phase: 0 }),
    quality: QUALITY_LOW,
    wave: Object.freeze([]),
    frame: makeFrame({ m: 0, p: 0, phase: 0 }, 0),
    pir: Object.freeze({ timeout_s: DEMO_PIR_TIMEOUT_S, remaining_s: 0, wrong: false }),
    ledger: ZERO_LEDGER,
    calib: Object.freeze({ state: 'done', startedAt: null, doneAt: 0 }),
    rivals: initialRivals(),
    env: initialEnv(),
    recording: false,
    label: null,
  });
}

const approach = (v, target, rate, dt) => v + (target - v) * clamp(rate * dt, 0, 1);

function stepBody(body, truth, dt) {
  const targetM = truth === 'moving' ? 1 : 0;
  const targetP = truth === 'empty' ? 0 : 1;
  const phase = (body.phase + 2 * Math.PI * (BREATH_BPM / 60) * dt) % (2 * Math.PI);
  return Object.freeze({
    m: approach(body.m, targetM, BODY_RATE, dt),
    p: approach(body.p, targetP, BODY_RATE, dt),
    phase,
  });
}

function stepPir(pir, motion, occupied, dt) {
  const remaining = motion > MOTION_SEEN ? pir.timeout_s : Math.max(0, pir.remaining_s - dt);
  // Wrong = it was holding the room and timed out while someone is still inside.
  const timedOutOnPerson = pir.remaining_s > 0 || pir.wrong;
  return Object.freeze({ ...pir, remaining_s: remaining, wrong: remaining <= 0 && occupied && timedOutOnPerson });
}

function stepLedger(ledger, { truthEmpty, roomOn, pirOn, newFalseOff }, dt) {
  const wh = (LOAD_W * dt) / SECONDS_PER_HOUR;
  return Object.freeze({
    session_s: ledger.session_s + dt,
    empty_s: ledger.empty_s + (truthEmpty ? dt : 0),
    occupied_s: ledger.occupied_s + (truthEmpty ? 0 : dt),
    saved_wh: ledger.saved_wh + (truthEmpty && !roomOn ? wh : 0),
    pir_wasted_wh: ledger.pir_wasted_wh + (truthEmpty && pirOn ? wh : 0),
    false_offs: ledger.false_offs + (newFalseOff ? 1 : 0),
  });
}

function stepCalib(calib, clock) {
  if (calib.state !== 'running') return calib;
  if (clock - calib.startedAt < CALIB_S) return calib;
  return Object.freeze({ state: 'done', startedAt: null, doneAt: clock });
}

function stepQuality(quality, state, stillFor, dt) {
  const settled = state === 'still' && stillFor > SETTLE_FOR_BREATH_S;
  return approach(quality, settled ? QUALITY_HIGH : QUALITY_LOW, QUALITY_RATE * 3, dt);
}

export function stepSim(sim, dt) {
  const clock = sim.clock + dt;
  const phase = phaseAt(clock);
  const state = phase.truth;
  const stateSince = state === sim.state ? sim.stateSince : clock;
  const body = stepBody(sim.body, state, dt);
  const motion = motionValue(body);
  const pir = stepPir(sim.pir, motion, state !== 'empty', dt);
  const roomOn = state !== 'empty' || clock - stateSince < RELEASE_S;
  const ledger = stepLedger(sim.ledger, {
    truthEmpty: state === 'empty',
    roomOn,
    pirOn: pir.remaining_s > 0,
    newFalseOff: pir.wrong && !sim.pir.wrong,
  }, dt);
  return Object.freeze({
    ...sim,
    clock,
    state,
    stateSince,
    body,
    motion,
    presence: presenceValue(body),
    quality: stepQuality(sim.quality, state, clock - stateSince, dt),
    wave: Object.freeze([...sim.wave.slice(-(WAVE_LEN - 1)), breathSample(body)]),
    frame: makeFrame(body, clock),
    pir,
    roomOn,
    ledger,
    calib: stepCalib(sim.calib, clock),
    rivals: stepRivals(sim.rivals, { moving: motion > MOTION_SEEN, timeoutS: sim.pir.timeout_s, clock, dt }),
    env: stepEnv(sim.env, roomOn, dt),
    phase,
  });
}

export function startCalibration(sim) {
  return Object.freeze({ ...sim, calib: Object.freeze({ state: 'running', startedAt: sim.clock, doneAt: null }) });
}

export function setRecording(sim, on) {
  return Object.freeze({ ...sim, recording: on });
}

export function setLabel(sim, label) {
  return Object.freeze({ ...sim, label });
}

export function resetLedger(sim) {
  return Object.freeze({ ...sim, ledger: ZERO_LEDGER });
}

export function setPirTimeout(sim, timeoutS) {
  const remaining = Math.min(sim.pir.remaining_s, timeoutS);
  return Object.freeze({ ...sim, pir: Object.freeze({ ...sim.pir, timeout_s: timeoutS, remaining_s: remaining }) });
}

function calibOut(calib, clock) {
  if (calib.state === 'running') {
    return { state: 'running', progress: clamp((clock - calib.startedAt) / CALIB_S, 0, 1), age_s: null };
  }
  return { state: 'done', progress: 1, age_s: clock - calib.doneAt };
}

function confidenceOut(sim) {
  const ramp = clamp((sim.clock - sim.stateSince) / CONF_RAMP_S, 0, 1);
  return clamp(0.62 + 0.33 * ramp + noise(0.01), 0, 1);
}

export function toMessage(sim) {
  const breathClear = sim.quality >= 0.4;
  const calib = calibOut(sim.calib, sim.clock);
  return {
    t: Date.now() / 1000,
    board: { connected: true, port: 'none', fw: 'ripple-0.2', source: 'sim', decides: 'chip' },
    links: [{ id: 'sim1', hz: 98 + noise(1.2), rssi: Math.round(-41 + noise(1.5)), quality: 0.97 }],
    state: sim.state,
    since_s: sim.clock - Math.max(0, sim.stateSince),
    confidence: confidenceOut(sim),
    motion: sim.motion,
    presence: sim.presence,
    breath: { bpm: breathClear ? BREATH_BPM + noise(0.15) : null, quality: sim.quality, wave: sim.wave },
    spectrum: sim.frame.spectrum,
    delta: sim.frame.delta,
    pir: { on: sim.pir.remaining_s > 0, timeout_s: sim.pir.timeout_s, remaining_s: sim.pir.remaining_s, wrong: sim.pir.wrong },
    room: { lights: sim.roomOn, aircon: sim.roomOn },
    ledger: { ...sim.ledger, assumed_load_w: LOAD_W },
    calib,
    rivals: rivalsOut(sim.rivals, sim.clock),
    env: envOut(sim.env, sim.clock),
    recording: sim.recording,
    label: sim.label,
    msg: lineFor({
      phase: sim.phase, roomOn: sim.roomOn, breathClear, pirWrong: sim.pir.wrong, calibrating: calib.state === 'running',
    }),
  };
}
