import { qs, prefersReducedMotion } from "./utils.js";

export function initPageTransitions() {
  const overlay = qs("#page-transition");
  if (!overlay) return;
  const logo = qs(".transition-logo", overlay);

  document.addEventListener("click", (e) => {
    const link = e.target.closest("a");
    if (!link) return;
    if (link.target === "_blank" || link.hasAttribute("download")) return;
    if (link.dataset.noTransition !== undefined) return;
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;

    const href = link.getAttribute("href");
    if (!href || href.startsWith("#") || href.startsWith("mailto:") || href.startsWith("tel:")) return;

    let url;
    try {
      url = new URL(href, window.location.href);
    } catch (err) {
      return;
    }
    if (url.origin !== window.location.origin) return;
    if (url.pathname === window.location.pathname && url.search === window.location.search) return;

    e.preventDefault();

    if (prefersReducedMotion()) {
      window.location.href = href;
      return;
    }

    gsap.timeline({
      onComplete: () => {
        window.location.href = href;
      },
    })
      .set(overlay, { pointerEvents: "auto" })
      .to(overlay, { yPercent: 0, duration: 0.55, ease: "power4.inOut" })
      .to(logo, { opacity: 1, duration: 0.3 }, "-=0.15");
  });
}
