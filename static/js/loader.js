import { qs, prefersReducedMotion } from "./utils.js";

const SESSION_KEY = "aerova_visited";

export function initLoader() {
  const loader = qs("#loader");
  if (!loader) return;

  const body = document.body;
  const finish = () => {
    body.classList.remove("is-loading");
    document.dispatchEvent(new CustomEvent("aerova:loaded"));
  };

  if (prefersReducedMotion()) {
    loader.style.display = "none";
    finish();
    return;
  }

  const alreadyVisited = sessionStorage.getItem(SESSION_KEY);

  if (alreadyVisited) {
    // Fast, quiet fade for subsequent page loads within the same session —
    // the full cinematic moment is reserved for a visitor's first arrival.
    gsap.to(loader, {
      opacity: 0,
      duration: 0.35,
      ease: "power1.out",
      onComplete: () => {
        loader.style.display = "none";
        finish();
      },
    });
    return;
  }

  sessionStorage.setItem(SESSION_KEY, "1");

  const logoSpan = qs(".loader-logo span", loader);
  const tagline = qs(".loader-tagline", loader);
  const fill = qs(".loader-bar-fill", loader);
  const percent = qs(".loader-percent", loader);

  const counter = { value: 0 };
  const tl = gsap.timeline({
    defaults: { ease: "power3.out" },
    onComplete: () => {
      gsap.to(loader, {
        yPercent: -100,
        duration: 0.9,
        ease: "power4.inOut",
        onComplete: () => {
          loader.style.display = "none";
          finish();
        },
      });
    },
  });

  tl.to(logoSpan, { yPercent: 0, duration: 0.9 })
    .to(tagline, { opacity: 1, duration: 0.6 }, "-=0.4")
    .to(
      counter,
      {
        duration: 1.1,
        value: 100,
        ease: "power2.inOut",
        onUpdate: () => {
          const v = Math.round(counter.value);
          if (fill) fill.style.width = `${v}%`;
          if (percent) percent.textContent = `${v}`.padStart(2, "0") + "%";
        },
      },
      "-=0.2"
    )
    .to({}, { duration: 0.25 }); // brief hold at 100%
}
