"""Planifier sept jours à partir de la disponibilité et de l'assiduité observée."""
from datetime import datetime, timedelta, timezone
from itertools import combinations
import sqlite3

HOURS = (7, 12, 18)
DAYS = ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim")


def slots(first):
    return [(first + timedelta(days=i), hour) for i in range(7) for hour in HOURS]


def estimate(slot, history):
    """Lissage bayésien avec priorité aux séances récentes et similaires."""
    day, hour = slot
    yes, total = 2., 4.
    for past, at, done in history:
        if at != hour or past >= day:
            continue
        weight = 0.5 ** ((day - past).days / 28)
        if past.weekday() == day.weekday():
            weight *= 2
        total += weight
        yes += weight * done
    return yes / total


def choose(available, history, target, gap):
    if not 1 <= target <= 7 or not 1 <= gap <= 3:
        raise ValueError("Objectif ou espacement invalide.")
    last = max((d for d, _, done in history if done), default=None)
    daily = {}
    for slot in sorted(set(available)):
        day, hour = slot
        if last and (day-last).days < gap:
            continue
        score = estimate(slot, history)
        if day not in daily or score > daily[day][1]:
            daily[day] = (slot, score)
    for count in range(min(target, len(daily)), 0, -1):
        possible = [days for days in combinations(daily, count)
                    if all((b-a).days >= gap for a, b in zip(days, days[1:]))]
        if possible:
            best = max(possible, key=lambda days: sum(daily[d][1] for d in days))
            return [daily[d] for d in best]
    return []


class Journal:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS sessions(
                day TEXT PRIMARY KEY, hour INTEGER, done INTEGER, duration INTEGER);
            CREATE TABLE IF NOT EXISTS availability(
                day TEXT, hour INTEGER, active INTEGER, PRIMARY KEY(day,hour));
            CREATE TABLE IF NOT EXISTS settings(
                id INTEGER PRIMARY KEY, target INTEGER, gap INTEGER, duration INTEGER);
        """)

    def preferences(self):
        return self.db.execute("SELECT target,gap,duration FROM settings").fetchone() or (3, 2, 45)

    def available(self, first):
        states = {(day, hour): active for day, hour, active in self.db.execute(
            "SELECT day,hour,active FROM availability WHERE day>=?", (first.isoformat(),))}
        return [s for s in slots(first) if states.get((s[0].isoformat(), s[1]), True)]

    def save(self, first, available, target, gap, duration):
        plan = choose(available, self.history(first), target, gap)
        if not set(available).issubset(slots(first)) or not 5 <= duration <= 180:
            raise ValueError("Créneaux ou durée incorrects.")
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO settings VALUES(1,?,?,?)", (target, gap, duration))
            self.db.executemany("INSERT OR REPLACE INTO availability VALUES(?,?,?)",
                                [(d.isoformat(), h, (d,h) in available) for d,h in slots(first)])
            self.db.execute("DELETE FROM sessions WHERE day BETWEEN ? AND ? AND done IS NULL",
                            (first.isoformat(), (first+timedelta(days=6)).isoformat()))
            self.db.executemany("INSERT INTO sessions VALUES(?,?,NULL,?)",
                                [(d.isoformat(), h, duration) for (d,h), _ in plan])
        return plan

    def history(self, first):
        rows = self.db.execute("""SELECT day,hour,done FROM sessions WHERE done IS NOT NULL
            AND day<? ORDER BY day DESC LIMIT 100""", (first.isoformat(),))
        return [(datetime.fromisoformat(d).date(), h, done) for d,h,done in rows]

    def log(self, day, hour, done, now):
        if hour not in HOURS or (day, hour) > (now.date(), now.hour):
            raise ValueError("Ce créneau est encore à venir.")
        with self.db:
            self.db.execute("""INSERT INTO sessions VALUES(?,?,?,NULL)
                ON CONFLICT(day) DO UPDATE SET hour=excluded.hour, done=excluded.done""",
                (day.isoformat(), hour, bool(done)))

    def pending(self, first):
        return self.db.execute("""SELECT day,hour FROM sessions WHERE done IS NULL AND day<?
            ORDER BY day DESC""", (first.isoformat(),)).fetchall()


def calendar(plan, duration):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//FitTrack//FR"]
    for (day, hour), _ in plan:
        start = datetime.combine(day, datetime.min.time()).replace(hour=hour)
        end = start + timedelta(minutes=duration)
        lines.extend(["BEGIN:VEVENT", f"UID:fittrack-{day}@local.invalid", f"DTSTAMP:{stamp}",
                      f"DTSTART:{start:%Y%m%dT%H%M%S}", f"DTEND:{end:%Y%m%dT%H%M%S}",
                      "SUMMARY:Séance personnelle", "END:VEVENT"])
    return ("\r\n".join(lines + ["END:VCALENDAR", ""])).encode()


def alternatives(first, available, history, target, gap):
    """Un meilleur horaire par journée fermée suffit pour maximiser le score."""
    available = set(available)
    initial = choose(available, history, target, gap)
    if len(initial) == target:
        return []
    active = {day for day, _ in available}
    candidates = {}
    for slot in slots(first):
        day, _ = slot
        if day not in active:
            score = estimate(slot, history)
            if day not in candidates or score > candidates[day][1]:
                candidates[day] = (slot, score)
    extra = [slot for slot, score in candidates.values()]
    maximum = len(choose(available.union(extra), history, target, gap))
    if maximum == len(initial):
        return []
    for count in range(1, len(extra) + 1):
        solutions = []
        for opened in combinations(extra, count):
            plan = choose(available.union(opened), history, target, gap)
            if len(plan) == maximum:
                solutions.append((opened, plan))
        if solutions:
            return sorted(solutions, key=lambda x: -sum(score for _, score in x[1]))
    return []
