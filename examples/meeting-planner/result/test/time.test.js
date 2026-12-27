// Tests for src/time.js, written from SPEC.md.
//
// Every expected value was worked out by hand from the zone rules below, never copied from program output.
//   New York       -5 h, summer -4 h. 2026: 03-08 02:00 -> 03:00 (07:00Z), 11-01 02:00 -> 01:00 (06:00Z)
//   Los Angeles    -8 h, summer -7 h. Same dates as New York
//   London          0 h, summer +1 h. 2026: 03-29 01:00 -> 02:00 (01:00Z), 10-25 02:00 -> 01:00 (01:00Z)
//   Sydney        +10 h, summer +11 h. 2026: 04-05 03:00 -> 02:00 (04-04 16:00Z), 10-04 02:00 -> 03:00 (10-03 16:00Z)
//   Lord Howe     +10:30, summer +11. 2026: 04-05 02:00 -> 01:30 (04-04 15:00Z), 10-04 02:00 -> 02:30 (10-03 15:30Z)
//   Santiago       -4 h, summer -3 h. 2026: 04-04 24:00 -> 23:00 (04-05 03:00Z), 09-06 00:00 -> 01:00 (04:00Z)
//   St Johns       -3:30 in winter, the only season used here
//   No clock changes: Seoul +9, Kolkata +5:30, Kathmandu +5:45, Kiritimati +14, Pago Pago -11
import { strict as assert } from "node:assert";
import { test } from "node:test";

import { dayShift, daySlots, localTime, offsetMinutes, overlap, toInstant } from "../src/time.js";

const at = (text) => new Date(text);

function assertInstant(actual, expected, label) {
  assert.ok(actual instanceof Date, `${label}: expected a Date, got ${actual}`);
  assert.equal(actual.toISOString(), at(expected).toISOString(), label);
}

// Strict equality separates 0 from -0, a difference the spec does not care about. Adding 0 removes it.
function assertNumber(actual, expected, label) {
  assert.equal(typeof actual, "number", label);
  assert.equal(actual + 0, expected, label);
}

// Checks an unbroken run of slots.
function assertRun(slots, { count, first, last, step = 30 }, label) {
  assert.ok(Array.isArray(slots), `${label}: expected an array`);
  assert.equal(slots.length, count, `${label}: number of slots`);
  assertInstant(slots[0], first, `${label}: first slot`);
  assertInstant(slots.at(-1), last, `${label}: last slot`);
  for (let i = 1; i < slots.length; i += 1) {
    assert.equal(slots[i] - slots[i - 1], step * 60_000, `${label}: gap before slot ${i}`);
  }
}

// ---------------------------------------------------------------- offsetMinutes

test("offsetMinutes: minutes east of UTC, negative in the west", () => {
  const cases = [
    ["UTC", "2026-01-15T12:00Z", 0],
    ["Asia/Seoul", "2026-01-15T12:00Z", 540],
    ["Asia/Kolkata", "2026-01-15T12:00Z", 330],
    ["Asia/Kathmandu", "2026-01-15T12:00Z", 345],
    ["Pacific/Kiritimati", "2026-01-15T12:00Z", 840],
    ["Pacific/Pago_Pago", "2026-01-15T12:00Z", -660],
    ["America/St_Johns", "2026-01-15T12:00Z", -210],
  ];
  for (const [zone, instant, expected] of cases) {
    assertNumber(offsetMinutes(zone, at(instant)), expected, `${zone} at ${instant}`);
  }
});

test("offsetMinutes: follows daylight saving in both hemispheres", () => {
  const cases = [
    ["America/New_York", "2026-01-15T12:00Z", -300],
    ["America/New_York", "2026-07-15T12:00Z", -240],
    ["Europe/London", "2026-01-15T12:00Z", 0],
    ["Europe/London", "2026-07-15T12:00Z", 60],
    ["Australia/Sydney", "2026-01-15T12:00Z", 660],
    ["Australia/Sydney", "2026-07-15T12:00Z", 600],
    ["Australia/Lord_Howe", "2026-01-15T12:00Z", 660],
    ["Australia/Lord_Howe", "2026-07-15T12:00Z", 630],
  ];
  for (const [zone, instant, expected] of cases) {
    assertNumber(offsetMinutes(zone, at(instant)), expected, `${zone} at ${instant}`);
  }
});

test("offsetMinutes: changes at the exact moment of the clock change", () => {
  const cases = [
    ["2026-03-08T06:59:59.999Z", -300],
    ["2026-03-08T07:00:00.000Z", -240],
    ["2026-11-01T05:59:59.999Z", -240],
    ["2026-11-01T06:00:00.000Z", -300],
  ];
  for (const [instant, expected] of cases) {
    assertNumber(offsetMinutes("America/New_York", at(instant)), expected, instant);
  }
});

test("offsetMinutes: seconds and milliseconds do not leak into the result", () => {
  const instant = "2026-01-15T12:00:45.500Z";
  assertNumber(offsetMinutes("Asia/Kathmandu", at(instant)), 345, "Kathmandu");
  assertNumber(offsetMinutes("America/St_Johns", at(instant)), -210, "St Johns");
  assertNumber(offsetMinutes("UTC", at(instant)), 0, "UTC");
});

// -------------------------------------------------------------------- localTime

test("localTime: midnight is hour 0 of the new day, never 24", () => {
  // 15:00Z + 9:00 = 24:00, 18:30Z + 5:30 = 24:00, 05:00Z - 5:00 = 00:00
  const cases = [
    ["Asia/Seoul", "2026-01-14T15:00Z", "2026-01-15"],
    ["Asia/Kolkata", "2026-01-15T18:30Z", "2026-01-16"],
    ["America/New_York", "2026-01-15T05:00Z", "2026-01-15"],
    ["UTC", "2026-01-15T00:00Z", "2026-01-15"],
  ];
  for (const [zone, instant, date] of cases) {
    assert.deepEqual(localTime(zone, at(instant)), { date, hour: 0, minute: 0 }, zone);
  }
});

test("localTime: date, 24-hour clock and minutes in the zone", () => {
  const cases = [
    ["Asia/Seoul", "2026-01-15T03:00Z", { date: "2026-01-15", hour: 12, minute: 0 }],
    ["Asia/Kathmandu", "2026-01-15T12:00Z", { date: "2026-01-15", hour: 17, minute: 45 }],
    ["America/Los_Angeles", "2026-01-15T00:00Z", { date: "2026-01-14", hour: 16, minute: 0 }],
    // One-digit months and days keep their leading zero.
    ["Asia/Seoul", "2026-03-05T00:05Z", { date: "2026-03-05", hour: 9, minute: 5 }],
    // Year end, in both directions.
    ["Asia/Seoul", "2026-12-31T15:30Z", { date: "2027-01-01", hour: 0, minute: 30 }],
    ["America/Los_Angeles", "2027-01-01T07:59Z", { date: "2026-12-31", hour: 23, minute: 59 }],
    // The two ends of the world: 10:30Z + 14 h and 10:30Z - 11 h.
    ["Pacific/Kiritimati", "2026-01-15T10:30Z", { date: "2026-01-16", hour: 0, minute: 30 }],
    ["Pacific/Pago_Pago", "2026-01-15T10:30Z", { date: "2026-01-14", hour: 23, minute: 30 }],
  ];
  for (const [zone, instant, expected] of cases) {
    assert.deepEqual(localTime(zone, at(instant)), expected, `${zone} at ${instant}`);
  }
});

test("localTime: seconds never round the minute up", () => {
  assert.deepEqual(localTime("Asia/Seoul", at("2026-01-15T14:59:59.999Z")), {
    date: "2026-01-15",
    hour: 23,
    minute: 59,
  });
});

test("localTime: jumps and repeats with the clock", () => {
  const cases = [
    ["2026-03-08T06:59Z", { date: "2026-03-08", hour: 1, minute: 59 }],
    ["2026-03-08T07:00Z", { date: "2026-03-08", hour: 3, minute: 0 }],
    ["2026-11-01T05:30Z", { date: "2026-11-01", hour: 1, minute: 30 }],
    ["2026-11-01T06:30Z", { date: "2026-11-01", hour: 1, minute: 30 }],
  ];
  for (const [instant, expected] of cases) {
    assert.deepEqual(localTime("America/New_York", at(instant)), expected, instant);
  }
});

// -------------------------------------------------------------------- toInstant

function checkToInstant(cases) {
  for (const [zone, date, hour, minute, expected] of cases) {
    const label = `${zone} ${date} ${hour}:${String(minute).padStart(2, "0")}`;
    assertInstant(toInstant(zone, date, hour, minute), expected, label);
  }
}

test("toInstant: ordinary times, including a different UTC date", () => {
  checkToInstant([
    ["UTC", "2026-01-15", 12, 0, "2026-01-15T12:00Z"],
    ["Asia/Seoul", "2026-01-15", 0, 0, "2026-01-14T15:00Z"],
    ["Asia/Seoul", "2026-01-01", 8, 0, "2025-12-31T23:00Z"],
    ["Asia/Kolkata", "2026-01-15", 9, 15, "2026-01-15T03:45Z"],
    ["Asia/Kathmandu", "2026-01-15", 8, 0, "2026-01-15T02:15Z"],
    ["America/Los_Angeles", "2026-12-31", 20, 0, "2027-01-01T04:00Z"],
    ["America/New_York", "2026-07-15", 8, 0, "2026-07-15T12:00Z"],
    ["Pacific/Kiritimati", "2026-01-16", 0, 30, "2026-01-15T10:30Z"],
    ["Pacific/Pago_Pago", "2026-01-14", 23, 30, "2026-01-15T10:30Z"],
  ]);
});

test("toInstant: a skipped time moves forward by the length of the jump", () => {
  // Read the skipped time with the offset from before the jump.
  checkToInstant([
    ["America/New_York", "2026-03-08", 2, 0, "2026-03-08T07:00Z"], // 03:00 local
    ["America/New_York", "2026-03-08", 2, 30, "2026-03-08T07:30Z"], // 03:30 local
    ["Europe/London", "2026-03-29", 1, 30, "2026-03-29T01:30Z"], // 02:30 local
    ["Australia/Sydney", "2026-10-04", 2, 30, "2026-10-03T16:30Z"], // 03:30 local
  ]);
});

test("toInstant: a jump can be 30 minutes long", () => {
  checkToInstant([["Australia/Lord_Howe", "2026-10-04", 2, 15, "2026-10-03T15:45Z"]]); // 02:45 local
});

test("toInstant: a jump can skip midnight", () => {
  checkToInstant([
    ["America/Santiago", "2026-09-06", 0, 0, "2026-09-06T04:00Z"], // 01:00 local
    ["America/Santiago", "2026-09-06", 0, 30, "2026-09-06T04:30Z"], // 01:30 local
  ]);
});

test("toInstant: a repeated time gives the first of the two", () => {
  // Read the repeated time with the summer offset. The second one is the length of the change later.
  checkToInstant([
    ["America/New_York", "2026-11-01", 1, 0, "2026-11-01T05:00Z"],
    ["America/New_York", "2026-11-01", 1, 30, "2026-11-01T05:30Z"],
    ["Europe/London", "2026-10-25", 1, 30, "2026-10-25T00:30Z"],
    ["Australia/Sydney", "2026-04-05", 2, 30, "2026-04-04T15:30Z"],
    ["Australia/Lord_Howe", "2026-04-05", 1, 45, "2026-04-04T14:45Z"],
    ["America/Santiago", "2026-04-04", 23, 30, "2026-04-05T02:30Z"],
  ]);
});

test("toInstant: times next to a clock change are left alone", () => {
  checkToInstant([
    ["America/New_York", "2026-03-08", 1, 30, "2026-03-08T06:30Z"],
    ["America/New_York", "2026-03-08", 3, 0, "2026-03-08T07:00Z"],
    ["America/New_York", "2026-03-08", 3, 30, "2026-03-08T07:30Z"],
    ["America/New_York", "2026-11-01", 0, 30, "2026-11-01T04:30Z"],
    ["America/New_York", "2026-11-01", 2, 0, "2026-11-01T07:00Z"],
    ["Australia/Sydney", "2026-10-04", 1, 30, "2026-10-03T15:30Z"],
    ["Australia/Sydney", "2026-10-04", 3, 30, "2026-10-03T16:30Z"],
    // The clock goes back at the end of 04-04, so 04-05 begins once, with the winter offset.
    ["America/Santiago", "2026-04-05", 0, 0, "2026-04-05T04:00Z"],
  ]);
});

// --------------------------------------------------------------------- daySlots

const days = [
  ["ordinary day", "Asia/Seoul", "2026-01-15", 48, "2026-01-14T15:00Z", "2026-01-15T14:30Z"],
  ["quarter-hour zone", "Asia/Kathmandu", "2026-01-15", 48, "2026-01-14T18:15Z", "2026-01-15T17:45Z"],
  ["23 hours, west", "America/New_York", "2026-03-08", 46, "2026-03-08T05:00Z", "2026-03-09T03:30Z"],
  ["25 hours, west", "America/New_York", "2026-11-01", 50, "2026-11-01T04:00Z", "2026-11-02T04:30Z"],
  ["23 hours, east", "Australia/Sydney", "2026-10-04", 46, "2026-10-03T14:00Z", "2026-10-04T12:30Z"],
  ["25 hours, London", "Europe/London", "2026-10-25", 50, "2026-10-24T23:00Z", "2026-10-25T23:30Z"],
  ["23.5 hours", "Australia/Lord_Howe", "2026-10-04", 47, "2026-10-03T13:30Z", "2026-10-04T12:30Z"],
  ["no midnight, starts at 01:00", "America/Santiago", "2026-09-06", 46, "2026-09-06T04:00Z", "2026-09-07T02:30Z"],
  ["23:00 hour happens twice", "America/Santiago", "2026-04-04", 50, "2026-04-04T03:00Z", "2026-04-05T03:30Z"],
];

for (const [name, zone, date, count, first, last] of days) {
  test(`daySlots: ${name} (${zone} ${date})`, () => {
    const slots = daySlots(zone, date);
    assertRun(slots, { count, first, last }, zone);
    for (const slot of slots) {
      assert.equal(localTime(zone, slot).date, date, `${slot.toISOString()} is on the asked date`);
    }
  });
}

test("daySlots: uses the given step", () => {
  const first = "2026-01-14T15:00Z";
  assertRun(
    daySlots("Asia/Seoul", "2026-01-15", 15),
    { count: 96, first, last: "2026-01-15T14:45Z", step: 15 },
    "step 15",
  );
  assertRun(
    daySlots("Asia/Seoul", "2026-01-15", 60),
    { count: 24, first, last: "2026-01-15T14:00Z", step: 60 },
    "step 60",
  );
});

test("toInstant undoes localTime on days without a repeated time", () => {
  const cases = [
    ["Asia/Kathmandu", "2026-01-15"],
    ["America/New_York", "2026-03-08"],
    ["Australia/Sydney", "2026-10-04"],
    ["Australia/Lord_Howe", "2026-10-04"],
    ["America/Santiago", "2026-09-06"],
  ];
  for (const [zone, day] of cases) {
    for (const slot of daySlots(zone, day)) {
      const { date, hour, minute } = localTime(zone, slot);
      assertInstant(toInstant(zone, date, hour, minute), slot.toISOString(), `${zone} ${date} ${hour}:${minute}`);
    }
  }
});

// ---------------------------------------------------------------------- overlap

test("overlap: one city is awake from 08:00 up to, but not at, 22:00", () => {
  assertRun(
    overlap(["Asia/Seoul"], "Asia/Seoul", "2026-01-15"),
    { count: 28, first: "2026-01-14T23:00Z", last: "2026-01-15T12:30Z" },
    "Seoul",
  );
});

test("overlap: awake hours follow the local clock on a 23-hour day", () => {
  // 08:00 and 21:30 in New York, both already on summer time.
  assertRun(
    overlap(["America/New_York"], "America/New_York", "2026-03-08"),
    { count: 28, first: "2026-03-08T12:00Z", last: "2026-03-09T01:30Z" },
    "New York",
  );
});

test("overlap: keeps slots where the other city is on the previous date", () => {
  // Seoul is awake 23:00Z-13:00Z and Los Angeles 16:00Z-06:00Z, so both from 23:00Z to 06:00Z.
  assertRun(
    overlap(["Asia/Seoul", "America/Los_Angeles"], "Asia/Seoul", "2026-01-15"),
    { count: 14, first: "2026-01-14T23:00Z", last: "2026-01-15T05:30Z" },
    "Seoul and Los Angeles",
  );
});

test("overlap: limits are exact in a quarter-hour zone", () => {
  // Kathmandu wakes at 02:15Z and Seoul stops at 13:00Z.
  const zones = ["Asia/Seoul", "Asia/Kathmandu"];
  assertRun(
    overlap(zones, "Asia/Seoul", "2026-01-15"),
    { count: 21, first: "2026-01-15T02:30Z", last: "2026-01-15T12:30Z" },
    "step 30",
  );
  assertRun(
    overlap(zones, "Asia/Seoul", "2026-01-15", 8, 22, 15),
    { count: 43, first: "2026-01-15T02:15Z", last: "2026-01-15T12:45Z", step: 15 },
    "step 15",
  );
});

test("overlap: uses each city's own offset while only one is on summer time", () => {
  // London is awake 08:00Z-22:00Z (winter), New York 12:00Z-02:00Z (summer).
  assertRun(
    overlap(["Europe/London", "America/New_York"], "Europe/London", "2026-03-15"),
    { count: 20, first: "2026-03-15T12:00Z", last: "2026-03-15T21:30Z" },
    "London and New York",
  );
});

test("overlap: finds two separate windows in one home day", () => {
  // Seoul is awake 23:00Z-13:00Z. New York is awake until 02:00Z and again from 12:00Z.
  const expected = [
    "2026-07-14T23:00Z",
    "2026-07-14T23:30Z",
    "2026-07-15T00:00Z",
    "2026-07-15T00:30Z",
    "2026-07-15T01:00Z",
    "2026-07-15T01:30Z",
    "2026-07-15T12:00Z",
    "2026-07-15T12:30Z",
  ];
  const slots = overlap(["Asia/Seoul", "America/New_York"], "Asia/Seoul", "2026-07-15");
  assert.deepEqual(
    slots.map((slot) => slot.toISOString()),
    expected.map((text) => at(text).toISOString()),
  );
});

test("overlap: Seoul, London and San Francisco have no common time in any season", () => {
  const zones = ["Asia/Seoul", "Europe/London", "America/Los_Angeles"];
  for (const date of ["2026-01-15", "2026-03-15", "2026-07-15", "2026-10-28"]) {
    assert.deepEqual(overlap(zones, "Asia/Seoul", date), [], date);
  }
});

test("overlap: uses the given hours and step", () => {
  assertRun(
    overlap(["Asia/Seoul"], "Asia/Seoul", "2026-01-15", 9, 10, 15),
    { count: 4, first: "2026-01-15T00:00Z", last: "2026-01-15T00:45Z", step: 15 },
    "09:00 to 10:00",
  );
  assertRun(
    overlap(["Asia/Seoul"], "Asia/Seoul", "2026-01-15", 0, 24),
    { count: 48, first: "2026-01-14T15:00Z", last: "2026-01-15T14:30Z" },
    "whole day",
  );
});

test("overlap: a repeated hour counts both times", () => {
  // 01:00 and 01:30 in summer time, then 01:00 and 01:30 in winter time.
  assertRun(
    overlap(["America/New_York"], "America/New_York", "2026-11-01", 1, 2),
    { count: 4, first: "2026-11-01T05:00Z", last: "2026-11-01T06:30Z" },
    "01:00 to 02:00",
  );
});

// --------------------------------------------------------------------- dayShift

test("dayShift: same day, next day and previous day", () => {
  const cases = [
    ["Asia/Seoul", "Asia/Seoul", "2026-01-15T15:00Z", 0],
    ["Asia/Seoul", "Europe/London", "2026-01-15T14:59Z", 0], // 23:59 in Seoul
    ["Asia/Seoul", "Europe/London", "2026-01-15T15:00Z", 1], // 00:00 in Seoul
    ["Europe/London", "Asia/Seoul", "2026-01-15T15:00Z", -1],
  ];
  for (const [zone, home, instant, expected] of cases) {
    assertNumber(dayShift(zone, home, at(instant)), expected, `${zone} from ${home} at ${instant}`);
  }
});

test("dayShift: works across the end of a month, a leap February and a year", () => {
  const cases = [
    ["America/Los_Angeles", "Asia/Seoul", "2026-12-31T15:30Z", -1], // Dec 31 against Jan 1
    ["Asia/Seoul", "America/Los_Angeles", "2026-12-31T15:30Z", 1],
    ["Asia/Seoul", "Europe/London", "2026-02-28T16:00Z", 1], // Mar 1 against Feb 28
    ["Europe/London", "Asia/Seoul", "2026-02-28T16:00Z", -1],
    ["Asia/Seoul", "Europe/London", "2028-02-29T16:00Z", 1], // Mar 1 against Feb 29
    ["Asia/Seoul", "Europe/London", "2028-02-28T16:00Z", 1], // Feb 29 against Feb 28
  ];
  for (const [zone, home, instant, expected] of cases) {
    assertNumber(dayShift(zone, home, at(instant)), expected, `${zone} from ${home} at ${instant}`);
  }
});

// ------------------------------------------------- the computer's own time zone

// 2026-03-08 02:30 does not exist in New York or Los Angeles, so code that builds dates in the
// computer's own zone gets these Seoul times wrong there.
const hosts = [
  ["Asia/Seoul", -540],
  ["America/New_York", 300],
  ["America/Los_Angeles", 480],
];

for (const [hostZone, januaryOffset] of hosts) {
  test(`results do not depend on the computer's zone: ${hostZone}`, (t) => {
    const before = process.env.TZ;
    process.env.TZ = hostZone;
    try {
      if (at("2026-01-15T00:00Z").getTimezoneOffset() !== januaryOffset) {
        t.skip("this system ignores a TZ change while running; set TZ before starting node instead");
        return;
      }
      assertNumber(offsetMinutes("Asia/Seoul", at("2026-03-08T07:30Z")), 540, "offsetMinutes");
      assert.deepEqual(localTime("Asia/Seoul", at("2026-03-07T17:30Z")), {
        date: "2026-03-08",
        hour: 2,
        minute: 30,
      });
      assertInstant(toInstant("Asia/Seoul", "2026-03-08", 2, 30), "2026-03-07T17:30Z", "toInstant");
      assertRun(
        daySlots("Asia/Seoul", "2026-03-08"),
        { count: 48, first: "2026-03-07T15:00Z", last: "2026-03-08T14:30Z" },
        "daySlots",
      );
      assertRun(
        overlap(["Asia/Seoul"], "Asia/Seoul", "2026-03-08"),
        { count: 28, first: "2026-03-07T23:00Z", last: "2026-03-08T12:30Z" },
        "overlap",
      );
      assertNumber(dayShift("America/Los_Angeles", "Asia/Seoul", at("2026-12-31T15:30Z")), -1, "dayShift");
    } finally {
      if (before === undefined) delete process.env.TZ;
      else process.env.TZ = before;
    }
  });
}
