import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initTicket() {
  const ticket = qs(".ticket-card");
  if (ticket && !prefersReducedMotion()) {
    gsap.fromTo(
      ticket,
      { opacity: 0, y: 30, rotateX: 8 },
      { opacity: 1, y: 0, rotateX: 0, duration: 0.9, ease: "power4.out" }
    );
    const routeLine = qs(".ticket-route-line", ticket);
    if (routeLine) {
      gsap.fromTo(routeLine, { scaleX: 0 }, { scaleX: 1, duration: 1, ease: "power3.inOut", delay: 0.3, transformOrigin: "left" });
    }
  }

  qsa("[data-print]").forEach((btn) => {
    btn.addEventListener("click", () => window.print());
  });
}
