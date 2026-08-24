import { qs, qsa, isTouchDevice, prefersReducedMotion } from "./utils.js";

export function initCursor() {
  if (isTouchDevice()) return;

  const dot = qs("#custom-cursor");
  const ring = qs("#custom-cursor-ring");
  if (!dot || !ring) return;

  document.documentElement.classList.add("has-custom-cursor");

  let mouseX = window.innerWidth / 2;
  let mouseY = window.innerHeight / 2;
  let ringX = mouseX;
  let ringY = mouseY;

  window.addEventListener("mousemove", (e) => {
    mouseX = e.clientX;
    mouseY = e.clientY;
    dot.style.transform = `translate(${mouseX}px, ${mouseY}px) translate(-50%, -50%)`;
  });

  const tick = () => {
    ringX += (mouseX - ringX) * 0.18;
    ringY += (mouseY - ringY) * 0.18;
    ring.style.transform = `translate(${ringX}px, ${ringY}px) translate(-50%, -50%)`;
    requestAnimationFrame(tick);
  };
  if (!prefersReducedMotion()) requestAnimationFrame(tick);

  const setLabel = (text) => {
    const span = qs("span", ring);
    if (span) span.textContent = text || "";
  };

  const applyState = (el) => {
    const cursorType = el?.dataset?.cursor;
    ring.classList.remove("is-view", "is-explore", "is-button");
    if (cursorType === "view") {
      ring.classList.add("is-view");
      setLabel("View");
    } else if (cursorType === "explore") {
      ring.classList.add("is-explore");
      setLabel("Explore");
    } else if (cursorType === "button" || el?.closest("button, a, .btn")) {
      ring.classList.add("is-button");
      setLabel("");
    } else {
      setLabel("");
    }
  };

  document.addEventListener("mouseover", (e) => applyState(e.target.closest("[data-cursor], button, a, .btn")));
  document.addEventListener("mouseout", (e) => {
    if (!e.relatedTarget || !e.relatedTarget.closest?.("[data-cursor], button, a, .btn")) {
      ring.classList.remove("is-view", "is-explore", "is-button");
      setLabel("");
    }
  });

  document.addEventListener("mouseleave", () => {
    dot.style.opacity = "0";
    ring.style.opacity = "0";
  });
  document.addEventListener("mouseenter", () => {
    dot.style.opacity = "1";
    ring.style.opacity = "1";
  });
}
