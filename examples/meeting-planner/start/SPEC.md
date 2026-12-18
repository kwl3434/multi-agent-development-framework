# Meeting planner

A small web page that finds a time when people in several cities are all awake. Plain HTML, CSS and JavaScript (ES modules).
No dependencies, no build step, no network requests, no remote fonts. It is served by any static file server.

## src/time.js (pure functions, no DOM)

Zones are IANA names. Use `Intl.DateTimeFormat`; never hard-code offsets. Dates are `"YYYY-MM-DD"` strings.

- `offsetMinutes(zone, instant)`: minutes east of UTC at that `Date`. Asia/Kolkata is 330.
- `localTime(zone, instant)`: `{ date, hour, minute }` in that zone. Midnight is hour 0, never 24.
- `toInstant(zone, date, hour, minute)`: the `Date` at which that zone's clock shows this time. If daylight saving skips the time,
  return the instant the same number of minutes after the jump (02:30 in a 02:00 to 03:00 jump becomes 03:30). If the time
  happens twice, return the first one.
- `daySlots(zone, date, step = 30)`: every `Date` from local midnight to the next local midnight, `step` minutes apart. Days with a
  clock change have 23 or 25 hours.
- `overlap(zones, homeZone, date, from = 8, to = 22, step = 30)`: the slots of the home day whose start is at or after `from` and
  before `to` o'clock in every zone.
- `dayShift(zone, homeZone, instant)`: -1, 0 or 1, the calendar day in `zone` compared with `homeZone`.

## The page (index.html, style.css, src/app.js)

- Starts with Seoul (home), London and San Francisco and today's date. Offers at least 20 cities, including Kolkata, Kathmandu and Sydney.
- One row per city with the whole home day as a strip, aligned so that a column is one moment. Night, awake hours and the common
  hours must be easy to tell apart, not by colour alone.
- Choosing a column shows each city's local time and date, with "+1 day" or "-1 day" where needed, and a button that copies it as text.
- Cities can be added, removed and made home. The date can be changed. If there is no common time, say so and show the least bad one.
- Works with the keyboard and at 375 px width without sideways page scrolling (the strips may scroll inside their own area).
