import { qs, qsa, prefersReducedMotion } from "./utils.js";

export function initCheckout() {
  initCardFormatting();
  initMethodToggle();
  initProcessingOverlay();
  initConfirmationAnimation();
  initCheckinSuccessAnimation();
}

function initCardFormatting() {
  const cardInput = qs('input[name="card_number"]');
  const expiryInput = qs('input[name="expiry"]');
  const brandIcon = qs("#card-brand-icon");

  cardInput?.addEventListener("input", () => {
    let digits = cardInput.value.replace(/\D/g, "").slice(0, 19);
    cardInput.value = digits.replace(/(.{4})/g, "$1 ").trim();

    if (brandIcon) {
      let brandClass = "fa-regular fa-credit-card";
      if (digits.startsWith("4")) brandClass = "fa-brands fa-cc-visa";
      else if (/^5[1-5]/.test(digits)) brandClass = "fa-brands fa-cc-mastercard";
      else if (/^3[47]/.test(digits)) brandClass = "fa-brands fa-cc-amex";
      brandIcon.className = brandClass;
    }
  });

  expiryInput?.addEventListener("input", () => {
    let digits = expiryInput.value.replace(/\D/g, "").slice(0, 4);
    if (digits.length >= 3) digits = `${digits.slice(0, 2)}/${digits.slice(2)}`;
    expiryInput.value = digits;
  });
}

function initMethodToggle() {
  const radios = qsa('input[name="method"]');
  if (!radios.length) return;
  const cardFields = qs("#card-fields");

  const apply = (value) => {
    if (!cardFields) return;
    cardFields.style.display = value === "card" ? "" : "none";
  };
  radios.forEach((r) => r.addEventListener("change", () => apply(r.value)));
  const checked = radios.find((r) => r.checked);
  apply(checked ? checked.value : "card");
}

function initProcessingOverlay() {
  const form = qs("#checkout-form");
  const overlay = qs("#payment-processing-overlay");
  if (!form || !overlay) return;

  form.addEventListener("submit", (e) => {
    if (prefersReducedMotion() || form.dataset.submitted) return;
    e.preventDefault();
    form.dataset.submitted = "true";
    overlay.classList.add("is-active");
    gsap.fromTo(overlay, { opacity: 0 }, { opacity: 1, duration: 0.4 });
    setTimeout(() => form.submit(), 1400);
  });
}

function initConfirmationAnimation() {
  const wrap = qs("#booking-success");
  if (!wrap) return;
  const path = qs(".success-check path", wrap);
  const pnr = qs(".success-pnr", wrap);
  const ticketCard = qs(".success-ticket-card", wrap);

  if (prefersReducedMotion()) return;

  const tl = gsap.timeline({ defaults: { ease: "power3.out" } });
  if (path) tl.to(path, { strokeDashoffset: 0, duration: 0.8 });
  if (pnr) tl.fromTo(pnr, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.6 }, "-=0.3");
  if (ticketCard) {
    tl.fromTo(
      ticketCard,
      { opacity: 0, y: 40, scale: 0.96 },
      { opacity: 1, y: 0, scale: 1, duration: 0.8, ease: "power4.out" },
      "-=0.2"
    );
  }
}

function initCheckinSuccessAnimation() {
  const wrap = qs("#checkin-success");
  if (!wrap || prefersReducedMotion()) return;
  const path = qs(".success-check path", wrap);
  const heading = qs(".checkin-success-heading", wrap);
  const pass = qs(".boarding-pass-card", wrap);

  const tl = gsap.timeline({ defaults: { ease: "power3.out" } });
  if (path) tl.to(path, { strokeDashoffset: 0, duration: 0.8 });
  if (heading) tl.fromTo(heading, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.6 }, "-=0.3");
  if (pass) tl.fromTo(pass, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.7 }, "-=0.2");
}
