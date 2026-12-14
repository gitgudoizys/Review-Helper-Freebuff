"""Numbers behind the review: averages, deviation, binge and rewatch scores.

These formulas are ported from the original script without changes, apart from
closing the two dead gaps in the binge scale (exactly 5 and exactly 8 episodes
per day used to raise ``UnboundLocalError``).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime
from math import pow

from .models import parse_score

DATE_FORMAT = "%d/%m/%Y"


# -- episode-level -----------------------------------------------------------
def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def deviation(values: list[float]) -> float:
    if not values:
        return 0.0
    avg = mean(values)
    variance = sum((v - avg) ** 2 for v in values) / len(values)
    return round(variance ** 0.5, 2)


def weighted_average(avgs: list[float], episodes: list[int]) -> float:
    total = sum(episodes)
    if total <= 0:
        return 0.0
    return round(sum(a * e for a, e in zip(avgs, episodes)) / total, 2)


def nine_plus_episodes(scores: list[float]) -> list[int]:
    return [idx + 1 for idx, score in enumerate(scores) if score >= 9]


def perfect_episodes(scores: list[float]) -> list[int]:
    return [idx + 1 for idx, score in enumerate(scores) if score == 10]


def parse_scores(text: str) -> list[float]:
    """'7.5, 8, 9.25' or newlines / semicolons -> floats."""
    cleaned = text.replace("\n", ",").replace(";", ",")
    out: list[float] = []
    for chunk in cleaned.split(","):
        value = parse_score(chunk)
        if value is not None:
            out.append(value)
    return out


# -- naming ------------------------------------------------------------------
def installment_names(types: list[str]) -> list[str]:
    season_count = 0
    ova_count = 0
    movie_count = 0
    names: list[str] = []
    for idx, raw in enumerate(types):
        kind = (raw or "Season").strip()
        lower = kind.lower()
        if "season" in lower and "part" not in lower:
            if idx > 1 and "part" in types[idx - 1].lower():
                season_count += 1
            season_count += 1
            names.append(f"Season {season_count}")
        elif "part" in lower:
            parts = kind.split()
            season = parts[1] if len(parts) > 1 else "1"
            part = parts[3] if len(parts) > 3 else "1"
            names.append(f"Season {season} Part {part}")
        elif lower == "ova":
            ova_count += 1
            names.append(f"OVA {ova_count}")
        elif lower == "movie":
            movie_count += 1
            names.append(f"Movie {movie_count}")
        else:
            season_count += 1
            names.append(f"Season {season_count}")
    return names


# -- watch history -----------------------------------------------------------
def calc_days(start: str, end: str) -> int | None:
    try:
        delta = datetime.strptime(end, DATE_FORMAT) - datetime.strptime(start, DATE_FORMAT)
    except (ValueError, TypeError):
        return None
    return delta.days + 1


def bingeability(factor: float) -> str:
    if factor < 0.1:
        return "No data"
    if factor <= 2.5:
        return "None"
    if factor < 3.5:
        return "Low"
    if factor < 5:
        return "Moderate"
    if factor < 8:
        return "High"
    return "Infinite"


def rewatchability(newest: float, current_date: str, watches: list[tuple[float, str]]) -> tuple[float, str]:
    """Blend score drift, time gaps and consistency into a rewatch factor."""
    if not watches:
        return 0.0, "Rewatchability: Unknown"

    scores = [score for score, _ in watches]
    dates = []
    for _, raw in watches:
        try:
            dates.append(datetime.strptime(raw, DATE_FORMAT))
        except ValueError:
            dates.append(datetime.strptime(current_date, DATE_FORMAT))
    try:
        newdate = datetime.strptime(current_date, DATE_FORMAT)
    except (ValueError, TypeError):
        return 0.0, "Rewatchability: Unknown"

    gaps = [(newdate - d).days for d in dates]
    penalties = [1 / (max(gap, 1) / 500) for gap in gaps]

    diffs = [newest - score for score in scores]
    weighted = [diff * penalty for diff, penalty in zip(diffs, penalties)]
    weights = [pow(i, 0.5 if diff < 0 else 0.75) for i, diff in enumerate(diffs, start=1)]
    weighted = [w * rw for w, rw in zip(weighted, weights)]

    stability = [pow(abs(d), p) for d, p in zip(diffs, penalties)]
    average = mean(stability)
    consistency = 0.18 * (len(scores) + 1) / pow(average, 1.5) if average > 0 else 0

    high_bonus = 0.0
    if any(score >= 8 for score in scores + [newest]):
        high_bonus = sum(
            (pow(3, s) / 27000) * p
            for s, p in zip(scores + [newest], penalties + [1])
        )
        high_bonus /= pow(len(scores) + 1, 0.5)
    if newest < 8:
        high_bonus /= 2

    factor = sum(weighted) + consistency + high_bonus
    if factor <= -4:
        label = "None"
    elif factor <= -1:
        label = "Low"
    elif factor <= 1:
        label = "Moderate"
    elif factor <= 4:
        label = "High"
    elif factor < 8:
        label = "Extremely High"
    else:
        label = "Infinite"
    return factor, f"Rewatchability: {label}"


def history_text(
    episodes: int,
    watch: dict | None,
) -> str:
    """Build the History cell for one installment (kept close to the old text)."""
    watch = watch or {}
    start = (watch.get("start") or "").strip()
    end = (watch.get("end") or "").strip()
    previous = watch.get("previous") or []

    if not start:
        return "No data available."
    days = calc_days(start, end)
    if not days or days <= 0:
        return "No data available."

    factor = episodes / days
    binge = f"{bingeability(factor)} ({round(factor, 2)} episodes per day within time frame: {start} - {end})"

    if previous:
        watches = []
        for item in previous:
            score = parse_score(item.get("score"))
            date = (item.get("date") or "").strip()
            if score is not None and date:
                watches.append((score, date))
        newest = parse_score((watch.get("newestScore"))) or 0.0
        rfactor, label = rewatchability(newest, end, watches)
        watches_text = ", ".join(f"({s}, '{d}')" for s, d in watches)
        return (
            f"{label} [{round(rfactor, 2)}]\nWatches: [{watches_text}]\n{binge}"
        )
    return f"Rewatchability: Unknown.\n{binge}"


# -- MVPs --------------------------------------------------------------------
def parse_mvp_lines(text: str) -> dict[int, list[str]]:
    """Pull 'mvp3: Name. Name' lines out of a pasted review."""
    out: dict[int, list[str]] = defaultdict(list)
    for line in text.splitlines():
        match = re.match(r"\s*mvp(\d+)\s*:\s*(.+)$", line, re.IGNORECASE)
        if match:
            episode = int(match.group(1))
            names = [n.strip() for n in match.group(2).split(".") if n.strip()]
            out[episode].extend(names)
    return out


def mvp_totals(by_episode: dict[int, list[str]]) -> Counter:
    counter: Counter = Counter()
    for names in by_episode.values():
        counter.update(names)
    return counter


def mvp_in_range(by_episode: dict[int, list[str]], start: int, end: int) -> str:
    counter: Counter = Counter()
    for episode in range(start, end + 1):
        counter.update(by_episode.get(episode, []))
    top = [f"{name}: {count}" for name, count in counter.most_common(5)]
    return "MVPs of the arc: " + ", ".join(top)


def format_words(words: list[str]) -> str:
    """Only repeated words, as 'Name [x2]' (the old helper kept just the last)."""
    counts = Counter(words)
    repeated = [f"{w} [x{counts[w]}]" for w in dict.fromkeys(words) if w != "None" and counts[w] > 1]
    return ", ".join(repeated) if repeated else "None."


import re  # noqa: E402  (kept at the end so the module reads top-down)
