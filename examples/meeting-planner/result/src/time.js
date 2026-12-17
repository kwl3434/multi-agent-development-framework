const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;
const formatters = new Map();

export function localTime(zone, instant) {
  if (!formatters.has(zone)) {
    formatters.set(zone, new Intl.DateTimeFormat('en-GB', {
      timeZone: zone,
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
    }));
  }

  const parts = {};
  for (const { type, value } of formatters.get(zone).formatToParts(instant)) {
    parts[type] = value;
  }
  return {
    date: `${parts.year.padStart(4, '0')}-${parts.month}-${parts.day}`,
    hour: Number(parts.hour),
    minute: Number(parts.minute),
  };
}

// Represent local clock fields on a UTC timeline for arithmetic only.
function wallTime(date, hour, minute) {
  return Date.parse(date + 'T00:00:00Z') + (hour * 60 + minute) * MINUTE;
}

export function offsetMinutes(zone, instant) {
  const { date, hour, minute } = localTime(zone, instant);
  return wallTime(date, hour, minute) / MINUTE - Math.floor(instant.getTime() / MINUTE);
}

export function toInstant(zone, date, hour, minute) {
  const wall = wallTime(date, hour, minute);
  // Try the earlier offset first so a repeated time selects its first occurrence.
  const before = offsetMinutes(zone, new Date(wall - DAY));
  const first = new Date(wall - before * MINUTE);
  if (offsetMinutes(zone, first) === before) return first;

  const after = offsetMinutes(zone, new Date(wall + DAY));
  const second = new Date(wall - after * MINUTE);
  // In a gap neither offset matches. The old offset advances by the gap size.
  return offsetMinutes(zone, second) === after ? second : first;
}

export function daySlots(zone, date, step = 30) {
  if (!Number.isFinite(step) || step * MINUTE < 1) {
    throw new RangeError('The slot interval must be at least one millisecond.');
  }
  const tomorrow = new Date(wallTime(date, 0, 0) + DAY).toISOString().slice(0, 10);
  const start = toInstant(zone, date, 0, 0).getTime();
  const end = toInstant(zone, tomorrow, 0, 0).getTime();
  const slots = [];
  for (let time = start; time < end; time += step * MINUTE) {
    slots.push(new Date(time));
  }
  return slots;
}

export function overlap(zones, homeZone, date, from = 8, to = 22, step = 30) {
  return daySlots(homeZone, date, step).filter(instant =>
    zones.every(zone => {
      const { hour, minute } = localTime(zone, instant);
      const minutes = hour * 60 + minute;
      return minutes >= from * 60 && minutes < to * 60;
    })
  );
}

export function dayShift(zone, homeZone, instant) {
  const local = localTime(zone, instant).date;
  const home = localTime(homeZone, instant).date;
  return Math.sign(Date.parse(local) - Date.parse(home));
}
