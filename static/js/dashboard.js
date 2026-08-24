import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initDashboard() {
  const dashboard = qs("#dashboard-app");
  if (!dashboard) return;

  const tabs = qsa(".dashboard-tab", dashboard);
  const panels = qsa(".dashboard-panel", dashboard);

  const activate = (name) => {
    tabs.forEach((t) => t.classList.toggle("is-active", t.dataset.tab === name));
    panels.forEach((p) => {
      const match = p.dataset.panel === name;
      p.style.display = match ? "" : "none";
      if (match && !prefersReducedMotion()) {
        gsap.fromTo(p.children, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.5, stagger: 0.05, ease: "power3.out" });
      }
    });
  };

  tabs.forEach((tab) => tab.addEventListener("click", () => activate(tab.dataset.tab)));
  if (tabs[0]) activate(tabs[0].dataset.tab);

  const bell = qs("#notification-bell", dashboard);
  const panel = qs("#notification-panel", dashboard);
  bell?.addEventListener("click", () => panel?.classList.toggle("is-open"));
  document.addEventListener("click", (e) => {
    if (panel && !panel.contains(e.target) && e.target !== bell && !bell?.contains(e.target)) {
      panel.classList.remove("is-open");
    }
  });
}
