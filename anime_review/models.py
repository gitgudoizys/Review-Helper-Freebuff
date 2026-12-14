"""Plain data shapes shared by every module."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

COLUMNS = [
    "Installment",
    "Score",
    "Episodes",
    "Ratings",
    "Arcs",
    "9+ Episodes",
    "10/10 Episodes",
    "Music",
    "Favourite Scenes",
    "Review",
    "History",
]

# Columns that hold free text (multi-line, word-joined when imported).
TEXT_COLUMNS = {"Arcs", "Favourite Scenes", "Review", "History"}
# Columns that hold a track listing (kept line by line when imported).
LINE_COLUMNS = {"Music"}


@dataclass
class Installment:
    name: str = ""
    score: str = ""
    episodes: int = 0
    ratings: str = ""
    arcs: str = ""
    nine_plus: str = ""
    ten: str = ""
    music: str = ""
    scenes: str = ""
    review: str = ""
    history: str = ""

    def get(self, key: str, default: str = "") -> str:
        return getattr(self, field_for(key), default)

    def as_row(self) -> list[str]:
        return [self.get(c) for c in COLUMNS]

    @property
    def is_average(self) -> bool:
        return self.name.strip().lower() == "average"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Installment":
        inst = cls()
        for key, value in (data or {}).items():
            fname = field_for(key)
            if hasattr(inst, fname):
                setattr(inst, fname, value)
        return inst


@dataclass
class Show:
    name: str = ""
    rating: str = ""
    installments: list[Installment] = field(default_factory=list)

    def installment(self, name: str) -> Installment | None:
        wanted = name.strip().lower()
        for inst in self.installments:
            if inst.name.strip().lower() == wanted:
                return inst
        return None

    @property
    def average(self) -> Installment | None:
        for inst in self.installments:
            if inst.is_average:
                return inst
        return None

    @property
    def numeric_rating(self) -> float | None:
        return parse_score(self.rating)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "rating": self.rating,
            "installments": [i.to_dict() for i in self.installments],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Show":
        return cls(
            name=data.get("name", ""),
            rating=data.get("rating", ""),
            installments=[
                Installment.from_dict(i) for i in data.get("installments", [])
            ],
        )


_FIELD_MAP = {c.lower(): c.lower().replace(" ", "_").replace("/", "") for c in COLUMNS}
_FIELD_MAP.update(
    {
        "installment": "name",
        "9+ episodes": "nine_plus",
        "10/10 episodes": "ten",
        "favourite scenes": "scenes",
        "favorite scenes": "scenes",
    }
)


def field_for(key: str) -> str:
    """Table column name -> dataclass field name ('9+ Episodes' -> nine_plus)."""
    return _FIELD_MAP.get(key.strip().lower(), key.strip().lower())


_field_for = field_for


def parse_score(value: str | float | None) -> float | None:
    """'7.5/10' -> 7.5, ' 8 ' -> 8.0, junk -> None."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).split("/")[0].strip().replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None
