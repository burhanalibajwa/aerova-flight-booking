export const qs = (sel, ctx = document) => ctx.querySelector(sel);
export const qsa = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

export const prefersReducedMotion = () =>
  window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export const isTouchDevice = () =>
  window.matchMedia("(hover: none), (pointer: coarse)").matches;

export function debounce(fn, wait = 200) {
  let t;
  return (...args) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...args), wait);
  };
}

export function formatCurrency(amount, currency = "PKR") {
  const n = Number(amount);
  if (Number.isNaN(n)) return `${currency} 0`;
  return `${currency} ${n.toLocaleString("en-US", { maximumFractionDigits: 0 })}`;
}

export function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return null;
}

export async function postJSON(url, data) {
  const body = new URLSearchParams();
  Object.entries(data).forEach(([k, v]) => body.append(k, v));
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "X-CSRFToken": getCookie("csrftoken"),
      "Content-Type": "application/x-www-form-urlencoded",
      "X-Requested-With": "XMLHttpRequest",
    },
    body,
  });
  let payload = null;
  try {
    payload = await response.json();
  } catch (e) {
    payload = null;
  }
  return { ok: response.ok, status: response.status, data: payload };
}

export async function getJSON(url) {
  const response = await fetch(url, { headers: { "X-Requested-With": "XMLHttpRequest" } });
  const data = await response.json();
  return { ok: response.ok, status: response.status, data };
}

/** Splits an element's text into one <span> per character, wrapped for line-mask reveals. */
export function splitChars(el) {
  const text = el.textContent;
  el.textContent = "";
  const frag = document.createDocumentFragment();
  [...text].forEach((ch) => {
    const span = document.createElement("span");
    span.className = "js-char";
    span.textContent = ch === " " ? "\u00A0" : ch;
    frag.appendChild(span);
  });
  el.appendChild(frag);
  return qsa(".js-char", el);
}

/** Wraps each line of an element in a reveal-line mask for translateY reveals. Use on short headings. */
export function wrapLine(el) {
  const inner = document.createElement("span");
  inner.innerHTML = el.innerHTML;
  el.textContent = "";
  el.classList.add("reveal-line");
  el.appendChild(inner);
  return inner;
}
