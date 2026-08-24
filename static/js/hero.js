import { qs, qsa, prefersReducedMotion, splitChars } from "./utils.js";

export function initHero() {
  const hero = qs("#hero");
  if (!hero) return;

  gsap.registerPlugin(ScrollTrigger);
  const reduced = prefersReducedMotion();

  const headingLines = qsa(".hero-heading [data-split-chars]", hero);
  const subheading = qs(".hero-subheading", hero);
  const actions = qsa(".hero-actions .btn", hero);
  const bg = qs(".hero-bg img", hero);
  const plane = qs(".hero-plane", hero);
  const clouds = qsa(".hero-cloud", hero);
  const scrollIndicator = qs(".hero-scroll-indicator", hero);

  const charSets = headingLines.map((line) => splitChars(line));

  const playEntrance = () => {
    const tl = gsap.timeline({ defaults: { ease: "power4.out" } });

    if (bg) tl.fromTo(bg, { scale: 1.18 }, { scale: 1.05, duration: 2.4, ease: "power2.out" }, 0);

    charSets.forEach((chars, i) => {
      tl.to(chars, { yPercent: 0, duration: 0.9, stagger: 0.025 }, 0.15 + i * 0.35);
    });

    if (subheading) {
      tl.fromTo(subheading, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.9 }, "-=0.4");
    }
    if (actions.length) {
      tl.fromTo(
        actions,
        { opacity: 0, y: 24 },
        { opacity: 1, y: 0, duration: 0.7, stagger: 0.12 },
        "-=0.55"
      );
    }
    if (plane) {
      tl.fromTo(plane, { x: "-8vw", opacity: 0 }, { x: "0vw", opacity: 1, duration: 1.4 }, "-=0.9");
    }
    if (scrollIndicator) {
      tl.fromTo(scrollIndicator, { opacity: 0 }, { opacity: 1, duration: 0.6 }, "-=0.3");
    }
  };

  if (reduced) {
    charSets.flat().forEach((c) => (c.style.transform = "none"));
    if (subheading) subheading.style.opacity = 1;
    actions.forEach((a) => (a.style.opacity = 1));
    if (plane) plane.style.opacity = 1;
    if (scrollIndicator) scrollIndicator.style.opacity = 1;
  } else {
    document.addEventListener("aerova:loaded", playEntrance, { once: true });
    // Fallback in case the loader already fired before this module attached.
    if (!document.body.classList.contains("is-loading")) playEntrance();
  }

  // --- Continuous plane drift ---
  if (!reduced && plane) {
    gsap.to(plane, { y: "-=14", duration: 3.2, repeat: -1, yoyo: true, ease: "sine.inOut" });
  }

  // --- Mouse parallax depth ---
  if (!reduced) {
    hero.addEventListener("mousemove", (e) => {
      const { innerWidth, innerHeight } = window;
      const px = (e.clientX / innerWidth - 0.5) * 2;
      const py = (e.clientY / innerHeight - 0.5) * 2;
      if (bg) gsap.to(bg, { x: px * 12, y: py * 8, duration: 1.2, ease: "power2.out" });
      if (plane) gsap.to(plane, { x: `+=${px * 6}`, duration: 1, ease: "power2.out", overwrite: "auto" });
      clouds.forEach((cloud, i) => {
        const depth = (i + 1) * 6;
        gsap.to(cloud, { x: px * depth, y: py * (depth / 2), duration: 1.4, ease: "power2.out" });
      });
    });
  }

  // --- Scroll-linked parallax: hero elements move at different speeds ---
  if (!reduced) {
    if (bg) {
      gsap.to(bg, {
        yPercent: 18,
        ease: "none",
        scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: true },
      });
    }
    const content = qs(".hero-content", hero);
    if (content) {
      gsap.to(content, {
        yPercent: -30,
        opacity: 0.4,
        ease: "none",
        scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: true },
      });
    }
    if (plane) {
      gsap.to(plane, {
        yPercent: -60,
        xPercent: 40,
        scale: 0.8,
        ease: "none",
        scrollTrigger: { trigger: hero, start: "top top", end: "bottom top", scrub: true },
      });
    }
  }
}
