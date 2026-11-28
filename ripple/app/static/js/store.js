// Tiny immutable store: every update produces a new frozen state object.

export function createStore(initial) {
  let state = Object.freeze({ ...initial });
  const listeners = new Set();

  const update = (patchFn) => {
    const patch = patchFn(state);
    if (!patch) return;
    state = Object.freeze({ ...state, ...patch });
    listeners.forEach((fn) => fn(state));
  };

  const subscribe = (fn) => {
    listeners.add(fn);
    return () => listeners.delete(fn);
  };

  return Object.freeze({ get: () => state, update, subscribe });
}
