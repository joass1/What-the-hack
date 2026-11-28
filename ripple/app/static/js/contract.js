// Validates one WebSocket message against the data contract.
// Missing or malformed fields become null (or []) so the UI can show "—".
import { isNum } from './format.js';

const STATES = Object.freeze(['empty', 'still', 'moving', 'unknown']);
const SOURCES = Object.freeze(['serial', 'replay', 'sim']);
const CALIB_STATES = Object.freeze(['needed', 'running', 'done']);
const DECIDERS = Object.freeze(['chip', 'laptop']);
const RIVAL_NAMES = Object.freeze(['sound', 'shake', 'near']);
const LABELS = Object.freeze(['empty', 'still', 'moving']);
const DEVICE_KINDS = Object.freeze(['wiz', 'yeelight', 'daikin']);
const DEVICE_CATEGORIES = Object.freeze(['light', 'aircon']);
const FOLLOWERS = Object.freeze(['ripple', 'motion']);
const MAX_DEVICES = 32;
const MAX_WAVE = 300;
const MAX_SUBCARRIERS = 128;
const MAX_LINKS = 8;
const MAX_MSG_CHARS = 240;

const obj = (v) => (v && typeof v === 'object' && !Array.isArray(v) ? v : null);
const num = (v) => (isNum(v) ? v : null);
const bool = (v) => (typeof v === 'boolean' ? v : null);
const str = (v, max) => (typeof v === 'string' ? v.slice(0, max) : null);
const pick = (v, allowed) => (allowed.includes(v) ? v : null);

function numbers(v, max) {
  if (!Array.isArray(v)) return Object.freeze([]);
  const tail = v.length > max ? v.slice(v.length - max) : v;
  return Object.freeze(tail.map((x) => (isNum(x) ? x : 0)));
}

function normBoard(raw) {
  const b = obj(raw);
  if (!b) return null;
  return Object.freeze({
    connected: bool(b.connected),
    port: str(b.port, 32),
    fw: str(b.fw, 32),
    source: pick(b.source, SOURCES),
    decides: pick(b.decides, DECIDERS),
  });
}

function normLinks(raw) {
  if (!Array.isArray(raw)) return Object.freeze([]);
  return Object.freeze(raw.slice(0, MAX_LINKS).map(obj).filter(Boolean).map((l) => Object.freeze({
    id: str(l.id, 16) ?? '?',
    hz: num(l.hz),
    rssi: num(l.rssi),
    quality: num(l.quality),
  })));
}

function normBreath(raw) {
  const b = obj(raw);
  if (!b) return null;
  return Object.freeze({ bpm: num(b.bpm), quality: num(b.quality), wave: numbers(b.wave, MAX_WAVE) });
}

function normPir(raw) {
  const p = obj(raw);
  if (!p) return null;
  return Object.freeze({
    on: bool(p.on),
    timeout_s: num(p.timeout_s),
    remaining_s: num(p.remaining_s),
    wrong: p.wrong === true,
  });
}

function normRoom(raw) {
  const r = obj(raw);
  if (!r) return null;
  return Object.freeze({ lights: bool(r.lights), aircon: bool(r.aircon), follows: pick(r.follows, FOLLOWERS) });
}

// last = { action: "on"|"off", ok: true|false|null (pending), reason: "test"|"auto", at: unix s }
function normLastAction(raw) {
  const l = obj(raw);
  if (!l) return null;
  return Object.freeze({
    action: pick(l.action, ['on', 'off']), ok: bool(l.ok), reason: str(l.reason, 24), at: num(l.at),
  });
}

function normDevices(raw) {
  if (!Array.isArray(raw)) return Object.freeze([]);
  return Object.freeze(raw.slice(0, MAX_DEVICES).map(obj).filter((d) => d && typeof d.id === 'string')
    .map((d) => Object.freeze({
      id: d.id.slice(0, 40),
      kind: pick(d.kind, DEVICE_KINDS),
      category: pick(d.category, DEVICE_CATEGORIES) ?? 'light',
      name: str(d.name, 60),
      host: str(d.host, 64),
      model: str(d.model, 40),
      is_on: bool(d.is_on),
      enrolled: d.enrolled === true,
      online: d.online === true,
      last: normLastAction(d.last),
    })));
}

function normLedger(raw) {
  const l = obj(raw);
  if (!l) return null;
  const keys = ['session_s', 'empty_s', 'occupied_s', 'saved_wh', 'pir_wasted_wh', 'false_offs', 'assumed_load_w'];
  return Object.freeze(Object.fromEntries(keys.map((k) => [k, num(l[k])])));
}

// Kit sensors on the model room. Unknown names are dropped; duplicates keep the first.
function normRivals(raw) {
  if (!Array.isArray(raw)) return Object.freeze([]);
  const valid = raw.map(obj).filter((r) => r && RIVAL_NAMES.includes(r.name));
  const unique = valid.filter((r, i) => valid.findIndex((o) => o.name === r.name) === i);
  return Object.freeze(unique.map((r) => Object.freeze({ name: r.name, on: r.on === true, hit: r.hit === true })));
}

function normEnv(raw) {
  const e = obj(raw);
  if (!e) return null;
  const env = { temp_c: num(e.temp_c), humidity: num(e.humidity), light: num(e.light) };
  const any = Object.values(env).some((v) => v !== null);
  return any ? Object.freeze(env) : null;
}

function normCalib(raw) {
  const c = obj(raw);
  if (!c) return null;
  return Object.freeze({ state: pick(c.state, CALIB_STATES), progress: num(c.progress), age_s: num(c.age_s) });
}

export function normalizeMessage(raw) {
  const m = obj(raw);
  if (!m) return null;
  return Object.freeze({
    t: num(m.t),
    board: normBoard(m.board),
    links: normLinks(m.links),
    state: pick(m.state, STATES) ?? 'unknown',
    since_s: num(m.since_s),
    confidence: num(m.confidence),
    motion: num(m.motion),
    presence: num(m.presence),
    breath: normBreath(m.breath),
    spectrum: numbers(m.spectrum, MAX_SUBCARRIERS),
    delta: numbers(m.delta, MAX_SUBCARRIERS),
    pir: normPir(m.pir),
    room: normRoom(m.room),
    ledger: normLedger(m.ledger),
    calib: normCalib(m.calib),
    rivals: normRivals(m.rivals),
    devices: normDevices(m.devices),
    devices_enabled: bool(m.devices_enabled),
    env: normEnv(m.env),
    // undefined = the server did not say; null = no label
    label: 'label' in m ? (pick(m.label, LABELS)) : undefined,
    recording: bool(m.recording),
    msg: str(m.msg, MAX_MSG_CHARS),
  });
}
