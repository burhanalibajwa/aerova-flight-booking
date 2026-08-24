import { initLoader } from "./loader.js";
import { initCursor } from "./cursor.js";
import { initPageTransitions } from "./page-transitions.js";
import { initNavigation } from "./navigation.js";
import { initScrollAnimations } from "./animations.js";
import { initChapterNav } from "./chapters.js";
import { initHero } from "./hero.js";
import { initDestinationsGallery } from "./destinations.js";
import { initFleetScroller } from "./fleet.js";
import { initFlightSearch } from "./flight-search.js";
import { initSeatSelection } from "./seat-selection.js";
import { initBookingWizard } from "./booking.js";
import { initCheckout } from "./checkout.js";
import { initDashboard } from "./dashboard.js";
import { initTicket } from "./ticket.js";
import { initToasts } from "./toasts.js";
import { prefersReducedMotion } from "./utils.js";

function initLenis() {
  if (prefersReducedMotion() || typeof Lenis === "undefined") return null;
  const lenis = new Lenis({
    duration: 1.05,
    easing: (t) => 1 - Math.pow(1 - t, 3),
    smoothWheel: true,
  });
  function raf(time) {
    lenis.raf(time);
    requestAnimationFrame(raf);
  }
  requestAnimationFrame(raf);

  if (window.ScrollTrigger) {
    lenis.on("scroll", ScrollTrigger.update);
    gsap.ticker.add((time) => lenis.raf(time * 1000));
    gsap.ticker.lagSmoothing(0);
  }
  return lenis;
}

document.addEventListener("DOMContentLoaded", () => {
  if (window.gsap && window.ScrollTrigger) {
    gsap.registerPlugin(ScrollTrigger);
  }

  initLoader();
  initCursor();
  initPageTransitions();
  initNavigation();
  initToasts();
  initLenis();

  // Content modules — every init() checks for its own DOM before doing anything,
  // so it is always safe to call all of them on every page.
  initScrollAnimations();
  initChapterNav();
  initHero();
  initDestinationsGallery();
  initFleetScroller();
  initFlightSearch();
  initSeatSelection();
  initBookingWizard();
  initCheckout();
  initDashboard();
  initTicket();

  // Re-measure pinned/scrubbed animations once web fonts + images settle.
  window.addEventListener("load", () => {
    if (window.ScrollTrigger) ScrollTrigger.refresh();
  });
});
