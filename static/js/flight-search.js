import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initFlightSearch() {
  const forms = qsa(".flight-search-form");
  if (!forms.length) return;

  forms.forEach((form) => {
    initTripType(form);
    initAirportSelects(form);
    initPassengerPopover(form);
    initSwapButton(form);
    initSubmitOverlay(form);
  });
}

function initTripType(form) {
  const radios = qsa('input[name="trip_type"]', form);
  const returnField = qs(".return-date-field", form);
  if (!radios.length || !returnField) return;

  const apply = (value) => {
    const show = value === "round_trip" || value === "multi_city";
    if (prefersReducedMotion()) {
      returnField.style.display = show ? "" : "none";
      return;
    }
    if (show) {
      returnField.style.display = "";
      gsap.fromTo(returnField, { opacity: 0, height: 0 }, { opacity: 1, height: "auto", duration: 0.4, ease: "power2.out" });
    } else {
      gsap.to(returnField, {
        opacity: 0,
        height: 0,
        duration: 0.3,
        ease: "power2.in",
        onComplete: () => (returnField.style.display = "none"),
      });
    }
  };

  radios.forEach((radio) => radio.addEventListener("change", () => apply(radio.value)));
  const checked = radios.find((r) => r.checked);
  if (checked) apply(checked.value);
}

function initAirportSelects(form) {
  qsa(".airport-select", form).forEach((wrapper) => {
    const select = qs("select", wrapper);
    const trigger = qs(".airport-select-trigger", wrapper);
    const panel = qs(".airport-select-panel", wrapper);
    const search = qs("input[type='search']", wrapper);
    const options = qsa(".airport-option", wrapper);
    if (!select || !trigger || !panel) return;

    const close = () => {
      panel.classList.remove("is-open");
      trigger.setAttribute("aria-expanded", "false");
    };
    const open = () => {
      qsa(".airport-select-panel.is-open").forEach((p) => p.classList.remove("is-open"));
      panel.classList.add("is-open");
      trigger.setAttribute("aria-expanded", "true");
      search?.focus();
    };

    trigger.addEventListener("click", (e) => {
      e.stopPropagation();
      panel.classList.contains("is-open") ? close() : open();
    });

    options.forEach((opt) => {
      opt.addEventListener("click", () => {
        select.value = opt.dataset.code;
        select.dispatchEvent(new Event("change", { bubbles: true }));
        const label = qs(".airport-select-label", trigger);
        if (label) label.textContent = `${opt.dataset.code} — ${opt.dataset.city}`;
        close();
      });
    });

    search?.addEventListener("input", () => {
      const q = search.value.trim().toLowerCase();
      options.forEach((opt) => {
        const match = opt.textContent.toLowerCase().includes(q);
        opt.style.display = match ? "" : "none";
      });
    });

    document.addEventListener("click", (e) => {
      if (!wrapper.contains(e.target)) close();
    });
  });
}

function initSwapButton(form) {
  const swapBtn = qs(".airport-swap-btn", form);
  if (!swapBtn) return;
  swapBtn.addEventListener("click", () => {
    const originWrapper = qs('.airport-select[data-role="origin"]', form);
    const destWrapper = qs('.airport-select[data-role="destination"]', form);
    if (!originWrapper || !destWrapper) return;

    const originSelect = qs("select", originWrapper);
    const destSelect = qs("select", destWrapper);
    const originLabel = qs(".airport-select-label", originWrapper);
    const destLabel = qs(".airport-select-label", destWrapper);

    [originSelect.value, destSelect.value] = [destSelect.value, originSelect.value];
    [originLabel.textContent, destLabel.textContent] = [destLabel.textContent, originLabel.textContent];

    if (!prefersReducedMotion()) {
      gsap.fromTo(swapBtn, { rotate: 0 }, { rotate: 180, duration: 0.5, ease: "power3.out" });
    }
  });
}

function initPassengerPopover(form) {
  const wrapper = qs(".passenger-select", form);
  if (!wrapper) return;

  const trigger = qs(".passenger-select-trigger", wrapper);
  const panel = qs(".passenger-select-panel", wrapper);
  const label = qs(".passenger-select-label", trigger);
  const counts = { adults: 1, children: 0, infants: 0 };

  const inputs = {
    adults: qs('input[name="adults"]', form),
    children: qs('input[name="children"]', form),
    infants: qs('input[name="infants"]', form),
  };

  Object.keys(counts).forEach((key) => {
    if (inputs[key] && inputs[key].value) counts[key] = parseInt(inputs[key].value, 10) || counts[key];
  });

  const updateLabel = () => {
    const total = counts.adults + counts.children + counts.infants;
    label.textContent = `${total} Passenger${total !== 1 ? "s" : ""}`;
    Object.entries(counts).forEach(([key, val]) => {
      if (inputs[key]) inputs[key].value = val;
      const display = qs(`[data-count-display="${key}"]`, panel);
      if (display) display.textContent = val;
    });
  };

  qsa("[data-count-step]", panel).forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.countKey;
      const step = parseInt(btn.dataset.countStep, 10);
      const min = key === "adults" ? 1 : 0;
      const next = counts[key] + step;
      if (next < min || next > 9) return;
      if (key === "infants" && next > counts.adults) return;
      counts[key] = next;
      updateLabel();
    });
  });

  trigger.addEventListener("click", (e) => {
    e.stopPropagation();
    panel.classList.toggle("is-open");
  });
  document.addEventListener("click", (e) => {
    if (!wrapper.contains(e.target)) panel.classList.remove("is-open");
  });

  updateLabel();
}

function initSubmitOverlay(form) {
  const overlay = qs("#search-overlay");
  if (!overlay || form.dataset.noOverlay) return;

  form.addEventListener("submit", (e) => {
    if (prefersReducedMotion()) return;
    e.preventDefault();
    overlay.classList.add("is-active");
    gsap.fromTo(overlay, { opacity: 0 }, { opacity: 1, duration: 0.4, ease: "power2.out" });
    setTimeout(() => form.submit(), 900);
  });
}
