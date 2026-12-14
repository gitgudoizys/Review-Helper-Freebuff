"""Favourite scenes: 's2e10 - 12:00 {A+}' -> readable lines and table cells."""

from __future__ import annotations

import re
from dataclasses import dataclass

ROMAN = [
    "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
    "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX",
]


@dataclass
class Scene:
    kind: str  # season | part | ova | movie
    season: int
    episode: str
    time: str
    note: str
    part: int | None = None

    @property
    def installment(self) -> str:
        if self.kind == "part":
            return f"Season {self.season} Part {self.part}"
        if self.kind == "ova":
            return f"OVA {self.season}"
        if self.kind == "movie":
            return f"Movie {self.season}"
        return f"Season {self.season}"

    @property
    def clean(self) -> str:
        return f"e{self.episode} - {self.time}"


def parse_scenes(text: str) -> tuple[list[Scene], list[str]]:
    scenes: list[Scene] = []
    errors: list[str] = []
    for chunk in (text or "").split(","):
        raw = chunk.strip()
        if not raw:
            continue
        if " - " not in raw:
            errors.append(f"No ' - ' separator: {raw}")
            continue
        left, right = raw.rsplit(" - ", 1)
        left = left.strip().lower()
        if "{" not in right:
            errors.append(f"No {{note}}: {raw}")
            continue
        time, note = right.split(" {", 1)
        note = note.strip().rstrip("}")
        time = time.strip()

        try:
            if "p" in left:
                body = left[1:]
                kind, part = "part", int(body[2])
                season, episode = int(body[0]), body[4:]
            elif left.startswith("ova"):
                body = left[3:]
                kind, part, season, episode = "ova", None, int(body[0]), body[2:]
            elif left.startswith("mov"):
                body = left[3:]
                kind, part, season, episode = "movie", None, int(body[0]), body[2:]
            else:
                body = left[1:]
                kind, part, season, episode = "season", None, int(body[0]), body[2:]
        except (ValueError, IndexError):
            errors.append(f"Could not read the episode tag: {raw}")
            continue
        scenes.append(Scene(kind, season, episode, time, note, part))
    return scenes, errors


def format_scenes(show_name: str, scenes: list[Scene]) -> list[str]:
    """Readable one-liners, skipping scenes marked X."""
    lines = []
    for scene in scenes:
        if scene.note == "X":
            continue
        roman = ROMAN[scene.season - 1] if 0 < scene.season <= len(ROMAN) else str(scene.season)
        if scene.kind == "part":
            label = f"{show_name} {roman} P{scene.part}"
        elif scene.kind in ("ova", "movie"):
            label = f"{show_name} {scene.kind.upper() if scene.kind == 'ova' else 'Movie'} {roman}"
        else:
            label = f"{show_name} {roman}"
        lines.append(f"{label} - Episode {scene.episode} - {scene.time} {{{scene.note}}}")
    return lines


def scenes_by_installment(scenes: list[Scene]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for scene in scenes:
        grouped.setdefault(scene.installment, []).append(scene.clean)
    return grouped
