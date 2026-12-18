import { localTime, offsetMinutes, daySlots, overlap, dayShift } from './time.js';

const MINUTE = 60_000;
const FROM = 8;
const TO = 22;
const HALF_HOUR = 30;
const QUARTER_HOUR = 15;
const JUMP = 180; // Page Up / Page Down: minutes

const CITIES = [
  ['Auckland', 'Pacific/Auckland'],
  ['Bangkok', 'Asia/Bangkok'],
  ['Beijing', 'Asia/Shanghai'],
  ['Berlin', 'Europe/Berlin'],
  ['Cairo', 'Africa/Cairo'],
  ['Chicago', 'America/Chicago'],
  ['Denver', 'America/Denver'],
  ['Dubai', 'Asia/Dubai'],
  ['Honolulu', 'Pacific/Honolulu'],
  ['Istanbul', 'Europe/Istanbul'],
  ['Jakarta', 'Asia/Jakarta'],
  ['Johannesburg', 'Africa/Johannesburg'],
  ['Kathmandu', 'Asia/Kathmandu'],
  ['Kolkata', 'Asia/Kolkata'],
  ['Lagos', 'Africa/Lagos'],
  ['London', 'Europe/London'],
  ['Madrid', 'Europe/Madrid'],
  ['Mexico City', 'America/Mexico_City'],
  ['Nairobi', 'Africa/Nairobi'],
  ['New York', 'America/New_York'],
  ['Paris', 'Europe/Paris'],
  ['San Francisco', 'America/Los_Angeles'],
  ['Santiago', 'America/Santiago'],
  ['São Paulo', 'America/Sao_Paulo'],
  ['Seoul', 'Asia/Seoul'],
  ['Singapore', 'Asia/Singapore'],
  ['Sydney', 'Australia/Sydney'],
  ['Tokyo', 'Asia/Tokyo'],
  ['Toronto', 'America/Toronto'],
].map(([name, zone]) => ({ name, zone }));

const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const byId = id => document.getElementById(id);
const dateInput = byId('date-input');
const citySelect = byId('city-select');
const addButton = byId('add-city-btn');
const copyButton = byId('copy-btn');
const scroller = byId('chart-scroll');
const canvas = byId('chart-canvas');
const slider = byId('slider');
const hoverLine = byId('hover-line');
const cursorTab = byId('cursor-tab');
const live = byId('live');

// The first city is always the home city.
let cities = ['Seoul', 'London', 'San Francisco'].map(name => CITIES.find(c => c.name === name));
let date = localTime(cities[0].zone, new Date()).date;
let step = HALF_HOUR; // minutes per column, for showing, choosing and copying alike
let slots = [];
let commonRuns = [];  // common columns; start and length are slot indexes
let closest = -1;     // only set when there is no common column
let chosen = 0;
let pickedByUser = false;

// ---------- Text helpers ----------

const pad = number => String(number).padStart(2, '0');
const clock = ({ hour, minute }) => `${pad(hour)}:${pad(minute)}`;

// "UTC+5:45"
function offsetText(zone, instant) {
  const offset = offsetMinutes(zone, instant);
  const size = Math.abs(offset);
  const minutes = size % 60 ? `:${pad(size % 60)}` : '';
  return `UTC${offset < 0 ? '-' : '+'}${Math.floor(size / 60)}${minutes}`;
}

// True when the clock shows this time twice because it is set back.
function isRepeated(zone, instant) {
  const offsetAt = minutes => offsetMinutes(zone, new Date(Number(instant) + minutes * MINUTE));
  const setBack = offsetAt(-180) - offsetAt(180);
  return setBack > 0 && [-setBack, setBack].some(m => offsetAt(m) + m === offsetAt(0));
}

// The local time, with its UTC offset only where the time alone is ambiguous.
function clearClock(zone, instant) {
  const time = clock(localTime(zone, instant));
  return isRepeated(zone, instant) ? `${time} ${offsetText(zone, instant)}` : time;
}

function dateParts(text) {
  const [year, month, day] = text.split('-').map(Number);
  const weekday = WEEKDAYS[new Date(`${text}T00:00:00Z`).getUTCDay()];
  return { year, month: MONTHS[month - 1], day, weekday };
}

function shortDate(text) {
  const { weekday, day, month } = dateParts(text);
  return `${weekday} ${day} ${month}`;
}

function shiftText(zone, instant) {
  const shift = dayShift(zone, cities[0].zone, instant);
  return shift === 0 ? '' : `${shift > 0 ? '+' : '-'}1 day`;
}

function joinWords(items) {
  return items.length < 2 ? items.join('') : `${items.slice(0, -1).join(', ')} and ${items.at(-1)}`;
}

// ---------- Choosing times ----------

const isAwake = ({ hour }) => hour >= FROM && hour < TO;

// Minutes between this start and the nearest start that counts as awake.
function minutesOutside(local) {
  if (isAwake(local)) return 0;
  const minutes = local.hour * 60 + local.minute;
  const tooEarly = (FROM * 60 - minutes + 1440) % 1440;
  const tooLate = (minutes - (TO * 60 - step) + 1440) % 1440;
  return Math.min(tooEarly, tooLate);
}

// Least bad: least total time outside awake hours, then the fewest cities affected.
function findClosest() {
  let best = { index: 0, total: Infinity, count: Infinity };
  slots.forEach((instant, index) => {
    const outside = cities.map(c => minutesOutside(localTime(c.zone, instant))).filter(Boolean);
    const total = outside.reduce((sum, value) => sum + value, 0);
    if (total < best.total || (total === best.total && outside.length < best.count)) {
      best = { index, total, count: outside.length };
    }
  });
  return best.index;
}

function groupRuns(values) {
  const runs = [];
  values.forEach((value, index) => {
    const last = runs.at(-1);
    if (last && last.value === value) last.length += 1;
    else runs.push({ value, start: index, length: 1 });
  });
  return runs;
}

// Half-hour columns, unless some city's clock is a quarter hour off them, as
// with Kathmandu. Its waking hours would then start or end inside a column.
function findStep() {
  const fits = daySlots(cities[0].zone, date, HALF_HOUR).every(instant =>
    cities.every(c => localTime(c.zone, instant).minute % HALF_HOUR === 0));
  return fits ? HALF_HOUR : QUARTER_HOUR;
}

function findCommon() {
  const common = new Set(
    overlap(cities.map(c => c.zone), cities[0].zone, date, FROM, TO, step).map(Number),
  );
  return groupRuns(slots.map(s => common.has(Number(s))))
    .filter(run => run.value)
    .map(({ start, length }) => ({
      start,
      length,
      from: slots[start],
      to: new Date(Number(slots[start]) + length * step * MINUTE),
    }));
}

function recalculate() {
  const previous = slots[chosen]?.getTime();
  step = findStep();
  slots = daySlots(cities[0].zone, date, step);
  commonRuns = findCommon();
  closest = commonRuns.length ? -1 : findClosest();

  // Keep a moment the user picked while it is still on the chart.
  const kept = pickedByUser ? slots.findIndex(s => Number(s) === previous) : -1;
  pickedByUser = kept >= 0;
  chosen = pickedByUser ? kept : commonRuns[0]?.start ?? closest;
}

const isCommon = index =>
  commonRuns.some(run => index >= run.start && index < run.start + run.length);

// ---------- Drawing ----------

function make(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function place(node, index, length) {
  node.style.setProperty('--i', index);
  if (length !== undefined) node.style.setProperty('--len', length);
  return node;
}

// True in the last minutes of the day, where a label must open to the left.
const isNearEnd = (index, minutes) => index >= slots.length - minutes / step;

function drawTrack(city) {
  const track = make('div', 'track');
  track.setAttribute('aria-hidden', 'true');
  const locals = slots.map(instant => localTime(city.zone, instant));
  const kinds = locals.map((local, i) =>
    isCommon(i) ? 'common' : isAwake(local) ? 'awake' : 'night');

  // The common hours are one band behind all rows, drawn by drawBands().
  for (const run of groupRuns(kinds)) {
    if (run.value !== 'common') {
      track.append(place(make('div', `seg seg-${run.value}`), run.start, run.length));
    }
  }

  locals.forEach((local, i) => {
    const before = locals[i - 1];
    // The minutes drop at every new hour, including an hour that repeats.
    const startsHour = local.minute < (before ? before.minute : step);
    if (startsHour && kinds[i] !== 'night') {
      track.append(place(make('div', `tick tick-${kinds[i]}`), i));
    }
    if (startsHour && local.hour % 3 === 0) {
      track.append(place(make('span', `numeral numeral-${kinds[i]}`, local.hour), i));
    }
    if (before && before.date !== local.date) {
      const { weekday, day } = dateParts(local.date);
      const mark = place(make('div', 'midnight'), i);
      mark.classList.toggle('at-end', isNearEnd(i, 60));
      mark.append(make('span', '', `${weekday} ${day}`));
      track.append(mark);
    }
  });
  return track;
}

function textButton(label, city, action) {
  const button = make('button', 'text-btn', label);
  button.type = 'button';
  button.setAttribute('aria-label', `${label}: ${city.name}`);
  button.dataset.action = action;
  button.dataset.city = city.name;
  return button;
}

function drawRow(city, index) {
  const row = make('li', 'row');
  const label = make('div', 'row-label');
  const name = make('div', 'row-name');
  name.append(
    make('span', 'row-city', city.name),
    make('span', 'row-date', shortDate(localTime(city.zone, slots[0]).date)),
  );
  const actions = make('div', 'row-actions');
  actions.append(index === 0 ? make('span', 'tag', 'Home') : textButton('Make home', city, 'home'));
  if (cities.length > 1) actions.append(textButton('Remove', city, 'remove'));
  label.append(name, actions);
  row.append(label, drawTrack(city));
  return row;
}

function drawBand(className, text, start, length) {
  const band = place(make('div', `band ${className}`), start, length);
  band.classList.toggle('at-end', isNearEnd(start, 90));
  band.append(make('span', 'band-label', text));
  return band;
}

function drawBands() {
  const bands = commonRuns.map(run => drawBand('', 'All awake', run.start, run.length));
  if (closest >= 0) bands.push(drawBand('band-closest', 'Closest', closest, 1));
  byId('bands').replaceChildren(...bands);
}

function drawCityOptions() {
  const selected = citySelect.value;
  const available = CITIES.filter(c => !cities.includes(c));
  citySelect.replaceChildren(...available.map(c => new Option(c.name, c.name)));
  if (available.some(c => c.name === selected)) citySelect.value = selected;
  if (!available.length) citySelect.append(new Option('All cities added', ''));
  citySelect.disabled = addButton.disabled = !available.length;
}

// "London is up late at 23:00"
function describeNight(instant) {
  return joinWords(cities.flatMap(city => {
    const local = localTime(city.zone, instant);
    if (isAwake(local)) return [];
    const state = local.hour >= TO || local.hour < 1 ? 'up late' : local.hour >= 5 ? 'up early' : 'asleep';
    return `${city.name} is ${state} at ${clearClock(city.zone, instant)}`;
  }));
}

function statusText() {
  const home = cities[0];
  const homeClock = instant => clearClock(home.zone, instant);
  const night = describeNight(slots[chosen]);
  const ranges = joinWords(commonRuns.map(({ from, to }) => `${homeClock(from)}–${homeClock(to)}`));

  if (closest >= 0) {
    const detail = chosen === closest
      ? `Closest: ${night}.`
      : `Chosen: ${night}. The closest time is ${homeClock(slots[closest])} in ${home.name}.`;
    return { heading: 'No time when everyone is awake', detail };
  }
  return isCommon(chosen)
    ? { heading: 'Everyone is awake', detail: `Common hours: ${ranges}, ${home.name} time.` }
    : { heading: 'Not everyone is awake', detail: `${night}. Common hours: ${ranges}, ${home.name} time.` };
}

function drawAnswer() {
  const instant = slots[chosen];
  const { heading, detail } = statusText();
  byId('answer-heading').textContent = heading;
  byId('answer-detail').textContent = detail;

  byId('answer-list').replaceChildren(...cities.map(city => {
    const local = localTime(city.zone, instant);
    const shift = shiftText(city.zone, instant);
    const row = make('li', 'answer-row');
    const when = make('span', 'answer-when');
    when.append(
      make('span', '', shortDate(local.date)),
      make('span', 'answer-offset', offsetText(city.zone, instant)),
    );
    if (shift) when.append(make('span', 'tag', shift));
    if (!isAwake(local)) when.append(make('span', 'tag', 'Night'));
    row.append(
      make('span', 'answer-city', city.name),
      make('span', 'answer-time', clock(local)),
      when,
    );
    return row;
  }));
  resetCopyButton();
}

function drawChoice() {
  const instant = slots[chosen];
  slider.style.setProperty('--at', chosen);
  cursorTab.textContent = clearClock(cities[0].zone, instant);
  cursorTab.classList.toggle('at-start', chosen < HALF_HOUR / step);
  cursorTab.classList.toggle('at-end', isNearEnd(chosen, 60));

  const times = cities.map(city => {
    const local = localTime(city.zone, instant);
    const shift = shiftText(city.zone, instant);
    const time = clearClock(city.zone, instant);
    return `${city.name} ${time} ${shortDate(local.date)}${shift && `, ${shift}`}`;
  });
  const note = isCommon(chosen) ? 'All awake. ' : chosen === closest ? 'Closest. ' : '';
  slider.setAttribute('aria-valuemax', slots.length - 1);
  slider.setAttribute('aria-valuenow', chosen);
  slider.setAttribute('aria-valuetext', note + times.join('; '));
  drawAnswer();
}

// Moves only the chart's own scroll position, never the page.
function centreChoice() {
  const slotWidth = slider.offsetWidth / slots.length;
  const visible = scroller.clientWidth - slider.offsetLeft;
  scroller.scrollLeft = (chosen + 0.5) * slotWidth - visible / 2;
}

function refresh() {
  recalculate();
  // Left alone when unchanged, so typing a date is not interrupted.
  if (dateInput.value !== date) dateInput.value = date;
  canvas.style.setProperty('--n', slots.length);
  canvas.classList.toggle('quarter-hours', step === QUARTER_HOUR);
  hoverLine.hidden = true;
  byId('chart-corner').textContent = `${cities[0].name} time`;
  byId('rows').replaceChildren(...cities.map(drawRow));
  drawBands();
  drawCityOptions();
  drawChoice();
  centreChoice();
}

function announce(text) {
  const { heading, detail } = statusText();
  live.textContent = `${text} ${heading}. ${detail}`;
}

// ---------- Actions ----------

function choose(index) {
  const next = Math.max(0, Math.min(slots.length - 1, index));
  pickedByUser = true;
  if (next === chosen) return;
  chosen = next;
  drawChoice();
}

dateInput.addEventListener('change', () => {
  // Browsers also report half-typed years; wait for a usable date.
  if (!dateInput.value || !dateInput.validity.valid || dateInput.value === date) return;
  date = dateInput.value;
  pickedByUser = false;
  refresh();
  announce(`Date changed to ${shortDate(date)}.`);
});

dateInput.addEventListener('blur', () => {
  if (dateInput.value !== date) dateInput.value = date;
});

addButton.addEventListener('click', () => {
  const city = CITIES.find(c => c.name === citySelect.value);
  if (!city || cities.includes(city)) return;
  cities = [...cities, city];
  refresh();
  if (addButton.disabled) slider.focus({ preventScroll: true });
  announce(`${city.name} added.`);
});

byId('rows').addEventListener('click', event => {
  const button = event.target.closest('button[data-action]');
  if (!button) return;
  const index = cities.findIndex(c => c.name === button.dataset.city);
  const city = cities[index];
  const others = cities.filter(c => c !== city);
  const makingHome = button.dataset.action === 'home';
  if (!makingHome && !others.length) return;

  cities = makingHome ? [city, ...others] : others;
  refresh();

  // The clicked button was redrawn, so put the focus somewhere nearby.
  const row = byId('rows').children[makingHome ? 0 : Math.min(index, cities.length - 1)];
  (row.querySelector('[data-action="remove"]') ?? slider).focus({ preventScroll: true });
  announce(makingHome ? `${city.name} is now home.` : `${city.name} removed.`);
});

slider.addEventListener('keydown', event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const targets = {
    ArrowLeft: chosen - 1,
    ArrowDown: chosen - 1,
    ArrowRight: chosen + 1,
    ArrowUp: chosen + 1,
    PageDown: chosen - JUMP / step,
    PageUp: chosen + JUMP / step,
    Home: 0,
    End: slots.length - 1,
  };
  if (!(event.key in targets)) return;
  event.preventDefault();
  choose(targets[event.key]);
  centreChoice();
});

// ---------- Pointer: mouse drags scrub, touch drags scroll, taps choose ----------

let scrubbing = false;

function slotAt(event) {
  const box = slider.getBoundingClientRect();
  const index = Math.floor((event.clientX - box.left) / box.width * slots.length);
  return Math.max(0, Math.min(slots.length - 1, index));
}

slider.addEventListener('pointerdown', event => {
  if (event.pointerType === 'touch' || event.button !== 0) return;
  scrubbing = true;
  slider.setPointerCapture(event.pointerId);
  choose(slotAt(event));
});

slider.addEventListener('pointermove', event => {
  if (event.pointerType === 'touch') return;
  const index = slotAt(event);
  hoverLine.hidden = scrubbing;
  place(hoverLine, index);
  if (scrubbing) choose(index);
});

slider.addEventListener('lostpointercapture', () => { scrubbing = false; });
slider.addEventListener('pointerleave', () => { hoverLine.hidden = true; });

// A touch that scrolled the chart never becomes a click.
slider.addEventListener('click', event => choose(slotAt(event)));

slider.addEventListener('focus', () => {
  if (!scrubbing && slider.matches(':focus-visible')) centreChoice();
});

// ---------- Copy ----------

let copyTimer;

function resetCopyButton() {
  clearTimeout(copyTimer);
  copyButton.textContent = 'Copy times';
}

function copyText() {
  const instant = slots[chosen];
  return cities.map(city => {
    const local = localTime(city.zone, instant);
    const shift = shiftText(city.zone, instant);
    const day = `${shortDate(local.date)} ${dateParts(local.date).year}`;
    const time = `${clock(local)} (${offsetText(city.zone, instant)})`;
    return `${city.name}: ${time}, ${day}${shift && ` (${shift})`}`;
  }).join('\n');
}

// Used where the clipboard API is missing or blocked, such as plain http.
function copyWithSelection(text) {
  const area = make('textarea', 'sr-only');
  area.value = text;
  area.readOnly = true;
  document.body.append(area);
  area.select();
  let copied = false;
  try {
    copied = document.execCommand('copy');
  } catch {
    copied = false;
  }
  area.remove();
  copyButton.focus({ preventScroll: true });
  return copied;
}

copyButton.addEventListener('click', async () => {
  const text = copyText();
  let copied;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch {
    copied = copyWithSelection(text);
  }
  clearTimeout(copyTimer);
  copyButton.textContent = copied ? 'Copied' : 'Copy failed';
  live.textContent = '';
  // A separate step, so copying twice is announced twice.
  requestAnimationFrame(() => {
    live.textContent = copied ? 'Times copied.' : 'The times could not be copied.';
  });
  copyTimer = setTimeout(resetCopyButton, 2000);
});

refresh();
