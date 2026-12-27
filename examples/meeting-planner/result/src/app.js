import {
  dayShift,
  daySlots,
  localTime,
  offsetMinutes,
  overlap,
} from "./time.js";

const AWAKE_FROM = 8;
const AWAKE_TO = 22;
const STEP_MINUTES = 30;

const CITIES = [
  { name: "Adelaide", zone: "Australia/Adelaide" },
  { name: "Auckland", zone: "Pacific/Auckland" },
  { name: "Bangkok", zone: "Asia/Bangkok" },
  { name: "Berlin", zone: "Europe/Berlin" },
  { name: "Cairo", zone: "Africa/Cairo" },
  { name: "Chicago", zone: "America/Chicago" },
  { name: "Denver", zone: "America/Denver" },
  { name: "Dubai", zone: "Asia/Dubai" },
  { name: "Hong Kong", zone: "Asia/Hong_Kong" },
  { name: "Honolulu", zone: "Pacific/Honolulu" },
  { name: "Johannesburg", zone: "Africa/Johannesburg" },
  { name: "Kathmandu", zone: "Asia/Kathmandu" },
  { name: "Kolkata", zone: "Asia/Kolkata" },
  { name: "London", zone: "Europe/London" },
  { name: "Lord Howe", zone: "Australia/Lord_Howe" },
  { name: "Mexico City", zone: "America/Mexico_City" },
  { name: "Nairobi", zone: "Africa/Nairobi" },
  { name: "New York", zone: "America/New_York" },
  { name: "Paris", zone: "Europe/Paris" },
  { name: "Reykjavik", zone: "Atlantic/Reykjavik" },
  { name: "San Francisco", zone: "America/Los_Angeles" },
  { name: "São Paulo", zone: "America/Sao_Paulo" },
  { name: "Seoul", zone: "Asia/Seoul" },
  { name: "Singapore", zone: "Asia/Singapore" },
  { name: "St. John's", zone: "America/St_Johns" },
  { name: "Sydney", zone: "Australia/Sydney" },
  { name: "Taipei", zone: "Asia/Taipei" },
  { name: "Tokyo", zone: "Asia/Tokyo" },
  { name: "Toronto", zone: "America/Toronto" },
  { name: "Zurich", zone: "Europe/Zurich" },
];

const CITY_BY_ZONE = new Map(CITIES.map((city) => [city.zone, city]));

const INITIAL_ZONES = [
  "Asia/Seoul",
  "Europe/London",
  "America/Los_Angeles",
];

const weekdayFormatter = new Intl.DateTimeFormat("en-GB", {
  weekday: "short",
  timeZone: "UTC",
});

// Application state
const state = {
  zones: [...INITIAL_ZONES],
  homeZone: "Asia/Seoul",
  date: localTime("Asia/Seoul", new Date()).date,
  selectedIndex: 0,
  slots: [],
  commonIndices: [],
  commonSet: new Set(),
  leastBadIndices: [],
  leastBadSet: new Set(),
  primaryLeastBadIndex: 0,
  leastBadInfo: null,
  copyResetTimer: null,
};

// Cached DOM references
const els = {
  dateInput: document.getElementById("date-input"),
  addCityForm: document.getElementById("add-city-form"),
  citySelect: document.getElementById("city-select"),
  noOverlapBanner: document.getElementById("no-overlap-banner"),
  noOverlapText: document.getElementById("no-overlap-text"),
  jumpLeastBadBtn: document.getElementById("jump-least-bad-btn"),
  timelineViewport: document.getElementById("timeline-viewport"),
  timelineScroll: document.getElementById("timeline-scroll"),
  timelineGrid: document.getElementById("timeline-grid"),
  readoutSummary: document.getElementById("readout-summary"),
  readoutList: document.getElementById("readout-list"),
  copyTimesBtn: document.getElementById("copy-times-btn"),
  liveStatus: document.getElementById("live-status"),
};

// Formatting helpers
function pad2(n) {
  return String(n).padStart(2, "0");
}

function formatTime(hour, minute) {
  return `${pad2(hour)}:${pad2(minute)}`;
}

function formatOffset(mins) {
  if (mins === 0) return "UTC+0";
  const sign = mins > 0 ? "+" : "-";
  const abs = Math.abs(mins);
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  return m === 0 ? `UTC${sign}${h}` : `UTC${sign}${h}:${pad2(m)}`;
}

function formatWeekday(dateStr) {
  const utcDate = new Date(`${dateStr}T00:00:00Z`);
  if (Number.isNaN(utcDate.getTime())) return "";
  return weekdayFormatter.format(utcDate);
}

function formatDuration(mins) {
  const h = Math.floor(mins / 60);
  const m = mins % 60;
  if (h === 0) return `${m}m`;
  if (m === 0) return `${h}h`;
  return `${h}h ${m}m`;
}

function cityName(zone) {
  return CITY_BY_ZONE.get(zone)?.name ?? zone;
}

function isAwakeTime(hour, minute) {
  const total = hour * 60 + minute;
  return total >= AWAKE_FROM * 60 && total < AWAKE_TO * 60;
}

// Compute minutes by which a 30-min slot [start, start + 30m] extends outside [08:00, 22:00]
function sleepPenaltyMinutes(hour, minute) {
  const m = hour * 60 + minute;
  if (m >= AWAKE_FROM * 60 && m < AWAKE_TO * 60) return 0;
  const beforeMorning = m < AWAKE_FROM * 60
    ? AWAKE_FROM * 60 - m
    : (1440 - m) + AWAKE_FROM * 60;
  const afterEvening = (m >= AWAKE_TO * 60
    ? m - AWAKE_TO * 60
    : m + (1440 - AWAKE_TO * 60)) + STEP_MINUTES;
  return Math.min(beforeMorning, afterEvening);
}

function computeLeastBad(slots, zones, homeZone) {
  if (slots.length === 0) {
    return { indices: [], primaryIndex: 0, info: null };
  }

  let bestMax = Infinity;
  let bestTotal = Infinity;
  let bestAwake = -1;
  let candidates = [];

  for (let i = 0; i < slots.length; i += 1) {
    const slot = slots[i];
    let maxPenalty = 0;
    let totalPenalty = 0;
    let awakeCount = 0;

    for (const zone of zones) {
      const { hour, minute } = localTime(zone, slot);
      const penalty = sleepPenaltyMinutes(hour, minute);
      if (penalty === 0) {
        awakeCount += 1;
      } else {
        if (penalty > maxPenalty) maxPenalty = penalty;
        totalPenalty += penalty;
      }
    }

    const isBetter =
      maxPenalty < bestMax ||
      (maxPenalty === bestMax && totalPenalty < bestTotal) ||
      (maxPenalty === bestMax && totalPenalty === bestTotal && awakeCount > bestAwake);

    const isTied =
      maxPenalty === bestMax &&
      totalPenalty === bestTotal &&
      awakeCount === bestAwake;

    if (isBetter) {
      bestMax = maxPenalty;
      bestTotal = totalPenalty;
      bestAwake = awakeCount;
      candidates = [i];
    } else if (isTied) {
      candidates.push(i);
    }
  }

  // Prefer the candidate closest to 13:00 in the home zone when tied
  let primaryIndex = candidates[0] ?? 0;
  let bestMiddayDiff = Infinity;
  for (const idx of candidates) {
    const { hour, minute } = localTime(homeZone, slots[idx]);
    const diff = Math.abs((hour * 60 + minute) - 13 * 60);
    if (diff < bestMiddayDiff) {
      bestMiddayDiff = diff;
      primaryIndex = idx;
    }
  }

  return {
    indices: candidates,
    primaryIndex,
    info: {
      maxPenalty: bestMax,
      totalPenalty: bestTotal,
      awakeCount: bestAwake,
    },
  };
}

function contiguousRuns(indices) {
  if (indices.length === 0) return [];
  const runs = [];
  let start = indices[0];
  let prev = indices[0];
  for (let i = 1; i < indices.length; i += 1) {
    const cur = indices[i];
    if (cur === prev + 1) {
      prev = cur;
    } else {
      runs.push([start, prev]);
      start = cur;
      prev = cur;
    }
  }
  runs.push([start, prev]);
  return runs;
}

function announce(message) {
  els.liveStatus.textContent = "";
  requestAnimationFrame(() => {
    els.liveStatus.textContent = message;
  });
}

// Recompute schedule data for current zones, homeZone, date
function recomputeSchedule({ preserveInstant = null } = {}) {
  state.slots = daySlots(state.homeZone, state.date, STEP_MINUTES);

  const commonDates = overlap(
    state.zones,
    state.homeZone,
    state.date,
    AWAKE_FROM,
    AWAKE_TO,
    STEP_MINUTES
  );
  const commonTimestamps = new Set(commonDates.map((d) => d.getTime()));

  state.commonIndices = [];
  state.commonSet = new Set();
  state.slots.forEach((slot, idx) => {
    if (commonTimestamps.has(slot.getTime())) {
      state.commonIndices.push(idx);
      state.commonSet.add(idx);
    }
  });

  if (state.commonIndices.length === 0) {
    const lb = computeLeastBad(state.slots, state.zones, state.homeZone);
    state.leastBadIndices = lb.indices;
    state.leastBadSet = new Set(lb.indices);
    state.primaryLeastBadIndex = lb.primaryIndex;
    state.leastBadInfo = lb.info;
  } else {
    state.leastBadIndices = [];
    state.leastBadSet = new Set();
    state.primaryLeastBadIndex = 0;
    state.leastBadInfo = null;
  }

  // Choose selectedIndex: keep the user's selected instant whenever it is still in the home day
  let nextIndex = null;
  if (preserveInstant !== null) {
    const found = state.slots.findIndex((s) => s.getTime() === preserveInstant);
    if (found !== -1) {
      nextIndex = found;
    }
  }

  if (nextIndex === null) {
    if (state.commonIndices.length > 0) {
      nextIndex = state.commonIndices[0];
    } else {
      nextIndex = state.primaryLeastBadIndex;
    }
  }

  state.selectedIndex = Math.max(0, Math.min(nextIndex, state.slots.length - 1));
}

function populateCitySelector() {
  const added = new Set(state.zones);
  els.citySelect.innerHTML = "";

  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = "Add a city…";
  els.citySelect.appendChild(placeholder);

  for (const city of CITIES) {
    const option = document.createElement("option");
    option.value = city.zone;
    const isAdded = added.has(city.zone);
    option.disabled = isAdded;
    option.textContent = isAdded ? `${city.name} (added)` : city.name;
    els.citySelect.appendChild(option);
  }
}

function renderBanner() {
  if (state.commonIndices.length > 0 || state.slots.length === 0) {
    els.noOverlapBanner.hidden = true;
    return;
  }

  const slot = state.slots[state.primaryLeastBadIndex];
  const homeLocal = localTime(state.homeZone, slot);
  const homeEnd = localTime(
    state.homeZone,
    new Date(slot.getTime() + STEP_MINUTES * 60_000)
  );
  const homeRange = `${formatTime(homeLocal.hour, homeLocal.minute)}–${formatTime(homeEnd.hour, homeEnd.minute)}`;
  const { awakeCount, maxPenalty } = state.leastBadInfo;
  const totalCities = state.zones.length;

  els.noOverlapText.textContent =
    `No common awake time (08:00–22:00) for all ${totalCities} cities. ` +
    `Least-bad 30-min slot: ${homeRange} ${cityName(state.homeZone)} ` +
    `(${awakeCount} of ${totalCities} awake; farthest 30-min slot extends ${formatDuration(maxPenalty)} outside 08:00–22:00).`;

  els.noOverlapBanner.hidden = false;
}

function buildColumnAriaLabel(colIndex) {
  const slot = state.slots[colIndex];
  const homeLocal = localTime(state.homeZone, slot);
  const homeClock = formatTime(homeLocal.hour, homeLocal.minute);

  let status = "";
  if (state.commonSet.has(colIndex)) {
    status = "All awake";
  } else if (state.leastBadSet.has(colIndex)) {
    status = "Least-bad option";
  } else {
    status = "Mixed hours";
  }

  const cityDetails = state.zones.map((zone) => {
    const lt = localTime(zone, slot);
    const awakeLabel = isAwakeTime(lt.hour, lt.minute) ? "awake" : "night";
    const shift = dayShift(zone, state.homeZone, slot);
    const shiftStr = shift === 1 ? ", +1 day" : shift === -1 ? ", -1 day" : "";
    return `${cityName(zone)} ${formatTime(lt.hour, lt.minute)} (${awakeLabel}${shiftStr})`;
  });

  return `${homeClock} ${cityName(state.homeZone)}, ${status}. ${cityDetails.join("; ")}.`;
}

function renderTimelineGrid() {
  const grid = els.timelineGrid;
  grid.innerHTML = "";
  grid.style.setProperty("--slot-count", String(state.slots.length));
  grid.style.setProperty("--selected-col", String(state.selectedIndex));
  grid.classList.remove("has-hover");

  const fragment = document.createDocumentFragment();

  // Overlays for hover guide and active selection frame
  const hoverGuide = document.createElement("div");
  hoverGuide.className = "col-hover-guide";
  hoverGuide.setAttribute("aria-hidden", "true");
  fragment.appendChild(hoverGuide);

  const selectionFrame = document.createElement("div");
  selectionFrame.className = "col-selection-frame";
  selectionFrame.setAttribute("aria-hidden", "true");
  fragment.appendChild(selectionFrame);

  // Sticky top-left rail header
  const railHeader = document.createElement("div");
  railHeader.className = "rail-header";

  const headerTitle = document.createElement("span");
  headerTitle.className = "rail-header-title";
  headerTitle.textContent = "Home day";
  railHeader.appendChild(headerTitle);

  const headerMeta = document.createElement("span");
  headerMeta.className = "rail-header-meta";
  headerMeta.textContent = state.date;

  if (state.slots.length !== 48) {
    const hours = (state.slots.length * STEP_MINUTES) / 60;
    const dstBadge = document.createElement("span");
    dstBadge.className = "dst-badge";
    dstBadge.textContent = `${hours}h DST`;
    headerMeta.appendChild(dstBadge);
  }
  railHeader.appendChild(headerMeta);
  fragment.appendChild(railHeader);

  // Top band backdrop
  const bandBackdrop = document.createElement("div");
  bandBackdrop.className = "band-backdrop";
  bandBackdrop.setAttribute("aria-hidden", "true");
  fragment.appendChild(bandBackdrop);

  // Contiguous band brackets (All awake or Best)
  const isCommonMode = state.commonIndices.length > 0;
  const bandIndices = isCommonMode ? state.commonIndices : state.leastBadIndices;
  for (const [start, end] of contiguousRuns(bandIndices)) {
    const band = document.createElement("div");
    band.className = `ruler-band ${isCommonMode ? "is-common" : "is-least-bad"}`;
    band.style.gridColumn = `${start + 2} / ${end + 3}`;
    const span = end - start + 1;
    if (isCommonMode) {
      band.textContent = span >= 3 ? "All awake" : span === 2 ? "All" : "◆";
    } else {
      band.textContent = span >= 2 ? "Best" : "△";
    }
    band.setAttribute("aria-hidden", "true");
    fragment.appendChild(band);
  }

  // Row 2: Interactive ruler column buttons (roving tabindex)
  for (let i = 0; i < state.slots.length; i += 1) {
    const slot = state.slots[i];
    const homeLocal = localTime(state.homeZone, slot);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "ruler-cell";
    btn.style.gridColumn = String(i + 2);
    btn.dataset.col = String(i);
    btn.tabIndex = i === state.selectedIndex ? 0 : -1;
    btn.setAttribute("aria-pressed", String(i === state.selectedIndex));
    btn.setAttribute("aria-label", buildColumnAriaLabel(i));

    if (state.commonSet.has(i)) btn.classList.add("is-common");
    if (state.leastBadSet.has(i)) btn.classList.add("is-least-bad");
    if (i === state.selectedIndex) btn.classList.add("is-selected");

    const pip = document.createElement("span");
    pip.className = "ruler-pip";
    pip.setAttribute("aria-hidden", "true");
    if (state.commonSet.has(i)) {
      pip.textContent = "◆";
    } else if (state.leastBadSet.has(i)) {
      pip.textContent = "△";
    }
    btn.appendChild(pip);

    const timeEl = document.createElement("span");
    timeEl.className = "ruler-time";
    timeEl.setAttribute("aria-hidden", "true");
    if (i === state.selectedIndex) {
      timeEl.textContent = formatTime(homeLocal.hour, homeLocal.minute);
    } else if (homeLocal.minute === 0) {
      timeEl.textContent = pad2(homeLocal.hour);
    } else {
      timeEl.textContent = "·";
    }
    btn.appendChild(timeEl);

    fragment.appendChild(btn);
  }

  // Rows 3..M+2: One row per city
  const selectedInstant = state.slots[state.selectedIndex];
  const canRemove = state.zones.length > 1;

  state.zones.forEach((zone, rowIdx) => {
    const gridRow = rowIdx + 3;
    const isHome = zone === state.homeZone;
    const isLastRow = rowIdx === state.zones.length - 1;
    const name = cityName(zone);

    // Sticky city rail
    const rail = document.createElement("div");
    rail.className = `city-rail${isLastRow ? " is-last-row" : ""}`;
    rail.style.gridRow = String(gridRow);
    rail.dataset.zone = zone;

    const nameRow = document.createElement("div");
    nameRow.className = "city-name-row";

    const nameEl = document.createElement("span");
    nameEl.className = "city-name";
    nameEl.textContent = name;
    nameEl.title = name;
    nameRow.appendChild(nameEl);

    if (isHome) {
      const homeBadge = document.createElement("span");
      homeBadge.className = "home-badge";
      homeBadge.textContent = "Home";
      nameRow.appendChild(homeBadge);
    }

    const subrow = document.createElement("div");
    subrow.className = "city-subrow";

    const offsetEl = document.createElement("span");
    offsetEl.className = "city-offset";
    offsetEl.dataset.offsetZone = zone;
    offsetEl.textContent = formatOffset(offsetMinutes(zone, selectedInstant));
    subrow.appendChild(offsetEl);

    const actions = document.createElement("div");
    actions.className = "city-actions";

    if (!isHome) {
      const homeBtn = document.createElement("button");
      homeBtn.type = "button";
      homeBtn.className = "rail-btn";
      homeBtn.dataset.action = "set-home";
      homeBtn.dataset.zone = zone;
      homeBtn.title = `Make ${name} the home city`;
      homeBtn.setAttribute("aria-label", `Set ${name} as home`);
      homeBtn.innerHTML =
        `<span class="rail-btn-icon" aria-hidden="true">⌂</span>` +
        `<span class="rail-btn-label">Home</span>`;
      actions.appendChild(homeBtn);
    }

    const removeBtn = document.createElement("button");
    removeBtn.type = "button";
    removeBtn.className = "rail-btn";
    removeBtn.dataset.action = "remove-city";
    removeBtn.dataset.zone = zone;
    removeBtn.disabled = !canRemove;
    removeBtn.title = canRemove ? `Remove ${name}` : "At least one city is required";
    removeBtn.setAttribute("aria-label", `Remove ${name}`);
    removeBtn.innerHTML =
      `<span class="rail-btn-icon" aria-hidden="true">×</span>` +
      `<span class="rail-btn-label">Remove</span>`;
    actions.appendChild(removeBtn);

    subrow.appendChild(actions);
    rail.appendChild(nameRow);
    rail.appendChild(subrow);
    fragment.appendChild(rail);

    // Strip cells for this city
    let prevDate = null;
    let prevWasNight = false;

    for (let i = 0; i < state.slots.length; i += 1) {
      const slot = state.slots[i];
      const lt = localTime(zone, slot);
      const awake = isAwakeTime(lt.hour, lt.minute);
      const isNight = !awake;
      const isCommon = state.commonSet.has(i);
      const isLeastBad = state.leastBadSet.has(i);
      const isDayStart = i > 0 && lt.date !== prevDate;
      const isNightOnset = isNight && (i === 0 || !prevWasNight);

      const cell = document.createElement("div");
      cell.className = "slot-cell";
      cell.style.gridRow = String(gridRow);
      cell.style.gridColumn = String(i + 2);
      cell.dataset.col = String(i);
      cell.setAttribute("aria-hidden", "true");

      if (isLastRow) cell.classList.add("is-last-row");
      if (isDayStart) cell.classList.add("is-day-start");
      if (isCommon) {
        cell.classList.add("state-common");
      } else if (awake) {
        cell.classList.add("state-awake");
      } else {
        cell.classList.add("state-night");
      }
      if (isLeastBad) cell.classList.add("is-least-bad");

      const bar = document.createElement("div");
      bar.className = "slot-bar";

      if (isNightOnset) {
        const moon = document.createElement("span");
        moon.className = "night-glyph";
        moon.textContent = "☾";
        bar.appendChild(moon);
      }

      if (lt.minute === 0) {
        const label = document.createElement("span");
        label.textContent = pad2(lt.hour);
        bar.appendChild(label);
      } else if (lt.minute === 30) {
        const tick = document.createElement("span");
        tick.className = "slot-half-tick";
        bar.appendChild(tick);
      } else if (lt.minute === 15 || (i === 0 && lt.minute === 45)) {
        // Quarter-hour zones (e.g., Asia/Kathmandu UTC+5:45)
        const label = document.createElement("span");
        label.className = "slot-label-quarter";
        label.textContent = `${lt.hour}:${pad2(lt.minute)}`;
        bar.appendChild(label);
      } else {
        const tick = document.createElement("span");
        tick.className = "slot-half-tick";
        bar.appendChild(tick);
      }

      cell.appendChild(bar);
      fragment.appendChild(cell);

      prevDate = lt.date;
      prevWasNight = isNight;
    }
  });

  grid.appendChild(fragment);
  updateScrollFades();
}

// Fast UI update when only the selected column changes (keeps focus intact)
function updateSelectionUI({ moveFocus = false, scrollBehavior = "nearest" } = {}) {
  if (state.slots.length === 0) return;

  const idx = state.selectedIndex;
  const selectedInstant = state.slots[idx];

  els.timelineGrid.style.setProperty("--selected-col", String(idx));

  // Update ruler buttons
  const rulerButtons = els.timelineGrid.querySelectorAll(".ruler-cell");
  rulerButtons.forEach((btn) => {
    const col = Number(btn.dataset.col);
    const isSelected = col === idx;
    const wasSelected = btn.classList.contains("is-selected");
    if (isSelected !== wasSelected) {
      btn.classList.toggle("is-selected", isSelected);
      btn.tabIndex = isSelected ? 0 : -1;
      btn.setAttribute("aria-pressed", String(isSelected));
      const homeLocal = localTime(state.homeZone, state.slots[col]);
      const timeEl = btn.querySelector(".ruler-time");
      if (timeEl) {
        if (isSelected) {
          timeEl.textContent = formatTime(homeLocal.hour, homeLocal.minute);
        } else if (homeLocal.minute === 0) {
          timeEl.textContent = pad2(homeLocal.hour);
        } else {
          timeEl.textContent = "·";
        }
      }
    }
  });

  // Update live UTC offsets in sticky city rails (matters on DST days)
  const offsetEls = els.timelineGrid.querySelectorAll("[data-offset-zone]");
  offsetEls.forEach((el) => {
    const zone = el.dataset.offsetZone;
    el.textContent = formatOffset(offsetMinutes(zone, selectedInstant));
  });

  renderReadout();

  if (scrollBehavior === "center") {
    scrollColumnIntoView(idx, { center: true });
  } else if (scrollBehavior === "nearest") {
    scrollColumnIntoView(idx, { center: false });
  }

  if (moveFocus) {
    const activeBtn = els.timelineGrid.querySelector(`.ruler-cell[data-col="${idx}"]`);
    if (activeBtn) {
      activeBtn.focus({ preventScroll: true });
    }
  }
}

function renderReadout() {
  if (state.slots.length === 0) {
    els.readoutSummary.textContent = "";
    els.readoutList.innerHTML = "";
    return;
  }

  const slot = state.slots[state.selectedIndex];
  const homeLocal = localTime(state.homeZone, slot);
  const homeClock = formatTime(homeLocal.hour, homeLocal.minute);

  let statusTag = "";
  if (state.commonSet.has(state.selectedIndex)) {
    statusTag = "All cities awake";
  } else if (state.leastBadSet.has(state.selectedIndex)) {
    statusTag = "Least-bad option";
  } else {
    const awakeCount = state.zones.filter((z) => {
      const lt = localTime(z, slot);
      return isAwakeTime(lt.hour, lt.minute);
    }).length;
    statusTag = `${awakeCount} of ${state.zones.length} awake`;
  }

  els.readoutSummary.textContent =
    `${homeClock} ${cityName(state.homeZone)} · ${homeLocal.date} (${formatWeekday(homeLocal.date)}) · ${statusTag}`;

  const fragment = document.createDocumentFragment();

  for (const zone of state.zones) {
    const lt = localTime(zone, slot);
    const awake = isAwakeTime(lt.hour, lt.minute);
    const shift = dayShift(zone, state.homeZone, slot);
    const offsetStr = formatOffset(offsetMinutes(zone, slot));
    const isHome = zone === state.homeZone;
    const name = cityName(zone);

    const li = document.createElement("li");
    li.className = "readout-row";

    const cityWrap = document.createElement("div");
    cityWrap.className = "readout-city";

    const nameSpan = document.createElement("span");
    nameSpan.className = "readout-city-name";
    nameSpan.textContent = name;
    cityWrap.appendChild(nameSpan);

    if (isHome) {
      const badge = document.createElement("span");
      badge.className = "home-badge";
      badge.textContent = "Home";
      cityWrap.appendChild(badge);
    }

    const timeSpan = document.createElement("span");
    timeSpan.className = "readout-time";
    timeSpan.textContent = formatTime(lt.hour, lt.minute);

    const dateWrap = document.createElement("div");
    dateWrap.className = "readout-date-wrap";

    const dateText = document.createElement("span");
    dateText.textContent = `${lt.date} (${formatWeekday(lt.date)})`;
    dateWrap.appendChild(dateText);

    if (shift !== 0) {
      const pill = document.createElement("span");
      pill.className = `day-shift-pill ${shift > 0 ? "is-plus" : "is-minus"}`;
      pill.textContent = shift > 0 ? "+1 day" : "-1 day";
      dateWrap.appendChild(pill);
    }

    const stateSpan = document.createElement("span");
    stateSpan.className = `readout-state ${awake ? "is-awake" : "is-night"}`;
    stateSpan.textContent = awake ? "Awake" : "☾ Night";

    const offsetSpan = document.createElement("span");
    offsetSpan.className = "readout-offset";
    offsetSpan.textContent = offsetStr;

    li.appendChild(cityWrap);
    li.appendChild(timeSpan);
    li.appendChild(dateWrap);
    li.appendChild(stateSpan);
    li.appendChild(offsetSpan);

    fragment.appendChild(li);
  }

  els.readoutList.innerHTML = "";
  els.readoutList.appendChild(fragment);
}

function buildCopyText() {
  const slot = state.slots[state.selectedIndex];
  const homeLocal = localTime(state.homeZone, slot);
  const lines = [
    `Meeting time — ${homeLocal.date} (Home: ${cityName(state.homeZone)})`,
  ];

  for (const zone of state.zones) {
    const lt = localTime(zone, slot);
    const shift = dayShift(zone, state.homeZone, slot);
    const offsetStr = formatOffset(offsetMinutes(zone, slot));
    const isHome = zone === state.homeZone;
    const label = isHome ? `${cityName(zone)} (Home)` : cityName(zone);
    const shiftPart = shift === 1 ? ", +1 day" : shift === -1 ? ", -1 day" : "";
    lines.push(
      `${label}: ${formatTime(lt.hour, lt.minute)}, ${lt.date} (${offsetStr}${shiftPart})`
    );
  }

  return lines.join("\n");
}

async function copySelectedTimes() {
  if (state.slots.length === 0) return;
  const text = buildCopyText();
  let copied = false;

  if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
    } catch {
      copied = false;
    }
  }

  if (!copied) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    ta.style.pointerEvents = "none";
    document.body.appendChild(ta);
    ta.select();
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    }
    document.body.removeChild(ta);
  }

  if (state.copyResetTimer !== null) {
    clearTimeout(state.copyResetTimer);
  }

  els.copyTimesBtn.textContent = copied ? "Copied" : "Copy failed";
  announce(copied ? "Copied meeting times to clipboard." : "Could not copy meeting times.");

  state.copyResetTimer = setTimeout(() => {
    els.copyTimesBtn.textContent = "Copy times";
    state.copyResetTimer = null;
  }, 2000);
}

// Horizontal scroll helpers keeping columns clear of the sticky left rail
function getLayoutMetrics() {
  const styles = getComputedStyle(els.timelineGrid);
  const railW = parseFloat(styles.getPropertyValue("--rail-w")) || 236;
  const slotW = parseFloat(styles.getPropertyValue("--slot-w")) || 36;
  return { railW, slotW };
}

function scrollColumnIntoView(colIndex, { center = false } = {}) {
  const scrollEl = els.timelineScroll;
  if (!scrollEl) return;
  const { railW, slotW } = getLayoutMetrics();
  const visibleTrackWidth = Math.max(slotW, scrollEl.clientWidth - railW);
  const colLeft = colIndex * slotW;
  const colRight = colLeft + slotW;

  if (center) {
    const target = colLeft - (visibleTrackWidth - slotW) / 2;
    scrollEl.scrollLeft = Math.max(0, target);
  } else {
    const viewLeft = scrollEl.scrollLeft;
    const viewRight = viewLeft + visibleTrackWidth;
    if (colLeft < viewLeft) {
      scrollEl.scrollLeft = Math.max(0, colLeft - slotW * 0.5);
    } else if (colRight > viewRight) {
      scrollEl.scrollLeft = colRight - visibleTrackWidth + slotW * 0.5;
    }
  }

  updateScrollFades();
}

function updateScrollFades() {
  const scrollEl = els.timelineScroll;
  if (!scrollEl) return;
  const maxScroll = scrollEl.scrollWidth - scrollEl.clientWidth;
  const canLeft = scrollEl.scrollLeft > 2;
  const canRight = maxScroll - scrollEl.scrollLeft > 2;
  els.timelineViewport.classList.toggle("can-scroll-left", canLeft);
  els.timelineViewport.classList.toggle("can-scroll-right", canRight);
}

function fullRender({ preserveInstant = null, centerScroll = true } = {}) {
  recomputeSchedule({ preserveInstant });
  els.dateInput.value = state.date;
  populateCitySelector();
  renderBanner();
  renderTimelineGrid();
  renderReadout();
  scrollColumnIntoView(state.selectedIndex, { center: centerScroll });
}

// Event handlers
function handleDateChange() {
  const value = els.dateInput.value;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return;
  const parsed = new Date(`${value}T00:00:00Z`);
  if (Number.isNaN(parsed.getTime()) || parsed.toISOString().slice(0, 10) !== value) return;
  state.date = value;
  fullRender({ centerScroll: true });
  announce(`Date changed to ${value}.`);
}

function handleAddCity(event) {
  event.preventDefault();
  const zone = els.citySelect.value;
  if (!zone || !CITY_BY_ZONE.has(zone) || state.zones.includes(zone)) {
    els.citySelect.focus();
    return;
  }

  const prevInstant = state.slots[state.selectedIndex]?.getTime() ?? null;
  state.zones.push(zone);
  fullRender({ preserveInstant: prevInstant, centerScroll: true });
  els.citySelect.value = "";
  announce(`Added ${cityName(zone)}.`);
}

function focusActiveRulerColumn() {
  const activeBtn = els.timelineGrid.querySelector(`.ruler-cell[data-col="${state.selectedIndex}"]`);
  if (activeBtn) {
    activeBtn.focus({ preventScroll: true });
  }
}

function handleSetHome(zone) {
  if (!state.zones.includes(zone) || zone === state.homeZone) return;
  const prevInstant = state.slots[state.selectedIndex]?.getTime() ?? null;
  state.homeZone = zone;
  // Move home city to top row so it aligns directly under the home ruler
  state.zones = [zone, ...state.zones.filter((z) => z !== zone)];
  fullRender({ preserveInstant: prevInstant, centerScroll: true });
  focusActiveRulerColumn();
  announce(`${cityName(zone)} is now the home city.`);
}

function handleRemoveCity(zone) {
  if (state.zones.length <= 1 || !state.zones.includes(zone)) return;
  const prevInstant = state.slots[state.selectedIndex]?.getTime() ?? null;
  const removedName = cityName(zone);
  state.zones = state.zones.filter((z) => z !== zone);

  if (state.homeZone === zone) {
    state.homeZone = state.zones[0];
  }

  fullRender({ preserveInstant: prevInstant, centerScroll: true });
  focusActiveRulerColumn();
  announce(`Removed ${removedName}.`);
}

function cycleHighlightedSlots() {
  const pool = state.commonIndices.length > 0
    ? state.commonIndices
    : state.leastBadIndices;
  if (pool.length === 0) return;

  const next = pool.find((idx) => idx > state.selectedIndex) ?? pool[0];
  state.selectedIndex = next;
  updateSelectionUI({ moveFocus: true, scrollBehavior: "nearest" });
}

function handleGridClick(event) {
  const actionBtn = event.target.closest("button[data-action]");
  if (actionBtn) {
    const { action, zone } = actionBtn.dataset;
    if (action === "set-home") {
      handleSetHome(zone);
    } else if (action === "remove-city") {
      handleRemoveCity(zone);
    }
    return;
  }

  const colTarget = event.target.closest("[data-col]");
  if (colTarget) {
    const col = Number(colTarget.dataset.col);
    if (Number.isInteger(col) && col >= 0 && col < state.slots.length) {
      state.selectedIndex = col;
      updateSelectionUI({ moveFocus: true, scrollBehavior: "nearest" });
    }
  }
}

function handleGridKeydown(event) {
  if (event.ctrlKey || event.metaKey || event.altKey) return;

  const rulerBtn = event.target.closest(".ruler-cell");
  if (!rulerBtn) return;

  const lastIdx = state.slots.length - 1;
  if (lastIdx < 0) return;

  let nextIndex = null;

  switch (event.key) {
    case "ArrowLeft":
      nextIndex = Math.max(0, state.selectedIndex - (event.shiftKey ? 4 : 1));
      break;
    case "ArrowRight":
      nextIndex = Math.min(lastIdx, state.selectedIndex + (event.shiftKey ? 4 : 1));
      break;
    case "Home":
      nextIndex = 0;
      break;
    case "End":
      nextIndex = lastIdx;
      break;
    case "c":
    case "C":
      event.preventDefault();
      cycleHighlightedSlots();
      return;
    case "Enter":
    case " ":
      event.preventDefault();
      copySelectedTimes();
      return;
    default:
      return;
  }

  event.preventDefault();
  if (nextIndex !== state.selectedIndex) {
    state.selectedIndex = nextIndex;
    updateSelectionUI({ moveFocus: true, scrollBehavior: "nearest" });
  }
}

function handleGridPointerMove(event) {
  if (event.pointerType !== "mouse") return;
  const colTarget = event.target.closest("[data-col]");
  if (colTarget) {
    els.timelineGrid.style.setProperty("--hover-col", colTarget.dataset.col);
    els.timelineGrid.classList.add("has-hover");
  } else {
    els.timelineGrid.classList.remove("has-hover");
  }
}

function handleGridPointerLeave() {
  els.timelineGrid.classList.remove("has-hover");
}

function handleJumpToLeastBad() {
  if (state.commonIndices.length > 0 || state.slots.length === 0) return;
  state.selectedIndex = state.primaryLeastBadIndex;
  updateSelectionUI({ moveFocus: true, scrollBehavior: "center" });
}

// Wire up listeners and initialize
els.dateInput.addEventListener("change", handleDateChange);
els.addCityForm.addEventListener("submit", handleAddCity);
els.jumpLeastBadBtn.addEventListener("click", handleJumpToLeastBad);
els.copyTimesBtn.addEventListener("click", copySelectedTimes);

els.timelineGrid.addEventListener("click", handleGridClick);
els.timelineGrid.addEventListener("keydown", handleGridKeydown);
els.timelineGrid.addEventListener("pointermove", handleGridPointerMove);
els.timelineGrid.addEventListener("pointerleave", handleGridPointerLeave);

els.timelineScroll.addEventListener("scroll", updateScrollFades, { passive: true });
window.addEventListener("resize", updateScrollFades, { passive: true });

fullRender({ centerScroll: true });
