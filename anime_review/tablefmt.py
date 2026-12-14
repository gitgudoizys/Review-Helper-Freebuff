"""A minimal grid-table renderer, so the project needs no `tabulate` install.

Produces the same look as ``tabulate(..., tablefmt="grid")``: bordered cells,
``+===+`` under the header, and multi-line cells that stay aligned.
"""

from __future__ import annotations

import textwrap

WRAP_WIDTH = {"Ratings": 71, "Favourite Scenes": 57}


def _wrap(value: object, width: int | None) -> list[str]:
    text = "" if value is None else str(value)
    if width is None:
        return text.split("\n")
    lines: list[str] = []
    for raw in text.split("\n"):
        lines.extend(textwrap.wrap(raw, width) or [""])
    return lines


def grid(headers: list[str], rows: list[list[object]]) -> str:
    cells: list[list[list[str]]] = []
    for row in rows:
        cells.append(
            [
                _wrap(value, WRAP_WIDTH.get(headers[idx]))
                for idx, value in enumerate(row)
            ]
        )

    widths = [len(h) for h in headers]
    for row in cells:
        for idx, lines in enumerate(row):
            for line in lines:
                widths[idx] = max(widths[idx], len(line))

    def rule(char: str = "-") -> str:
        return "+" + "+".join(char * (w + 2) for w in widths) + "+"

    def render(lines: list[str]) -> str:
        padded = [f" {line.ljust(widths[i])} " for i, line in enumerate(lines)]
        return "|" + "|".join(padded) + "|"

    out = [rule(), render(headers), rule("=")]
    for row in cells:
        height = max((len(lines) for lines in row), default=1)
        for n in range(height):
            out.append(render([lines[n] if n < len(lines) else "" for lines in row]))
        out.append(rule())
    return "\n".join(out)
