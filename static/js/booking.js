import { qs, qsa, prefersReducedMotion, formatCurrency } from "./utils.js";

export function initBookingWizard() {
  initPassengerAccordion();
  initSavedTravelerAutofill();
  initFieldErrorAnimations();
  initAddonSteppers();
}

function initPassengerAccordion() {
  const cards = qsa(".passenger-card");
  if (!cards.length) return;

  cards.forEach((card, i) => {
    const header = qs(".passenger-card-header", card);
    const body = qs(".passenger-card-body", card);
    if (!header || !body) return;

    const setOpen = (open) => {
      card.classList.toggle("is-open", open);
      if (prefersReducedMotion()) {
        body.style.display = open ? "" : "none";
        return;
      }
      if (open) {
        body.style.display = "";
        gsap.fromTo(body, { height: 0, opacity: 0 }, { height: "auto", opacity: 1, duration: 0.5, ease: "power3.out" });
      } else {
        gsap.to(body, {
          height: 0,
          opacity: 0,
          duration: 0.35,
          ease: "power2.in",
          onComplete: () => (body.style.display = "none"),
        });
      }
    };

    header.addEventListener("click", () => setOpen(!card.classList.contains("is-open")));
    setOpen(i === 0); // first passenger open by default
  });
}

function initSavedTravelerAutofill() {
  const dataEl = qs("#saved-travelers-data");
  if (!dataEl) return;
  let travelers = [];
  try {
    travelers = JSON.parse(dataEl.textContent);
  } catch (e) {
    return;
  }
  if (!travelers.length) return;

  qsa(".saved-traveler-select").forEach((select) => {
    select.addEventListener("change", () => {
      const traveler = travelers.find((t) => String(t.id) === select.value);
      if (!traveler) return;
      const card = select.closest(".passenger-card");
      if (!card) return;

      const map = {
        first_name: traveler.first_name,
        last_name: traveler.last_name,
        date_of_birth: traveler.date_of_birth,
        gender: traveler.gender,
        nationality: traveler.nationality,
        passport_number: traveler.passport_number,
        passport_expiry: traveler.passport_expiry,
      };
      Object.entries(map).forEach(([field, value]) => {
        const input = qs(`[name$="-${field}"]`, card);
        if (input) input.value = value || "";
      });
    });
  });
}

function initFieldErrorAnimations() {
  const errors = qsa(".field-error");
  if (!errors.length || prefersReducedMotion()) return;
  gsap.fromTo(errors, { opacity: 0, y: -6 }, { opacity: 1, y: 0, duration: 0.4, stagger: 0.04, ease: "power2.out" });

  const firstErrorCard = qs(".passenger-card:has(.field-error)");
  if (firstErrorCard) {
    firstErrorCard.classList.add("is-open");
    const body = qs(".passenger-card-body", firstErrorCard);
    if (body) body.style.display = "";
    firstErrorCard.scrollIntoView({ behavior: "smooth", block: "center" });
  }
}

function initAddonSteppers() {
  const container = qs("#addons-app");
  if (!container) return;

  const totalEl = qs("#addons-total", container);
  const currency = container.dataset.currency || "PKR";

  const recalc = () => {
    let total = 0;
    qsa(".addon-card", container).forEach((card) => {
      const price = parseFloat(card.dataset.price || "0");
      const input = qs("input[type='number']", card);
      const qty = parseInt(input.value || "0", 10);
      total += price * qty;
      card.classList.toggle("is-selected", qty > 0);
    });
    if (totalEl) totalEl.textContent = formatCurrency(total, currency);
  };

  qsa(".addon-card", container).forEach((card) => {
    const input = qs("input[type='number']", card);
    const dec = qs("[data-addon-dec]", card);
    const inc = qs("[data-addon-inc]", card);
    dec?.addEventListener("click", () => {
      input.value = Math.max(0, parseInt(input.value || "0", 10) - 1);
      recalc();
    });
    inc?.addEventListener("click", () => {
      input.value = Math.min(9, parseInt(input.value || "0", 10) + 1);
      recalc();
      if (!prefersReducedMotion()) {
        gsap.fromTo(card, { scale: 0.98 }, { scale: 1, duration: 0.3, ease: "back.out(2)" });
      }
    });
  });

  recalc();
}
