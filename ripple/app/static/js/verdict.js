// The verdict (huge state word, time in state, message) and the two level gauges.
import { byId, setData, setScaleX, setText } from './dom.js';
import { formatDuration, formatFixed, formatPercent, isNum } from './format.js';

const WORDS = Object.freeze({
  empty: 'Empty',
  still: 'Still here',
  moving: 'Moving',
  unknown: '—',
});
const GAUGE_FULL_SCALE = 2;   // threshold 1.0 sits at the middle of the track
const THRESHOLD = 1;

export function createVerdict() {
  const els = Object.freeze({
    word: byId('verdict-word'),
    since: byId('verdict-since'),
    conf: byId('verdict-conf'),
    msg: byId('verdict-msg'),
  });

  const render = (m) => {
    const state = m ? m.state : 'unknown';
    setData(document.body, 'state', state);
    setText(els.word, WORDS[state] ?? WORDS.unknown);
    setText(els.since, m ? formatDuration(m.since_s) : '—');
    setText(els.conf, m ? formatPercent(m.confidence) : '—');
    setText(els.msg, m && m.msg ? m.msg : (m ? ' ' : 'Waiting for the first reading.'));
  };

  return Object.freeze({ render });
}

function createGauge(id) {
  const root = byId(id);
  const value = root.querySelector('[data-role="value"]');
  const fill = root.querySelector('[data-role="fill"]');
  return (v) => {
    setText(value, formatFixed(v, 2));
    setScaleX(fill, isNum(v) ? v / GAUGE_FULL_SCALE : 0);
    setData(root, 'over', isNum(v) && v >= THRESHOLD);
  };
}

export function createGauges() {
  const motion = createGauge('gauge-motion');
  const presence = createGauge('gauge-presence');
  const render = (m) => {
    motion(m ? m.motion : null);
    presence(m ? m.presence : null);
  };
  return Object.freeze({ render });
}
