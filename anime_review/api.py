"""JSON API used by the web UI (no framework, plain dicts in and out)."""

from __future__ import annotations

import json
from pathlib import Path

from . import builder, renamer, templates
from .legacy import render_legacy
from .metrics import parse_scores
from .models import Show
from .reviews import close_shows, compare_review, library_search, show_reviews
from .legacy import parse_legacy
from .store import DEFAULT_LEGACY, Library


class Api:
    def __init__(self, library: Library, legacy_path: Path | None = None):
        self.library = library
        self.legacy_path = legacy_path or DEFAULT_LEGACY

    # -- library -----------------------------------------------------------
    def library_list(self, _: dict) -> dict:
        return {"ok": True, "shows": self.library.summary(), "count": len(self.library.shows)}

    def show_detail(self, params: dict) -> dict:
        name = params.get("name", "")
        show = self.library.get(name)
        if not show:
            return {"ok": False, "error": f"No show named '{name}'."}
        return {
            "ok": True,
            "show": show.to_dict(),
            "views": show_reviews(show),
        }

    def save_show(self, body: dict) -> dict:
        show = Show.from_dict(body.get("show") or {})
        if not show.name.strip():
            return {"ok": False, "error": "The show needs a name."}
        self.library.put(show)
        path = self.library.save()
        return {"ok": True, "saved": str(path), "count": len(self.library.shows)}

    def import_legacy(self, body: dict) -> dict:
        text = body.get("text")
        if not text:
            if not self.legacy_path.exists():
                return {"ok": False, "error": f"Legacy file not found: {self.legacy_path}"}
            text = self.legacy_path.read_text(encoding="utf-8", errors="replace")
        shows = parse_legacy(text)
        if not shows:
            return {"ok": False, "error": "No NAME: blocks found in that text."}
        if body.get("merge"):
            for show in shows:
                self.library.put(show)
        else:
            self.library.shows = shows
        self.library.save()
        return {"ok": True, "imported": len(shows), "count": len(self.library.shows)}

    def export_legacy(self, _: dict) -> dict:
        return {"ok": True, "text": render_legacy(self.library.shows)}

    # -- review tools ------------------------------------------------------
    def build(self, body: dict) -> dict:
        return builder.build(body)

    def search(self, body: dict) -> dict:
        query = (body.get("query") or "").strip()
        if not query:
            return {"ok": False, "text": "Type a query first."}
        return library_search(self.library, query)

    def compare(self, params: dict) -> dict:
        raw = params.get("score")
        try:
            score = float(str(raw).split("/")[0])
        except (TypeError, ValueError):
            return {"ok": False, "error": "Enter a numeric score."}
        threshold = float(params.get("threshold") or 1.0)
        rows = close_shows(self.library, score, threshold)
        return {"ok": True, "score": score, "threshold": threshold, "rows": rows}

    def compare_review(self, body: dict) -> dict:
        text = body.get("text") or ""
        if "===" not in text:
            return {
                "ok": False,
                "error": "Paste a review with '=== Season 1 ===' blocks to compare.",
            }
        groups = compare_review(self.library, text, float(body.get("tolerance") or 1.0))
        return {"ok": True, "groups": groups, "count": len(groups)}

    def templates(self, body: dict) -> dict:
        return {
            "ok": True,
            **templates.templates(
                int(body.get("start") or 1),
                int(body.get("count") or 12),
                int(body.get("songs") or 12),
            ),
        }

    # -- renamers ----------------------------------------------------------
    def music_plan(self, body: dict) -> dict:
        plan = renamer.plan_music(body.get("folder", ""), body.get("mode", "solo"), body.get("ost", ""))
        if body.get("apply") and plan.get("ok"):
            plan["result"] = renamer.apply_plan(plan["pairs"])
        return plan

    def media_plan(self, body: dict) -> dict:
        plan = renamer.plan_media(
            body.get("folder", ""),
            body.get("show", ""),
            int(body.get("season") or 1),
            body.get("language", ""),
        )
        if body.get("apply") and plan.get("ok"):
            plan["result"] = renamer.apply_plan(plan["pairs"])
        return plan

    # -- misc --------------------------------------------------------------
    def legend(self, _: dict) -> dict:
        path = Path(__file__).resolve().parent.parent / "data" / "legend.json"
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            items = []
        return {"ok": True, "items": items}

    def parse_scores(self, body: dict) -> dict:
        scores = parse_scores(body.get("scores", ""))
        return {
            "ok": True,
            "scores": scores,
            "count": len(scores),
            "mean": round(sum(scores) / len(scores), 2) if scores else 0,
        }
