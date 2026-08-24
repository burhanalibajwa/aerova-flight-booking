import { qs, qsa } from "./utils.js";

export function initChapterNav() {
  const nav = qs("#chapter-nav");
  const chapters = qsa("[data-chapter]");
  if (!nav || !chapters.length) return;

  gsap.registerPlugin(ScrollTrigger);

  const currentEl = qs(".chapter-current", nav);
  const progressEl = qs(".chapter-progress", nav);
  const planeEl = qs(".chapter-plane", nav);
  const labelEl = qs(".chapter-label", nav);

  const setActive = (chapter) => {
    if (currentEl) currentEl.textContent = chapter.dataset.chapter;
    if (labelEl) labelEl.textContent = chapter.dataset.chapterLabel || "";
  };

  setActive(chapters[0]);

  chapters.forEach((chapter) => {
    ScrollTrigger.create({
      trigger: chapter,
      start: "top center",
      end: "bottom center",
      onEnter: () => setActive(chapter),
      onEnterBack: () => setActive(chapter),
    });
  });

  const first = chapters[0];
  const last = chapters[chapters.length - 1];

  ScrollTrigger.create({
    trigger: first,
    start: "top top",
    endTrigger: last,
    end: "bottom bottom",
    onUpdate: (self) => {
      const pct = self.progress * 100;
      if (progressEl) progressEl.style.height = `${pct}%`;
      if (planeEl) planeEl.style.top = `${pct}%`;
    },
  });
}
