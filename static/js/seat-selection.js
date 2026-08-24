import { qs, qsa, getJSON, postJSON, formatCurrency, prefersReducedMotion } from "./utils.js";

const CABIN_LABELS = {
  first: "First Class",
  business: "Business Class",
  premium_economy: "Premium Economy",
  economy: "Economy",
};

const AISLE_BREAKS = {
  2: [1],
  4: [2],
  6: [3],
  7: [2, 5],
  8: [2, 6],
  9: [3, 6],
};

export function initSeatSelection() {
  const app = qs("#seat-app");
  if (!app) return;

  const dataEl = qs("#seat-app-data");
  const legs = JSON.parse(dataEl.dataset.legs);
  const passengers = JSON.parse(dataEl.dataset.passengers);
  const mapUrlTemplate = dataEl.dataset.mapUrl; // e.g. /booking/seats/map/0/  -> replace 0
  const reserveUrl = dataEl.dataset.reserveUrl;

  const grid = qs("#seat-grid", app);
  const legTabs = qsa(".seat-leg-tab", app);
  const passengerTabs = qsa(".seat-passenger-tab", app);
  const summaryList = qs("#seat-summary-list", app);
  const errorBox = qs("#seat-error", app);

  const state = {
    activeLeg: legs[0],
    activePassenger: passengers[0],
    assignments: {}, // `${flightId}:${passengerId}` -> {seat_number, extra_price}
  };

  function showError(msg) {
    if (!errorBox) return;
    errorBox.textContent = msg;
    errorBox.classList.add("is-visible");
    setTimeout(() => errorBox.classList.remove("is-visible"), 3500);
  }

  function setActiveLeg(flightId) {
    state.activeLeg = legs.find((l) => String(l.flight_id) === String(flightId)) || legs[0];
    legTabs.forEach((t) => t.classList.toggle("is-active", String(t.dataset.flightId) === String(state.activeLeg.flight_id)));
    loadSeatMap();
  }

  function setActivePassenger(passengerId) {
    state.activePassenger = passengers.find((p) => String(p.id) === String(passengerId)) || passengers[0];
    passengerTabs.forEach((t) =>
      t.classList.toggle("is-active", String(t.dataset.passengerId) === String(state.activePassenger.id))
    );
    renderSeats(state.lastSeats || []);
    renderSummary();
  }

  function renderSummary() {
    if (!summaryList) return;
    summaryList.innerHTML = "";
    passengers.forEach((p) => {
      legs.forEach((leg) => {
        const key = `${leg.flight_id}:${p.id}`;
        const info = state.assignments[key];
        const row = document.createElement("div");
        row.className = "seat-summary-row";
        row.innerHTML = `
          <span class="seat-summary-name">${p.name} <em>${leg.label}</em></span>
          <span class="seat-summary-value">${info ? info.seat_number : "Not selected"}</span>
          <span class="seat-summary-price">${info && parseFloat(info.extra_price) > 0 ? formatCurrency(info.extra_price) : ""}</span>
        `;
        summaryList.appendChild(row);
      });
    });
  }

  function aisleBreaksFor(count) {
    return AISLE_BREAKS[count] || [];
  }

  function renderSeats(seats) {
    state.lastSeats = seats;
    grid.innerHTML = "";

    const cabins = {};
    seats.forEach((s) => {
      cabins[s.cabin_class] = cabins[s.cabin_class] || [];
      cabins[s.cabin_class].push(s);
    });

    Object.entries(cabins).forEach(([cabinClass, cabinSeats]) => {
      const section = document.createElement("div");
      section.className = "seat-cabin-section";

      const heading = document.createElement("h4");
      heading.textContent = CABIN_LABELS[cabinClass] || cabinClass;
      section.appendChild(heading);

      const rows = {};
      cabinSeats.forEach((s) => {
        rows[s.row] = rows[s.row] || [];
        rows[s.row].push(s);
      });

      const columnCount = Math.max(...Object.values(rows).map((r) => r.length));
      const breaks = aisleBreaksFor(columnCount);

      Object.keys(rows)
        .sort((a, b) => Number(a) - Number(b))
        .forEach((rowNum) => {
          const rowEl = document.createElement("div");
          rowEl.className = "seat-row";

          const rowLabel = document.createElement("span");
          rowLabel.className = "seat-row-number";
          rowLabel.textContent = rowNum;
          rowEl.appendChild(rowLabel);

          rows[rowNum]
            .sort((a, b) => a.column.localeCompare(b.column))
            .forEach((seat, idx) => {
              if (breaks.includes(idx)) {
                const gap = document.createElement("span");
                gap.className = "seat-aisle";
                rowEl.appendChild(gap);
              }
              rowEl.appendChild(buildSeatButton(seat));
            });

          section.appendChild(rowEl);
        });

      grid.appendChild(section);
    });
  }

  function buildSeatButton(seat) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "seat-btn";
    btn.textContent = seat.seat_number.replace(/^\d+/, "");
    btn.dataset.seatId = seat.id;
    btn.setAttribute("aria-label", `Seat ${seat.seat_number}`);

    const myAssignment = state.assignments[`${state.activeLeg.flight_id}:${state.activePassenger.id}`];
    const isMine = myAssignment && myAssignment.seat_id === seat.id;

    if (isMine) {
      btn.classList.add("seat-btn--mine");
    } else if (seat.status === "occupied") {
      btn.classList.add("seat-btn--occupied");
    } else if (seat.status === "mine") {
      // Held by this booking but for a different passenger.
      btn.classList.add("seat-btn--taken-by-party");
    } else {
      btn.classList.add("seat-btn--available");
      if (seat.seat_type === "premium") btn.classList.add("seat-btn--premium");
      if (seat.seat_type === "exit_row") btn.classList.add("seat-btn--exit");
    }

    btn.addEventListener("click", () => handleSeatClick(seat, btn));
    return btn;
  }

  async function handleSeatClick(seat, btn) {
    if (btn.classList.contains("seat-btn--occupied") || btn.classList.contains("seat-btn--taken-by-party")) {
      if (!prefersReducedMotion()) {
        gsap.fromTo(btn, { x: -4 }, { x: 0, duration: 0.4, ease: "elastic.out(1, 0.3)" });
      }
      showError("That seat is already taken. Please choose another.");
      return;
    }

    const { data, ok } = await postJSON(reserveUrl, {
      flight_id: state.activeLeg.flight_id,
      seat_id: seat.id,
      passenger_id: state.activePassenger.id,
    });

    if (!ok) {
      showError((data && data.error) || "That seat just became unavailable.");
      loadSeatMap();
      return;
    }

    state.assignments[`${state.activeLeg.flight_id}:${state.activePassenger.id}`] = {
      seat_id: seat.id,
      seat_number: data.seat_number,
      extra_price: data.extra_price,
    };

    if (!prefersReducedMotion()) {
      gsap.fromTo(btn, { scale: 0.7 }, { scale: 1, duration: 0.5, ease: "back.out(2)" });
    }

    renderSummary();
    loadSeatMap();
  }

  async function loadSeatMap() {
    const url = mapUrlTemplate.replace(/\/0\/?$/, `/${state.activeLeg.flight_id}/`);
    const { data, ok } = await getJSON(url);
    if (ok) renderSeats(data.seats);
  }

  legTabs.forEach((tab) => tab.addEventListener("click", () => setActiveLeg(tab.dataset.flightId)));
  passengerTabs.forEach((tab) => tab.addEventListener("click", () => setActivePassenger(tab.dataset.passengerId)));

  if (legTabs[0]) legTabs[0].classList.add("is-active");
  if (passengerTabs[0]) passengerTabs[0].classList.add("is-active");

  loadSeatMap();
  renderSummary();
}
