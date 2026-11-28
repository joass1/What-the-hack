// REST calls to the Python server. Always resolves to { success, error }.

const REQUEST_TIMEOUT_MS = 4000;

function readResult(data, status) {
  if (!data || typeof data.success !== 'boolean') {
    return Object.freeze({ success: false, error: `Server answered ${status} without a result` });
  }
  const error = data.success ? null : String(data.error ?? 'unknown error').slice(0, 160);
  return Object.freeze({ success: data.success, error });
}

export async function postJson(path, body) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
  try {
    const res = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body ?? {}),
      signal: ctrl.signal,
    });
    const data = await res.json().catch(() => null);
    return readResult(data, res.status);
  } catch (err) {
    const error = err && err.name === 'AbortError' ? 'Server did not answer in time' : 'Server unreachable';
    return Object.freeze({ success: false, error });
  } finally {
    clearTimeout(timer);
  }
}
