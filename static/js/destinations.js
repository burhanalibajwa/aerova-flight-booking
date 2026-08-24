import { qs, qsa, prefersReducedMotion, isTouchDevice } from "./utils.js";

export function initDestinationsGallery() {
  const section = qs("#destinations-gallery");
  if (!section) return;

  const track = qs(".destinations-track", section);
  const cards = qsa(".destination-card", track);
  if (!track || !cards.length) return;

  gsap.registerPlugin(ScrollTrigger);
  const reduced = prefersReducedMotion();
  const touch = isTouchDevice();

  cards.forEach((card) => {
    const img = qs("img", card);
    if (!img) return;
    card.addEventListener("mouseenter", () => gsap.to(img, { scale: 1.08, duration: 0.9, ease: "power3.out" }));
    card.addEventListener("mouseleave", () => gsap.to(img, { scale: 1, duration: 0.9, ease: "power3.out" }));
  });

  if (reduced || touch) {
    track.style.overflowX = "auto";
    track.style.display = "flex";
    return;
  }

  const getScrollDistance = () => track.scrollWidth - section.clientWidth;

  const trigger = ScrollTrigger.create({
    trigger: section,
    start: "top top",
    end: () => `+=${getScrollDistance()}`,
    pin: true,
    scrub: 0.6,
    invalidateOnRefresh: true,
    onUpdate: (self) => {
      gsap.set(track, { x: -self.progress * getScrollDistance() });
    },
  });

  window.addEventListener("resize", () => trigger.refresh());
}
