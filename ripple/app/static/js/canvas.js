// High-DPI canvas surface: keeps the backing store at CSS size x devicePixelRatio.

export function createSurface(canvas, onResize) {
  const ctx = canvas.getContext('2d');
  let size = Object.freeze({ w: 0, h: 0, dpr: 1 });

  const fit = () => {
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const pw = Math.max(1, Math.round(rect.width * dpr));
    const ph = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== pw || canvas.height !== ph) {
      canvas.width = pw;
      canvas.height = ph;
    }
    size = Object.freeze({ w: rect.width, h: rect.height, dpr });
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (onResize) onResize(size);
  };

  const observer = new ResizeObserver(fit);
  observer.observe(canvas);
  window.addEventListener('resize', fit);
  fit();

  return Object.freeze({
    ctx,
    getSize: () => size,
    clear: () => ctx.clearRect(0, 0, size.w, size.h),
  });
}

export function hexToRgb(hex) {
  const clean = hex.replace('#', '').trim();
  const full = clean.length === 3 ? clean.split('').map((c) => c + c).join('') : clean;
  const n = parseInt(full, 16);
  if (Number.isNaN(n) || full.length !== 6) return [0, 0, 0];
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}
