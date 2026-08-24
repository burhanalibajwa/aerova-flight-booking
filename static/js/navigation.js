import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initNavigation() {
  const navbar = qs("#navbar");
  if (!navbar) return;

  const onScroll = () => {
    navbar.classList.toggle("is-scrolled", window.scrollY > 40);
  };
  onScroll();
  window.addEventListener("scroll", onScroll, { passive: true });

  // Highlight the nav link matching the current path.
  const path = window.location.pathname;
  qsa(".navbar-links a, .mobile-links a").forEach((a) => {
    try {
      const linkPath = new URL(a.href).pathname;
      if (linkPath === path) a.classList.add("is-active");
    } catch (e) {
      /* ignore */
    }
  });

  initMobileMenu();
  initSearchTrigger();
}

function initMobileMenu() {
  const trigger = qs("#mobile-menu-trigger");
  const menu = qs("#mobile-menu");
  if (!trigger || !menu) return;

  const links = qsa(".mobile-links a span", menu);
  let isOpen = false;

  const open = () => {
    isOpen = true;
    menu.classList.add("is-open");
    menu.setAttribute("aria-hidden", "false");
    trigger.setAttribute("aria-expanded", "true");
    trigger.classList.add("is-open");
    document.body.classList.add("no-scroll");

    if (prefersReducedMotion()) return;
    gsap.fromTo(
      links,
      { yPercent: 110 },
      { yPercent: 0, duration: 0.7, ease: "power4.out", stagger: 0.06 }
    );
    gsap.fromTo(
      ".mobile-auth .btn",
      { opacity: 0, y: 16 },
      { opacity: 1, y: 0, duration: 0.5, delay: 0.3, stagger: 0.08 }
    );
  };

  const close = () => {
    isOpen = false;
    menu.classList.remove("is-open");
    menu.setAttribute("aria-hidden", "true");
    trigger.setAttribute("aria-expanded", "false");
    trigger.classList.remove("is-open");
    document.body.classList.remove("no-scroll");
  };

  trigger.addEventListener("click", () => (isOpen ? close() : open()));
  qsa("a", menu).forEach((a) => a.addEventListener("click", close));
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && isOpen) close();
  });
}

function initSearchTrigger() {
  const trigger = qs("#nav-search-trigger");
  if (!trigger) return;
  trigger.addEventListener("click", () => {
    const target = qs("#booking");
    if (target) {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
      window.location.href = trigger.dataset.fallbackUrl || "/#booking";
    }
  });
}
