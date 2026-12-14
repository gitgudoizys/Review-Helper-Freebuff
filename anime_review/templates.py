"""Paste templates from the old 'Review Formatting' mode."""

from __future__ import annotations

from .reviews import CATEGORIES

AVERAGE_TEMPLATE = "=== X ===\n" + "\n".join(f"{c}: " for c in CATEGORIES)


def episode_blocks(start: int = 1, count: int = 12) -> str:
    """'{1}\\nmvp1: \\nasps1: ' for every episode."""
    lines = []
    for offset in range(count):
        episode = start + offset
        lines.append(f"{{{offset + 1}}}\nmvp{episode}: \nasps{episode}: ")
    return "\n".join(lines)


def song_list(count: int) -> str:
    return "\n".join(f"{i} - " for i in range(1, count + 1))


def templates(start: int = 1, count: int = 12, songs: int = 12) -> dict:
    return {
        "episodes": episode_blocks(start, count),
        "averageReview": AVERAGE_TEMPLATE,
        "songs": song_list(songs),
    }
