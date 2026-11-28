// REST calls to the Python server. Always resolves to { success, error }.

const REQUEST_TIMEOUT_MS = 15000;   // a device scan or test can take several seconds

function readResult(data, status) {
  if (!data || typeof data.success !== 'boolean') {
    return Object.freeze({ success: false, data: null, error: `Server answered ${status} without a result` });
  }
  const error = data.success ? null : String(data.error ?? 'unknown error').slice(0, 200);
  return Object.freeze({ success: data.success, data: data.data ?? null, error });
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
    return Object.freeze({ success: false, data: null, error });
  } finally {
    clearTimeout(timer);
  }
}
