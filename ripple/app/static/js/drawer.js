// Slide-over drawer on a native modal <dialog>: the rest of the page is inert while
// it is open, Escape closes it, and Tab / Shift+Tab wrap inside it.
import { setAttr } from './dom.js';

const FOCUSABLE = 'button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

function visibleFocusables(root) {
  return Array.from(root.querySelectorAll(FOCUSABLE)).filter((el) => el.offsetParent !== null);
}

function trapTab(dialog, ev) {
  if (ev.key !== 'Tab') return;
  const items = visibleFocusables(dialog);
  if (items.length === 0) return;
  const first = items[0];
  const last = items[items.length - 1];
  if (ev.shiftKey && document.activeElement === first) { ev.preventDefault(); last.focus(); }
  if (!ev.shiftKey && document.activeElement === last) { ev.preventDefault(); first.focus(); }
}

export function createDrawer({ dialog, opener, closer }) {
  const open = () => {
    if (dialog.open) return;
    dialog.showModal();
    setAttr(opener, 'aria-expanded', true);
    closer.focus();
  };

  const close = () => {
    if (dialog.open) dialog.close();
  };

  dialog.addEventListener('close', () => {
    setAttr(opener, 'aria-expanded', false);
    opener.focus();
  });
  dialog.addEventListener('keydown', (ev) => trapTab(dialog, ev));
  // A click on the backdrop (the dialog element itself, outside the inner panel) closes it.
  dialog.addEventListener('click', (ev) => { if (ev.target === dialog) close(); });
  opener.addEventListener('click', open);
  closer.addEventListener('click', close);

  return Object.freeze({
    open,
    close,
    toggle: () => (dialog.open ? close() : open()),
    isOpen: () => dialog.open,
  });
}
