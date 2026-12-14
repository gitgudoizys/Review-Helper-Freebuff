"""Import and export of the legacy ``Anime.txt`` table dump.

The old file is tabulate ``grid`` output: one block per show, a fixed-width
table under a ``NAME:`` / ``RATING:`` header. Cells that held newlines show up
as extra physical lines, so rows are rebuilt by fixed column positions.
"""

from __future__ import annotations

import re

from .models import COLUMNS, Installment, LINE_COLUMNS, Show, field_for
from .tablefmt import grid

_NAME_RE = re.compile(r"^NAME:\s*(.*)$")
_RATING_RE = re.compile(r"^RATING:\s*(.*)$")


def _column_spans(rule_line: str) -> list[tuple[int, int]]:
    """Pipe positions of a border line give exact cell slices."""
    pipes = [i for i, ch in enumerate(rule_line) if ch == "|"]
    if not pipes:
        pipes = [i for i, ch in enumerate(rule_line) if ch == "+"]
    return [(pipes[i] + 1, pipes[i + 1]) for i in range(len(pipes) - 1)]


def _cells(line: str, spans: list[tuple[int, int]]) -> list[str]:
    if spans:
        return [line[a:b].strip() for a, b in spans]
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [part.strip() for part in body.split("|")]


def _join(column: str, current: str, extra: str) -> str:
    if column in LINE_COLUMNS:
        return f"{current}\n{extra}" if current else extra
    if not current:
        return extra
    return f"{current} {extra}"


def parse_legacy(text: str) -> list[Show]:
    shows: list[Show] = []
    blocks = re.split(r"(?m)^NAME:\s*", text)
    for block in blocks[1:]:
        lines = block.splitlines()
        if not lines:
            continue
        show = Show(name=lines[0].strip())
        for line in lines[1:]:
            match = _RATING_RE.match(line.strip())
            if match:
                show.rating = match.group(1).strip()
                break
            if line.startswith("|"):
                break

        spans: list[tuple[int, int]] = []
        header: list[str] = list(COLUMNS)
        current: Installment | None = None
        seen_header = False
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("+") and "-" in stripped:
                if not spans:
                    spans = _column_spans(stripped)
                current = None
                continue
            if not line.startswith("|"):
                continue
            if stripped.lower().startswith("| installment"):
                header = _cells(line, spans)
                seen_header = True
                continue
            if not seen_header:
                continue
            cells = _cells(line, spans)
            values = dict(zip(header, cells))
            first = values.get("Installment", "").strip()
            if first:
                current = Installment.from_dict(values)
                show.installments.append(current)
            elif current is not None:
                for column, value in values.items():
                    if not value:
                        continue
                    key = field_for(column)
                    if hasattr(current, key):
                        setattr(current, key, _join(column, getattr(current, key), value))
        shows.append(show)
    return shows


def render_show(show: Show) -> str:
    rows = [inst.as_row() for inst in show.installments]
    return grid(list(COLUMNS), rows)


def render_legacy(shows: list[Show]) -> str:
    parts = []
    for show in shows:
        parts.append(f"NAME: {show.name}")
        parts.append(f"RATING: {show.rating}")
        parts.append(render_show(show))
        parts.append("")
    return "\n".join(parts)
