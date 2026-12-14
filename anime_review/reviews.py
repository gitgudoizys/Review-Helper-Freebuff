"""Category reviews: format, read, display and compare with the library."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .models import Show, parse_score

CATEGORIES = [
    "Main",
    "Story / Plot",
    "Non-Plot",
    "Humor",
    "Fan-service Toleration",
    "Dialogue",
    "World-building",
    "Characters",
    "Visuals",
    "Sound",
    "Enjoyment",
]

SHORT_CATEGORIES = ["main", "sp", "np", "humor", "fs", "dia", "wb", "char", "vis", "sound", "enj"]

_PILLARS_PATH = Path(__file__).resolve().parent.parent / "data" / "pillars.json"
_pillars_cache: dict | None = None


def ansi_to_hex(value: str) -> str:
    """'\u001b[38;2;255;129;119m' -> '#ff8177' (the browser cannot use ANSI)."""
    match = re.search(r"38;2;(\d+);(\d+);(\d+)m", value or "")
    if not match:
        return ""
    return "#%02x%02x%02x" % tuple(int(part) for part in match.groups())


def pillars() -> dict:
    global _pillars_cache
    if _pillars_cache is None:
        try:
            _pillars_cache = json.loads(_PILLARS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            _pillars_cache = {}
    return _pillars_cache


def season_label(key: str) -> str:
    if key.startswith("m"):
        return f"Movie {key[1:]}"
    return f"Season {key[1:]}"


def _split_seasons(text: str) -> list[tuple[str, str, str]]:
    parts = re.split(r"===\s*(Season|Movie)\s*(\d+)\s*===", text or "")
    if parts and not parts[0].strip():
        parts = parts[1:]
    seasons = []
    for i in range(0, len(parts) - 2, 3):
        seasons.append((parts[i], parts[i + 1].strip(), parts[i + 2]))
    return seasons


def extract_ratings_by_season(text: str) -> dict[str, list[float | None]]:
    out: dict[str, list[float | None]] = {}
    for kind, number, block in _split_seasons(text):
        ratings: list[float | None] = []
        for category in CATEGORIES:
            match = re.search(
                rf"{re.escape(category)}:\s*([\d.]+)\s*/\s*10", block, re.IGNORECASE
            )
            ratings.append(float(match.group(1)) if match else None)
        out[("s" if kind == "Season" else "m") + number] = ratings
    return out


def format_show_review(text: str) -> str:
    """Normalise a stored review: one 'Category: n / 10' plus its text per block."""
    output: list[str] = []
    for kind, number, block in _split_seasons(text):
        output.append(f"=== {kind} {number} ===")
        for category in CATEGORIES:
            pattern = (
                rf"{re.escape(category)}:\s*([\d.]+ / 10)(.*?)"
                rf"(?=(?:{'|'.join(re.escape(c) for c in CATEGORIES)}):|$)"
            )
            match = re.search(pattern, block, re.DOTALL)
            if not match:
                continue
            rating, review = match.group(1).strip(), match.group(2).strip()
            output.append(f"{category}: {rating}")
            if review:
                output.append(review)
            output.append("")
    return "\n".join(output).strip()


def readable_reviews(text: str) -> str:
    """One line per '{scene}' block, like the old unwinder."""
    lines: list[str] = []
    for chunk in (text or "").split("{"):
        if not chunk:
            continue
        lines.append("{" + chunk if chunk.strip() else chunk)
    return "\n".join(lines).strip()


def readable_music(text: str) -> list[str]:
    """Label each track line as OST / Opening / Ending (stops at 'No ...')."""
    lines: list[str] = []
    for raw in (text or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower() in ("unworthy.", "none"):
            return ["Unworthy."]
        if line.startswith("N") and "Composers:" not in line:
            break
        if line.lower().startswith(("ost", "opening", "ending")):
            lines.append(line)
        elif "Ending" in line:
            lines.append("Ending" + line.split("Ending")[-1])
        elif line.lower().startswith("op"):
            lines.append("Opening" + line[2:])
        else:
            lines.append("OST " + line)
    return lines


def show_reviews(show: Show) -> list[dict]:
    """Readable view of one show, installment by installment."""
    out = []
    for inst in show.installments:
        review = inst.review or ""
        if inst.is_average:
            review = format_show_review(review)
        music = [line for line in readable_music(inst.music) if line.strip() not in ("[]", "", "None")]
        out.append(
            {
                "installment": inst.name,
                "average": inst.is_average,
                "score": inst.score,
                "review": readable_reviews(review),
                "music": music,
                "history": (inst.history or "").strip(),
                "scenes": (inst.scenes or "").strip(),
                "arcs": (inst.arcs or "").strip(),
            }
        )
    return out


def library_search(library, query: str) -> dict:
    """Old syntax: '<Series>; <Installment>; <Header>'."""
    parts = [p.strip() for p in query.rsplit(";", 2)]
    if len(parts) < 3:
        return {"ok": False, "text": "Use: Series; Installment; Header (for example: In/Spectre; Season 1; Review)"}
    series, installment, header = parts
    show = library.get(series)
    if not show:
        return {"ok": False, "text": f"No series found with the name '{series}'."}
    inst = show.installment(installment)
    if not inst:
        return {"ok": False, "text": f"Installment '{installment}' not found for series '{series}'."}

    if header.lower() in ("review", "music"):
        rows = [r for r in show_reviews(show) if r["installment"] == inst.name]
        row = rows[0]
        if header.lower() == "review":
            return {"ok": True, "text": row["review"] or "No review available."}
        return {"ok": True, "text": "\n".join(row["music"]) or "No music data."}

    value = inst.get(header)
    if value in ("", None):
        return {"ok": False, "text": f"No '{header}' available for {inst.name}."}
    return {"ok": True, "text": f"{header} for {series} {inst.name}:\n{value}"}


def close_shows(library, score: float, threshold: float = 1.0) -> list[dict]:
    """Shows whose installment score sits within `threshold` of `score`."""
    out: list[dict] = []
    for show in library.shows:
        for inst in show.installments:
            if inst.is_average:
                continue
            value = parse_score(inst.score)
            if value is None:
                continue
            if abs(value - score) <= threshold:
                out.append(
                    {
                        "show": show.name,
                        "installment": inst.name,
                        "score": round(value, 2),
                        "delta": round(value - score, 2),
                        "close": abs(value - score) < 0.5,
                    }
                )
    out.sort(key=lambda r: (-r["score"], r["show"]))
    return out


def compare_review(library, text: str, tolerance: float = 1.0) -> list[dict]:
    """Where does a new review agree with past ones? (the old 'matches' block.)

    For every stored show, category scores within `tolerance` are reported,
    with the pillar colour of that category when it is known.
    """
    new = extract_ratings_by_season(text)
    groups: list[dict] = []
    for show in library.shows:
        average = show.average
        if not average or not average.review:
            continue
        old = extract_ratings_by_season(format_show_review(average.review))
        color_map = pillars().get(show.name, {})
        for key, values in new.items():
            if key not in old:
                continue
            items = []
            for index, (fresh, stored) in enumerate(zip(values, old[key])):
                if fresh is None or stored is None:
                    continue
                delta = round(fresh - stored, 2)
                if abs(delta) <= tolerance:
                    label = "- " + season_label(key)
                    items.append(
                        {
                            "category": CATEGORIES[index],
                            "stored": stored,
                            "new": fresh,
                            "delta": delta,
                            "direction": "same" if delta == 0 else ("up" if delta > 0 else "down"),
                            "pillar": ansi_to_hex(color_map.get(label, {}).get(CATEGORIES[index], "")),
                        }
                    )
            if items:
                groups.append({"show": show.name, "season": season_label(key), "items": items})
    groups.sort(key=lambda g: (-len(g["items"]), g["show"]))
    return groups
