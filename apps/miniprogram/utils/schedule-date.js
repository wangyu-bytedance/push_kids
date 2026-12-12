// Schedule days are mainland China civil dates even when a parent is travelling.
const DAY_MS = 86400000;
const OFFSET_MS = 8 * 3600000;

function shanghaiClock() {
  const shifted = new Date(Date.now() + OFFSET_MS).toISOString();
  return { date: shifted.slice(0, 10), time: shifted.slice(11, 16) };
}

function shanghaiDay() { return shanghaiClock().date; }

function validDay(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value) || value.startsWith("0000")) return false;
  const day = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(day.getTime()) && day.toISOString().slice(0, 10) === value;
}

function watchMidnight(refresh) {
  let day = shanghaiDay(), timer, active = true;
  function schedule() {
    timer = setTimeout(() => {
      if (!active) return;
      const next = shanghaiDay();
      schedule();
      if (next === day) return;
      day = next;
      refresh();
    }, DAY_MS - (Date.now() + OFFSET_MS) % DAY_MS + 50);
  }
  schedule();
  return () => { active = false; clearTimeout(timer); };
}

module.exports = { shanghaiClock, shanghaiDay, validDay, watchMidnight };
