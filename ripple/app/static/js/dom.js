// DOM helpers. All text goes through textContent; nothing builds HTML from strings.
import { clamp } from './format.js';

export const byId = (id) => document.getElementById(id);

export function setText(node, text) {
  if (!node) return;
  const next = String(text);
  if (node.textContent !== next) node.textContent = next;
}

export function setData(node, key, value) {
  if (!node) return;
  const next = String(value);
  if (node.dataset[key] !== next) node.dataset[key] = next;
}

export function setAttr(node, name, value) {
  if (!node) return;
  const next = String(value);
  if (node.getAttribute(name) !== next) node.setAttribute(name, next);
}

export function setHidden(node, hidden) {
  if (node && node.hidden !== hidden) node.hidden = hidden;
}

export function setScaleX(node, fraction) {
  if (!node) return;
  const next = `scaleX(${clamp(fraction, 0, 1).toFixed(3)})`;
  if (node.style.transform !== next) node.style.transform = next;
}

export function makeEl(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = String(text);
  return node;
}

export function cssVar(name, fallback) {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

export function prefersReducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}
