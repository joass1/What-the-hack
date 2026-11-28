// Status strip (source, links, calibration, record, label) and the masthead badges.
import { byId, setAttr, setData, setHidden, setScaleX, setText } from './dom.js';
import { formatDuration, isNum } from './format.js';

const SOURCE_NAMES = Object.freeze({ serial: 'serial', replay: 'replay', sim: 'sim' });

function linksText(links) {
  if (!links || links.length === 0) return 'none';
  return links.map((l) => {
    const hz = isNum(l.hz) ? `${Math.round(l.hz)} pkt/s` : '? pkt/s';
    const rssi = isNum(l.rssi) ? `${Math.round(l.rssi)} dBm` : '? dBm';
    return `${l.id} ${hz} ${rssi}`;
  }).join('  ·  ');
}

function calibText(calib) {
  if (!calib || !calib.state) return '—';
  if (calib.state === 'needed') return 'not learned yet';
  if (calib.state === 'running') {
    const pct = isNum(calib.progress) ? Math.round(calib.progress * 100) : 0;
    return `learning the empty room… ${pct}%`;
  }
  return isNum(calib.age_s) ? `learned ${formatDuration(calib.age_s)} ago` : 'learned';
}

export function createStatus() {
  const els = Object.freeze({
    source: byId('status-source'),
    fw: byId('status-fw'),
    decides: byId('badge-decides'),
    links: byId('status-links'),
    calib: byId('calib'),
    calibText: byId('calib-text'),
    calibFill: byId('calib-fill'),
    calibBtn: byId('btn-calibrate'),
    record: byId('btn-record'),
    labelText: byId('label-text'),
    chips: Array.from(document.querySelectorAll('.chip[data-label]')),
    sim: byId('badge-sim'),
    board: byId('badge-board'),
    link: byId('badge-link'),
    connecting: byId('badge-connecting'),
  });

  const renderStrip = (m) => {
    const source = m && m.board ? m.board.source : null;
    setText(els.source, source ? SOURCE_NAMES[source] : '—');
    const board = m ? m.board : null;
    const fw = board && board.fw ? board.fw : '';
    setHidden(els.fw, fw === '');
    setText(els.fw, fw);
    setHidden(els.decides, !board);
    setText(els.decides, board && board.decides === 'chip' ? 'decided on the chip' : 'decided on the laptop');
    setText(els.links, linksText(m ? m.links : null));
    const calib = m ? m.calib : null;
    setData(els.calib, 'calib', calib && calib.state ? calib.state : 'needed');
    setText(els.calibText, calibText(calib));
    const progress = calib && calib.state === 'running' && isNum(calib.progress) ? calib.progress : (calib && calib.state === 'done' ? 1 : 0);
    setScaleX(els.calibFill, progress);
    els.calibBtn.disabled = Boolean(calib && calib.state === 'running');
  };

  const renderControls = (ui) => {
    setAttr(els.record, 'aria-pressed', ui.recording);
    setText(els.record, ui.recording ? 'Recording' : 'Record');
    els.chips.forEach((chip) => setAttr(chip, 'aria-pressed', (chip.dataset.label || null) === ui.label));
    setText(els.labelText, ui.label ?? 'none');
  };

  const renderBadges = (ui, m) => {
    const demo = ui.mode === 'demo';
    setData(document.body, 'mode', ui.mode);
    setHidden(els.sim, !demo);
    setHidden(els.connecting, ui.mode !== 'connecting');
    setHidden(els.link, demo || ui.mode === 'connecting' || ui.socket === 'open');
    const boardDown = !demo && m && m.board && m.board.connected === false;
    setHidden(els.board, !boardDown);
    setData(document.body, 'stale', !demo && ui.stale);
  };

  const render = (ui, m) => {
    renderStrip(m);
    renderControls(ui);
    renderBadges(ui, m);
  };

  return Object.freeze({ render });
}
