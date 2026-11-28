// Infrared remote rows: Learn / Send now / Forget for the OFF and ON buttons.
// Server errors are shown verbatim (for example when no infrared node is attached).
import { setData, setText } from './dom.js';

const LEARN_WINDOW_S = 10;
const TICK_MS = 1000;
const DONE_TEXT = Object.freeze({
  send: (b) => `Sent the ${b.toUpperCase()} button.`,
  clear: (b) => `Forgot the ${b.toUpperCase()} button.`,
});

function createIrRow(row, send) {
  const button = row.dataset.button;
  const status = row.querySelector('[data-role="status"]');
  const actions = Array.from(row.querySelectorAll('[data-ir]'));
  let countdown = null;

  const show = (text, kind) => {
    setText(status, text);
    setData(status, 'kind', kind);
  };

  const stopCountdown = () => {
    if (countdown) clearInterval(countdown);
    countdown = null;
  };

  const startCountdown = () => {
    const endsAt = Date.now() + LEARN_WINDOW_S * TICK_MS;
    const update = () => {
      const left = Math.ceil((endsAt - Date.now()) / TICK_MS);
      if (left <= 0) { stopCountdown(); show('Learning window closed. Try "Send now" to check it.', 'info'); return; }
      show(`Point the remote at the board and press the button (${left} s)`, 'wait');
    };
    stopCountdown();
    update();
    countdown = setInterval(update, TICK_MS);
  };

  const run = async (verb) => {
    actions.forEach((b) => { b.disabled = true; });
    const result = await send('/api/ir', { action: `${verb}_${button}` });
    actions.forEach((b) => { b.disabled = false; });
    if (!result.success) { stopCountdown(); show(result.error ?? 'failed', 'error'); return; }
    if (verb === 'learn') { startCountdown(); return; }
    stopCountdown();
    show(DONE_TEXT[verb](button), 'info');
  };

  actions.forEach((b) => b.addEventListener('click', () => run(b.dataset.ir)));
}

export function createInfrared(root, send) {
  root.querySelectorAll('.ir-row').forEach((row) => createIrRow(row, send));
}
