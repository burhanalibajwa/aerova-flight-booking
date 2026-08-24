import { qs, qsa, prefersReducedMotion, splitChars } from "./utils.js";

export function initScrollAnimations() {
  gsap.registerPlugin(ScrollTrigger);
  const reduced = prefersReducedMotion();

  if (reduced) {
    qsa(".reveal-up, .reveal-fade, .reveal-line > span, .js-char").forEach((el) => {
      el.style.opacity = "1";
      el.style.transform = "none";
    });
  } else {
    // Batch simple reveal-up / reveal-fade elements for performance.
    ScrollTrigger.batch(".reveal-up", {
      start: "top 88%",
      onEnter: (batch) =>
        gsap.to(batch, { opacity: 1, y: 0, duration: 0.9, ease: "power3.out", stagger: 0.08 }),
      once: true,
    });

    ScrollTrigger.batch(".reveal-fade", {
      start: "top 90%",
      onEnter: (batch) => gsap.to(batch, { opacity: 1, duration: 1, ease: "power2.out", stagger: 0.1 }),
      once: true,
    });

    qsa(".reveal-line > span").forEach((line) => {
      gsap.to(line, {
        yPercent: 0,
        duration: 1,
        ease: "power4.out",
        scrollTrigger: { trigger: line, start: "top 90%", once: true },
      });
    });

    qsa("[data-split-chars]").forEach((el) => {
      const chars = splitChars(el);
      gsap.to(chars, {
        yPercent: 0,
        duration: 0.8,
        ease: "power4.out",
        stagger: 0.02,
        scrollTrigger: { trigger: el, start: "top 88%", once: true },
      });
    });

    // Animated counters, e.g. <span data-counter="150">0</span>
    qsa("[data-counter]").forEach((el) => {
      const target = parseFloat(el.dataset.counter);
      const counter = { value: 0 };
      ScrollTrigger.create({
        trigger: el,
        start: "top 92%",
        once: true,
        onEnter: () =>
          gsap.to(counter, {
            value: target,
            duration: 1.6,
            ease: "power2.out",
            onUpdate: () => {
              el.textContent = Math.round(counter.value).toLocaleString("en-US");
            },
          }),
      });
    });
  }

  initMagneticButtons(reduced);
  initTiltCards(reduced);
}

function initMagneticButtons(reduced) {
  if (reduced) return;
  qsa(".magnetic").forEach((el) => {
    const strength = parseFloat(el.dataset.magneticStrength || "0.35");
    el.addEventListener("mousemove", (e) => {
      const rect = el.getBoundingClientRect();
      const x = e.clientX - rect.left - rect.width / 2;
      const y = e.clientY - rect.top - rect.height / 2;
      gsap.to(el, { x: x * strength, y: y * strength, duration: 0.4, ease: "power2.out" });
    });
    el.addEventListener("mouseleave", () => {
      gsap.to(el, { x: 0, y: 0, duration: 0.6, ease: "elastic.out(1, 0.4)" });
    });
  });
}

function initTiltCards(reduced) {
  if (reduced) return;
  qsa(".tilt-card").forEach((card) => {
    const strength = parseFloat(card.dataset.tiltStrength || "8");
    card.addEventListener("mousemove", (e) => {
      const rect = card.getBoundingClientRect();
      const px = (e.clientX - rect.left) / rect.width - 0.5;
      const py = (e.clientY - rect.top) / rect.height - 0.5;
      gsap.to(card, {
        rotateX: -py * strength,
        rotateY: px * strength,
        transformPerspective: 800,
        duration: 0.5,
        ease: "power2.out",
      });
    });
    card.addEventListener("mouseleave", () => {
      gsap.to(card, { rotateX: 0, rotateY: 0, duration: 0.7, ease: "power3.out" });
    });
  });
}
