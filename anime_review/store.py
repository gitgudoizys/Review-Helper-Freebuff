"""JSON library persistence.

The old tool re-parsed a 2.8 MB table dump on every start. Data now lives in
*library.json*; the legacy dump is imported once, and can still be exported.
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import Show

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "library.json"
DEFAULT_LEGACY = Path(__file__).resolve().parent.parent / "Anime.txt"


class Library:
    def __init__(self, shows: list[Show] | None = None, path: Path | None = None):
        self.shows: list[Show] = shows or []
        self.path = path or DEFAULT_DB

    # -- lookups -----------------------------------------------------------
    def names(self) -> list[str]:
        return [s.name for s in self.shows]

    def get(self, name: str) -> Show | None:
        wanted = name.strip().lower()
        for show in self.shows:
            if show.name.strip().lower() == wanted:
                return show
        return None

    def search_titles(self, needle: str) -> list[Show]:
        needle = needle.strip().lower()
        if not needle:
            return list(self.shows)
        return [s for s in self.shows if needle in s.name.lower()]

    def summary(self) -> list[dict]:
        out = []
        for show in self.shows:
            inst = [i for i in show.installments if not i.is_average]
            out.append(
                {
                    "name": show.name,
                    "rating": show.rating,
                    "score": show.numeric_rating,
                    "installments": len(inst),
                    "episodes": sum(int(i.episodes or 0) for i in inst),
                    "dropped": "DROPPED" in show.name.upper(),
                }
            )
        return out

    # -- mutations ---------------------------------------------------------
    def put(self, show: Show) -> None:
        for idx, existing in enumerate(self.shows):
            if existing.name.strip().lower() == show.name.strip().lower():
                self.shows[idx] = show
                return
        self.shows.append(show)

    # -- persistence -------------------------------------------------------
    def save(self, path: Path | None = None) -> Path:
        target = path or self.path
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 2,
            "shows": [s.to_dict() for s in self.shows],
        }
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(target)
        return target

    @classmethod
    def load(cls, path: Path | None = None) -> "Library":
        target = path or DEFAULT_DB
        if not target.exists():
            return cls(path=target)
        raw = json.loads(target.read_text(encoding="utf-8"))
        return cls([Show.from_dict(s) for s in raw.get("shows", [])], path=target)


def open_library(db: Path | None = None, legacy: Path | None = None) -> Library:
    """Load the JSON library, importing the legacy dump on first run."""
    from .legacy import parse_legacy

    db = db or DEFAULT_DB
    legacy = legacy or DEFAULT_LEGACY
    if db.exists():
        return Library.load(db)
    lib = Library(path=db)
    if legacy.exists():
        lib.shows = parse_legacy(legacy.read_text(encoding="utf-8", errors="replace"))
        lib.save()
    return lib


def import_legacy(text: str) -> list[Show]:
    from .legacy import parse_legacy

    return parse_legacy(text)
