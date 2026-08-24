import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initToasts() {
  const stack = qs("#toast-stack");
  if (!stack) return;
  const toasts = qsa(".toast", stack);
  const reduced = prefersReducedMotion();

  toasts.forEach((toast, i) => {
    if (reduced) {
      toast.style.opacity = "1";
      toast.style.transform = "none";
    } else {
      gsap.to(toast, { x: 0, opacity: 1, duration: 0.6, delay: 0.2 + i * 0.12, ease: "power3.out" });
    }

    const closeBtn = qs(".toast-close", toast);
    const dismiss = () => {
      if (reduced) {
        toast.remove();
        return;
      }
      gsap.to(toast, {
        x: 60,
        opacity: 0,
        duration: 0.4,
        ease: "power2.in",
        onComplete: () => toast.remove(),
      });
    };
    closeBtn?.addEventListener("click", dismiss);
    setTimeout(dismiss, 6000 + i * 300);
  });
}
