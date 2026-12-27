const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;
const formatters = new Map();

function clockParts(zone, instant) {
  if (!formatters.has(zone)) {
    formatters.set(zone, new Intl.DateTimeFormat("en-GB", {
      timeZone: zone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }));
  }

  const parts = {};
  for (const { type, value } of formatters.get(zone).formatToParts(instant)) {
    if (type !== "literal") parts[type] = value;
  }
  parts.date = `${parts.year.padStart(4, "0")}-${parts.month}-${parts.day}`;
  return parts;
}

export function localTime(zone, instant) {
  const { date, hour, minute } = clockParts(zone, instant);
  return { date, hour: Number(hour), minute: Number(minute) };
}

export function offsetMinutes(zone, instant) {
  const { date, hour, minute, second } = clockParts(zone, instant);
  // Compare the two clocks at the same whole second.
  const wall = Date.parse(`${date}T${hour}:${minute}:${second}Z`);
  const utc = instant.getTime() - instant.getUTCMilliseconds();
  return (wall - utc) / MINUTE;
}

export function toInstant(zone, date, hour, minute) {
  // Treat the requested clock reading as UTC until we know its offset.
  const wall = Date.parse(`${date}T00:00:00Z`) + (hour * 60 + minute) * MINUTE;
  const before = offsetMinutes(zone, new Date(wall - DAY));
  const after = offsetMinutes(zone, new Date(wall + DAY));
  const first = new Date(wall - before * MINUTE);

  // Trying the pre-change offset first selects the first occurrence in a fold.
  if (before === after || offsetMinutes(zone, first) === before) return first;
  const second = new Date(wall - after * MINUTE);
  if (offsetMinutes(zone, second) === after) return second;

  // Neither offset matches in a gap. The old offset advances by the full jump.
  return first;
}

export function daySlots(zone, date, step = 30) {
  const interval = step * MINUTE;
  if (!Number.isFinite(interval) || interval < 1) {
    throw new RangeError("Slot step must be at least one millisecond");
  }

  const start = toInstant(zone, date, 0, 0);
  // Resolve the next midnight independently because the offset can change.
  const end = toInstant(zone, date, 24, 0);
  const slots = [];
  for (let time = start.getTime(); time < end.getTime(); time += interval) {
    slots.push(new Date(time));
  }
  return slots;
}

export function overlap(zones, homeZone, date, from = 8, to = 22, step = 30) {
  return daySlots(homeZone, date, step).filter(slot =>
    zones.every(zone => {
      const { hour, minute } = localTime(zone, slot);
      const minutes = hour * 60 + minute;
      return minutes >= from * 60 && minutes < to * 60;
    })
  );
}

export function dayShift(zone, homeZone, instant) {
  const date = localTime(zone, instant).date;
  const homeDate = localTime(homeZone, instant).date;
  if (date === homeDate) return 0;
  return date < homeDate ? -1 : 1;
}
