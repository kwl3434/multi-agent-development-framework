// Expected values are worked out by hand from each zone's published rules, never from src/time.js.
// All expected instants are UTC.
import nodeTest from 'node:test';
import assert from 'node:assert/strict';
import { offsetMinutes, localTime, toInstant, daySlots, overlap, dayShift } from '../src/time.js';

// The computer's own zone must not matter, so every case runs under several of them.
const SYSTEM_ZONES = { 'UTC': 0, 'America/Los_Angeles': 480, 'Asia/Seoul': -540 };

function withSystemZone(zone, fn) {
  const before = process.env.TZ;
  process.env.TZ = zone;
  try {
    return fn();
  } finally {
    if (before === undefined) delete process.env.TZ;
    else process.env.TZ = before;
  }
}

function test(name, fn) {
  for (const [zone, expected] of Object.entries(SYSTEM_ZONES)) {
    nodeTest(`${name} [system zone ${zone}]`, (t) => withSystemZone(zone, () => {
      if (new Date(2026, 0, 15).getTimezoneOffset() !== expected) {
        t.diagnostic(`TZ=${zone} had no effect; ran in the computer's own zone`);
      }
      fn();
    }));
  }
}

const at = (iso) => new Date(iso);
const iso = (dates) => dates.map((d) => d.toISOString());

// `count` ISO strings, `step` minutes apart, starting at `first`.
const series = (first, count, step = 30) =>
  Array.from({ length: count }, (_, i) => new Date(Date.parse(first) + i * step * 60000).toISOString());

// Checks every slot, plus a last slot that was worked out separately.
function checkSlots(actual, { first, last, count, step = 30 }) {
  assert.equal(actual.length, count);
  assert.deepEqual(iso(actual), series(first, count, step));
  assert.equal(actual.at(-1).getTime(), Date.parse(last));
}

function checkInstant(zone, date, hour, minute, expected) {
  const label = `${zone} ${date} ${hour}:${String(minute).padStart(2, '0')}`;
  const actual = toInstant(zone, date, hour, minute);
  assert.ok(actual instanceof Date, `${label} should return a Date`);
  assert.equal(actual.toISOString(), at(expected).toISOString(), label);
}

// Adding 0 turns -0 into 0, a difference that does not matter here.
const checkNumber = (actual, expected, label) => assert.equal(actual + 0, expected, label);

// ---------- offsetMinutes ----------

test('offsetMinutes: winter and summer offsets', () => {
  const winter = at('2026-01-15T12:00:00Z');
  const summer = at('2026-07-15T12:00:00Z');
  const cases = [
    ['UTC', 0, 0],
    ['Asia/Seoul', 540, 540],
    ['Asia/Kolkata', 330, 330],
    ['Asia/Kathmandu', 345, 345],
    ['Europe/London', 0, 60],
    ['America/New_York', -300, -240],
    ['America/Los_Angeles', -480, -420],
    ['Australia/Sydney', 660, 600],
    ['Australia/Lord_Howe', 660, 630],
    ['Pacific/Kiritimati', 840, 840],
    ['Pacific/Pago_Pago', -660, -660],
  ];
  for (const [zone, january, july] of cases) {
    checkNumber(offsetMinutes(zone, winter), january, `${zone} in January`);
    checkNumber(offsetMinutes(zone, summer), july, `${zone} in July`);
  }
});

test('offsetMinutes: seconds and milliseconds do not leak in', () => {
  const instant = at('2026-01-15T12:00:30.500Z');
  checkNumber(offsetMinutes('Asia/Kolkata', instant), 330);
  checkNumber(offsetMinutes('America/New_York', instant), -300);
});

test('offsetMinutes: changes exactly at the jump', () => {
  // New York: 02:00 EST (UTC-5) is 07:00Z. Back at 02:00 EDT (UTC-4), 06:00Z.
  checkNumber(offsetMinutes('America/New_York', at('2026-03-08T06:59:59.999Z')), -300);
  checkNumber(offsetMinutes('America/New_York', at('2026-03-08T07:00:00Z')), -240);
  checkNumber(offsetMinutes('America/New_York', at('2026-11-01T05:59:59.999Z')), -240);
  checkNumber(offsetMinutes('America/New_York', at('2026-11-01T06:00:00Z')), -300);
});

// ---------- localTime ----------

test('localTime: midnight is hour 0 of the new date', () => {
  assert.deepEqual(localTime('Asia/Seoul', at('2026-06-15T14:59:00Z')), { date: '2026-06-15', hour: 23, minute: 59 });
  assert.deepEqual(localTime('Asia/Seoul', at('2026-06-15T15:00:00Z')), { date: '2026-06-16', hour: 0, minute: 0 });
  assert.deepEqual(localTime('America/Los_Angeles', at('2026-01-15T08:00:00Z')), { date: '2026-01-15', hour: 0, minute: 0 });
});

test('localTime: noon, afternoon and 45-minute offsets', () => {
  assert.deepEqual(localTime('Asia/Seoul', at('2026-01-15T03:00:00Z')), { date: '2026-01-15', hour: 12, minute: 0 });
  assert.deepEqual(localTime('Asia/Kathmandu', at('2026-01-15T12:00:00Z')), { date: '2026-01-15', hour: 17, minute: 45 });
});

test('localTime: the date can differ from the UTC date, also across a year', () => {
  assert.deepEqual(localTime('Asia/Seoul', at('2026-01-14T15:30:00Z')), { date: '2026-01-15', hour: 0, minute: 30 });
  assert.deepEqual(localTime('Asia/Seoul', at('2025-12-31T16:00:00Z')), { date: '2026-01-01', hour: 1, minute: 0 });
  assert.deepEqual(localTime('America/Los_Angeles', at('2026-01-01T07:30:00Z')), { date: '2025-12-31', hour: 23, minute: 30 });
});

test('localTime: the clock jumps from 01:59 to 03:00 in New York', () => {
  assert.deepEqual(localTime('America/New_York', at('2026-03-08T06:59:00Z')), { date: '2026-03-08', hour: 1, minute: 59 });
  assert.deepEqual(localTime('America/New_York', at('2026-03-08T07:00:00Z')), { date: '2026-03-08', hour: 3, minute: 0 });
});

// ---------- toInstant ----------

test('toInstant: ordinary times', () => {
  checkInstant('Asia/Seoul', '2026-01-15', 9, 0, '2026-01-15T00:00:00Z');
  checkInstant('Asia/Kathmandu', '2026-01-15', 8, 15, '2026-01-15T02:30:00Z');
  checkInstant('America/New_York', '2026-07-15', 12, 0, '2026-07-15T16:00:00Z');
  checkInstant('Pacific/Kiritimati', '2026-01-15', 0, 0, '2026-01-14T10:00:00Z');
  checkInstant('Pacific/Pago_Pago', '2026-01-15', 23, 30, '2026-01-16T10:30:00Z');
});

test('toInstant: year end and leap day', () => {
  checkInstant('Asia/Seoul', '2026-01-01', 0, 0, '2025-12-31T15:00:00Z');
  checkInstant('America/Los_Angeles', '2025-12-31', 23, 30, '2026-01-01T07:30:00Z');
  checkInstant('Asia/Seoul', '2028-02-29', 0, 0, '2028-02-28T15:00:00Z');
  checkInstant('Asia/Seoul', '2028-03-01', 0, 0, '2028-02-29T15:00:00Z');
});

test('toInstant: a skipped time moves forward by the size of the jump', () => {
  // 02:30 becomes 03:30 EDT (UTC-4).
  checkInstant('America/New_York', '2026-03-08', 2, 30, '2026-03-08T07:30:00Z');
  // 01:30 becomes 02:30 BST (UTC+1).
  checkInstant('Europe/London', '2026-03-29', 1, 30, '2026-03-29T01:30:00Z');
  // 02:30 becomes 03:30 AEDT (UTC+11).
  checkInstant('Australia/Sydney', '2026-10-04', 2, 30, '2026-10-03T16:30:00Z');
  // Only a 30-minute jump: 02:15 becomes 02:45 (UTC+11).
  checkInstant('Australia/Lord_Howe', '2026-10-04', 2, 15, '2026-10-03T15:45:00Z');
  // Midnight itself is skipped: 00:00 becomes 01:00 (UTC-3).
  checkInstant('America/Santiago', '2026-09-06', 0, 0, '2026-09-06T04:00:00Z');
});

test('toInstant: times at the edges of a skipped hour', () => {
  checkInstant('America/New_York', '2026-03-08', 1, 59, '2026-03-08T06:59:00Z');
  checkInstant('America/New_York', '2026-03-08', 2, 0, '2026-03-08T07:00:00Z');
  checkInstant('America/New_York', '2026-03-08', 3, 0, '2026-03-08T07:00:00Z');
});

test('toInstant: a repeated time returns the first one', () => {
  // 01:30 EDT (UTC-4), not 01:30 EST.
  checkInstant('America/New_York', '2026-11-01', 1, 30, '2026-11-01T05:30:00Z');
  // 01:30 BST (UTC+1), not 01:30 GMT.
  checkInstant('Europe/London', '2026-10-25', 1, 30, '2026-10-25T00:30:00Z');
  // 02:30 AEDT (UTC+11), not 02:30 AEST.
  checkInstant('Australia/Sydney', '2026-04-05', 2, 30, '2026-04-04T15:30:00Z');
  // Only 01:30 to 02:00 repeats: 01:45 at UTC+11, not UTC+10:30.
  checkInstant('Australia/Lord_Howe', '2026-04-05', 1, 45, '2026-04-04T14:45:00Z');
  // Midnight itself repeats: 00:00 CDT (UTC-4), not 00:00 CST.
  checkInstant('America/Havana', '2026-11-01', 0, 0, '2026-11-01T04:00:00Z');
});

test('toInstant: times at the edges of a repeated hour', () => {
  checkInstant('America/New_York', '2026-11-01', 0, 30, '2026-11-01T04:30:00Z');
  checkInstant('America/New_York', '2026-11-01', 1, 0, '2026-11-01T05:00:00Z');
  checkInstant('America/New_York', '2026-11-01', 2, 0, '2026-11-01T07:00:00Z');
});

// ---------- daySlots ----------

test('daySlots: an ordinary day has 48 half-hour slots', () => {
  checkSlots(daySlots('Asia/Seoul', '2026-01-15'),
    { first: '2026-01-14T15:00:00Z', last: '2026-01-15T14:30:00Z', count: 48 });
  checkSlots(daySlots('Asia/Kathmandu', '2026-01-15'),
    { first: '2026-01-14T18:15:00Z', last: '2026-01-15T17:45:00Z', count: 48 });
});

test('daySlots: the last day of the year', () => {
  checkSlots(daySlots('America/Los_Angeles', '2025-12-31'),
    { first: '2025-12-31T08:00:00Z', last: '2026-01-01T07:30:00Z', count: 48 });
});

test('daySlots: step can be changed', () => {
  checkSlots(daySlots('Asia/Seoul', '2026-01-15', 15),
    { first: '2026-01-14T15:00:00Z', last: '2026-01-15T14:45:00Z', count: 96, step: 15 });
  checkSlots(daySlots('America/New_York', '2026-03-08', 60),
    { first: '2026-03-08T05:00:00Z', last: '2026-03-09T03:00:00Z', count: 23, step: 60 });
});

test('daySlots: 23-hour and 25-hour days', () => {
  checkSlots(daySlots('America/New_York', '2026-03-08'),
    { first: '2026-03-08T05:00:00Z', last: '2026-03-09T03:30:00Z', count: 46 });
  checkSlots(daySlots('America/New_York', '2026-11-01'),
    { first: '2026-11-01T04:00:00Z', last: '2026-11-02T04:30:00Z', count: 50 });
});

test('daySlots: Santiago, where the change happens at midnight', () => {
  // Spring: 00:00 is skipped, so the day starts at 01:00 (UTC-3).
  checkSlots(daySlots('America/Santiago', '2026-09-06'),
    { first: '2026-09-06T04:00:00Z', last: '2026-09-07T02:30:00Z', count: 46 });
  // Autumn: at the end of April 4 the clock returns to 23:00, so that day has 25 hours.
  checkSlots(daySlots('America/Santiago', '2026-04-04'),
    { first: '2026-04-04T03:00:00Z', last: '2026-04-05T03:30:00Z', count: 50 });
});

test('daySlots: Havana, where midnight happens twice', () => {
  checkSlots(daySlots('America/Havana', '2026-11-01'),
    { first: '2026-11-01T04:00:00Z', last: '2026-11-02T04:30:00Z', count: 50 });
  // The day before ends at the first of the two midnights.
  checkSlots(daySlots('America/Havana', '2026-10-31'),
    { first: '2026-10-31T04:00:00Z', last: '2026-11-01T03:30:00Z', count: 48 });
});

test('daySlots: Lord Howe, where the change is 30 minutes', () => {
  checkSlots(daySlots('Australia/Lord_Howe', '2026-10-04'),
    { first: '2026-10-03T13:30:00Z', last: '2026-10-04T12:30:00Z', count: 47 });
  checkSlots(daySlots('Australia/Lord_Howe', '2026-04-05'),
    { first: '2026-04-04T13:00:00Z', last: '2026-04-05T13:00:00Z', count: 49 });
});

// ---------- overlap ----------

test('overlap: one zone gives 08:00 up to but not including 22:00', () => {
  checkSlots(overlap(['Asia/Seoul'], 'Asia/Seoul', '2026-01-15'),
    { first: '2026-01-14T23:00:00Z', last: '2026-01-15T12:30:00Z', count: 28 });
});

test('overlap: Seoul and London share 17:00 to 22:00 Seoul time', () => {
  const zones = ['Asia/Seoul', 'Europe/London'];
  checkSlots(overlap(zones, 'Asia/Seoul', '2026-01-15'),
    { first: '2026-01-15T08:00:00Z', last: '2026-01-15T12:30:00Z', count: 10 });
});

test('overlap: from, to and step can be changed', () => {
  const zones = ['Asia/Seoul', 'Europe/London'];
  // 9 to 19 is 00:00Z-10:00Z in Seoul and 09:00Z-19:00Z in London.
  checkSlots(overlap(zones, 'Asia/Seoul', '2026-01-15', 9, 19),
    { first: '2026-01-15T09:00:00Z', last: '2026-01-15T09:30:00Z', count: 2 });
  // 9 to 18 only touches at 09:00Z, which is already 18:00 in Seoul.
  assert.deepEqual(overlap(zones, 'Asia/Seoul', '2026-01-15', 9, 18), []);
  checkSlots(overlap(zones, 'Asia/Seoul', '2026-01-15', 8, 22, 60),
    { first: '2026-01-15T08:00:00Z', last: '2026-01-15T12:00:00Z', count: 5, step: 60 });
  // 0 to 24 is the whole day.
  checkSlots(overlap(zones, 'Asia/Seoul', '2026-01-15', 0, 24),
    { first: '2026-01-14T15:00:00Z', last: '2026-01-15T14:30:00Z', count: 48 });
});

test('overlap: 45-minute offsets are not rounded', () => {
  // The first slot is 08:15 in Kathmandu; the last is 21:30 in Seoul.
  checkSlots(overlap(['Asia/Seoul', 'Asia/Kathmandu'], 'Asia/Seoul', '2026-01-15'),
    { first: '2026-01-15T02:30:00Z', last: '2026-01-15T12:30:00Z', count: 21 });
});

test('overlap: the common time can be in two separate parts', () => {
  // Sao Paulo (UTC-3) is awake 11:00Z-01:00Z; Seoul 23:00Z-13:00Z.
  assert.deepEqual(iso(overlap(['Asia/Seoul', 'America/Sao_Paulo'], 'Asia/Seoul', '2026-01-15')), [
    ...series('2026-01-14T23:00:00Z', 4),
    ...series('2026-01-15T11:00:00Z', 4),
  ]);
});

test('overlap: Seoul, London and San Francisco have no common time', () => {
  const zones = ['Asia/Seoul', 'Europe/London', 'America/Los_Angeles'];
  assert.deepEqual(overlap(zones, 'Asia/Seoul', '2026-01-15'), []);
  assert.deepEqual(overlap(zones, 'Asia/Seoul', '2026-07-15'), []);
});

test('overlap: uses the clock, not the slot number, on clock-change days', () => {
  // 08:00 EDT (UTC-4) to 22:00 EDT.
  checkSlots(overlap(['America/New_York'], 'America/New_York', '2026-03-08'),
    { first: '2026-03-08T12:00:00Z', last: '2026-03-09T01:30:00Z', count: 28 });
  // 08:00 EST (UTC-5) to 22:00 EST.
  checkSlots(overlap(['America/New_York'], 'America/New_York', '2026-11-01'),
    { first: '2026-11-01T13:00:00Z', last: '2026-11-02T02:30:00Z', count: 28 });
});

// ---------- dayShift ----------

test('dayShift: same day, day before and day after', () => {
  // Seoul is at 21:00 on Jan 15, Los Angeles at 04:00 on Jan 15.
  checkNumber(dayShift('America/Los_Angeles', 'Asia/Seoul', at('2026-01-15T12:00:00Z')), 0);
  // Seoul is at 09:00 on Jan 15, Los Angeles at 16:00 on Jan 14.
  checkNumber(dayShift('America/Los_Angeles', 'Asia/Seoul', at('2026-01-15T00:00:00Z')), -1);
  checkNumber(dayShift('Asia/Seoul', 'America/Los_Angeles', at('2026-01-15T00:00:00Z')), 1);
  checkNumber(dayShift('Asia/Seoul', 'Asia/Seoul', at('2026-01-15T00:00:00Z')), 0);
});

test('dayShift: across the end of a month or year', () => {
  // Seoul is at 01:00 on Jan 1, Los Angeles at 08:00 on Dec 31.
  const newYear = at('2025-12-31T16:00:00Z');
  checkNumber(dayShift('America/Los_Angeles', 'Asia/Seoul', newYear), -1);
  checkNumber(dayShift('Asia/Seoul', 'America/Los_Angeles', newYear), 1);
  // Seoul is at 01:00 on Mar 1, London at 16:00 on Feb 28.
  const marchFirst = at('2026-02-28T16:00:00Z');
  checkNumber(dayShift('Europe/London', 'Asia/Seoul', marchFirst), -1);
  checkNumber(dayShift('Asia/Seoul', 'Europe/London', marchFirst), 1);
});

test('dayShift: changes exactly at local midnight', () => {
  // Seoul reaches Jan 16 at 15:00Z while London is still on Jan 15.
  checkNumber(dayShift('Asia/Seoul', 'Europe/London', at('2026-01-15T14:59:00Z')), 0);
  checkNumber(dayShift('Asia/Seoul', 'Europe/London', at('2026-01-15T15:00:00Z')), 1);
});
