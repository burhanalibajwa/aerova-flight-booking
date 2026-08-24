import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initFleetScroller() {
  const section = qs("#fleet");
  if (!section) return;

  const track = qs(".fleet-track", section);
  const cards = qsa(".fleet-card", track);
  const dots = qsa(".fleet-dot", section);
  if (!track || !cards.length) return;

  const reduced = prefersReducedMotion();

  const scrollToIndex = (i) => {
    const card = cards[i];
    if (!card) return;
    track.scrollTo({ left: card.offsetLeft - track.offsetLeft, behavior: reduced ? "auto" : "smooth" });
  };

  dots.forEach((dot, i) => dot.addEventListener("click", () => scrollToIndex(i)));

  const updateActiveDot = () => {
    let closestIndex = 0;
    let closestDist = Infinity;
    cards.forEach((card, i) => {
      const dist = Math.abs(card.offsetLeft - track.offsetLeft - track.scrollLeft);
      if (dist < closestDist) {
        closestDist = dist;
        closestIndex = i;
      }
    });
    dots.forEach((dot, i) => dot.classList.toggle("is-active", i === closestIndex));
  };

  track.addEventListener("scroll", () => {
    window.requestAnimationFrame(updateActiveDot);
  });
  updateActiveDot();

  const prevBtn = qs(".fleet-nav--prev", section);
  const nextBtn = qs(".fleet-nav--next", section);
  const cardWidth = () => cards[0].getBoundingClientRect().width + 24;
  prevBtn?.addEventListener("click", () => track.scrollBy({ left: -cardWidth(), behavior: "smooth" }));
  nextBtn?.addEventListener("click", () => track.scrollBy({ left: cardWidth(), behavior: "smooth" }));
}
