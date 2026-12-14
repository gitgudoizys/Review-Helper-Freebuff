"""The 'Table' workflow: episode scores in, finished review + table out."""

from __future__ import annotations

import re

from .legacy import render_show
from .metrics import (
    bingeability,
    calc_days,
    deviation,
    format_words,
    history_text,
    installment_names,
    mean,
    mvp_in_range,
    mvp_totals,
    nine_plus_episodes,
    parse_mvp_lines,
    parse_scores,
    perfect_episodes,
    weighted_average,
)
from .models import COLUMNS, Installment, Show, parse_score
from .reviews import SHORT_CATEGORIES
from .scenes import Scene, format_scenes, parse_scenes, scenes_by_installment
from .tablefmt import grid


def _count(plus: int, minus: int) -> str:
    if plus == 0 and minus == 0:
        return "/"
    if plus == 0:
        return f"/{minus}"
    if minus == 0:
        return f"{plus}/"
    return f"{plus}/{minus}"


def parse_category_lines(text: str) -> dict[int, dict[str, list[int]]]:
    """'asps3: main++-, np--+' lines -> per-episode plus/minus counts."""
    episodes: dict[int, dict[str, list[int]]] = {}
    for line in (text or "").splitlines():
        if not line.lower().startswith("asps") or ":" not in line:
            continue
        tag, ratings = line.split(":", 1)
        digits = "".join(filter(str.isdigit, tag))
        if not digits:
            continue
        episode = int(digits)
        bucket = episodes.setdefault(episode, {c: [0, 0] for c in SHORT_CATEGORIES})
        for token in ratings.split(","):
            match = re.match(r"\s*([a-zA-Z]+)([+\-]+)", token)
            if not match:
                continue
            category = match.group(1).lower()
            if category in bucket:
                bucket[category][0] += match.group(2).count("+")
                bucket[category][1] += match.group(2).count("-")
    return episodes


def category_tables(episodes: dict[int, dict[str, list[int]]], boundaries: list[int]) -> list[dict]:
    tables = []
    for index in range(len(boundaries) - 1):
        start, end = boundaries[index] + 1, boundaries[index + 1]
        numbers = sorted(e for e in episodes if start <= e <= end)
        if not numbers:
            continue
        rows = []
        totals = {c: [0, 0] for c in SHORT_CATEGORIES}
        for episode in numbers:
            row = [f"asps{episode}"]
            for category in SHORT_CATEGORIES:
                plus, minus = episodes[episode][category]
                row.append(_count(plus, minus))
                totals[category][0] += plus
                totals[category][1] += minus
            rows.append(row)
        rows.append(["OVR"] + [_count(*totals[c]) for c in SHORT_CATEGORIES])
        tables.append(
            {
                "label": f"Season {index + 1} (episodes {start} to {end})",
                "text": grid(["Episode"] + SHORT_CATEGORIES, rows),
            }
        )
    return tables


def _arc_text(arc: dict, by_episode: dict[int, list[str]], scores: list[float]) -> str:
    start, end = int(arc.get("start") or 1), int(arc.get("end") or 1)
    arc_scores = scores[max(start - 1, 0):end]
    average = round(mean(arc_scores), 2) if arc_scores else 0.0
    rating = parse_score(arc.get("rating"))
    rating = average if rating is None else rating
    return (
        f"=== {arc.get('name') or 'Arc'} ({start} - {end}): {rating}/10 (AVG: {average}) ===\n"
        f"Official MVP of the arc: {arc.get('mvp', '')}.\n"
        f"{mvp_in_range(by_episode, start, end)}\n"
        f"{arc.get('review', '')}\n"
    )


def _clean_tag(scene: Scene) -> str:
    tail = f"{scene.time} {{{scene.note}}}"
    if scene.kind == "part":
        return f"s{scene.season}p{scene.part}e{scene.episode} - {tail}"
    if scene.kind in ("ova", "movie"):
        return f"{scene.kind}{scene.season}e{scene.episode} - {tail}"
    return f"s{scene.season}e{scene.episode} - {tail}"


def build(payload: dict) -> dict:
    """Turn the builder payload into a full report, table and warnings."""
    warnings: list[str] = []
    name = (payload.get("name") or "").strip() or "Untitled"
    scores = parse_scores(payload.get("scores", ""))
    raw_installments = payload.get("installments") or []
    if not raw_installments:
        return {"ok": False, "error": "Add at least one installment."}

    types = [item.get("type") or "Season" for item in raw_installments]
    names = installment_names(types)
    episodes = [int(item.get("episodes") or 0) for item in raw_installments]
    boundaries = [0]
    for value in episodes:
        boundaries.append(boundaries[-1] + value)
    total_episodes = boundaries[-1]
    if total_episodes <= 0:
        return {"ok": False, "error": "Episode counts must be greater than zero."}

    if len(scores) < total_episodes:
        warnings.append(
            f"{len(scores)} episode scores for {total_episodes} episodes; missing ones count as 5.5."
        )
    elif len(scores) > total_episodes:
        extra = len(scores) - total_episodes
        warnings.append(f"{extra} extra score{'s are' if extra > 1 else ' is'} ignored.")

    scenes, scene_errors = parse_scenes(payload.get("scenes", ""))
    warnings.extend(scene_errors)
    grouped_scenes = scenes_by_installment(scenes)

    by_episode: dict[int, list[str]] = {}
    for item in raw_installments:
        for episode, people in parse_mvp_lines(item.get("review", "")).items():
            by_episode.setdefault(episode, []).extend(people)

    show = Show(name=name)
    official: list[float] = []
    music_lines_total = 0
    days_total: list[int] = []
    rewatch_count = sum(int(item.get("rewatches") or 0) for item in raw_installments)

    for index, item in enumerate(raw_installments):
        start, end = boundaries[index], boundaries[index + 1]
        slice_ = scores[start:end]
        if len(slice_) < episodes[index]:
            slice_ = slice_ + [5.5] * (episodes[index] - len(slice_))
        average = round(mean(slice_), 2)
        deviation_value = deviation(slice_)
        official_score = parse_score(item.get("officialScore"))
        official.append(average if official_score is None else official_score)

        review = item.get("review", "") or ""
        review_clean = "\n".join(
            line for line in review.splitlines()
            if not line.lower().startswith(("mvp", "asps"))
        ).strip()

        music = item.get("music") or {}
        worthy = (music.get("worthy") or "").strip().lower()
        if worthy.startswith("y"):
            music_cell = (music.get("lines") or "").strip()
            music_lines_total += len([l for l in music_cell.splitlines() if l.strip()])
        else:
            music_cell = "Unworthy."

        watch = item.get("watch") or {}
        history = history_text(episodes[index], watch)
        days = calc_days((watch.get("start") or "").strip(), (watch.get("end") or "").strip())
        if days and days > 0:
            days_total.append(days)

        arcs = [a for a in (item.get("arcs") or []) if (a.get("name") or "").strip()]
        arc_text = "\n".join(_arc_text(a, by_episode, slice_) for a in arcs)

        show.installments.append(
            Installment(
                name=names[index],
                score=f"{official[-1]}/10",
                episodes=episodes[index],
                ratings=f"{average}, {slice_}\n+-{deviation_value}p\n",
                arcs=arc_text,
                nine_plus=str(nine_plus_episodes(slice_)),
                ten=str(perfect_episodes(slice_)),
                music=music_cell,
                scenes=", ".join(grouped_scenes.get(names[index], [])),
                review=review_clean,
                history=history,
            )
        )

    weighted = weighted_average(official, episodes)
    final_score = parse_score(payload.get("finalScore"))
    if final_score is None:
        final_score = weighted

    total_nine = sum(len(nine_plus_episodes(scores[a:b])) for a, b in zip(boundaries, boundaries[1:]))
    total_ten = sum(len(perfect_episodes(scores[a:b])) for a, b in zip(boundaries, boundaries[1:]))
    percent_nine = round(total_nine / total_episodes * 100)
    percent_ten = round(total_ten / total_episodes * 100)

    music = payload.get("music") or {}
    total_music = int(music.get("total") or 0)
    composers = (music.get("composers") or "").strip()
    if music_lines_total and total_music:
        music_summary = f"{music_lines_total}/{total_music} worthy, or {round(music_lines_total * 100 / total_music, 2)}%."
    elif music_lines_total:
        music_summary = f"{music_lines_total} worthy tracks."
    else:
        music_summary = "Unworthy."

    formatted_scenes = format_scenes(name, scenes)
    scene_tags = [_clean_tag(s) for s in scenes if s.note != "X"]

    if days_total:
        days_sum = sum(days_total)
        per_day = total_episodes / days_sum if days_sum else 0
        average_history = (
            f"Days spent: {days_sum}\n"
            f"{bingeability(per_day)} ({round(per_day, 2)} episodes per day)\n"
            f"Number of rewatches: {rewatch_count}"
        )
    else:
        average_history = "No information available."

    ranking = [str(r).strip() for r in (payload.get("arcRanking") or []) if str(r).strip()]
    if ranking:
        mvp_counter = mvp_totals(by_episode)
        mvps = "\n".join(f"- {n}: {c}" for n, c in mvp_counter.most_common()) or "- No MVPs recorded."
        arcs_average = (
            "** Arcs **\n"
            + "\n".join(f"{i + 1}. {r}" for i, r in enumerate(ranking))
            + f"\n\n** MVPs: **\n- Official MVP: {payload.get('showMvp', '')}\n"
            + f"- Official MVPs by count: {format_words(list(mvp_counter))}\n"
            + f"- MVPs by count:\n{mvps}"
        )
    else:
        arcs_average = "No information available."

    show.installments.append(
        Installment(
            name="Average",
            score=f"{final_score}/10",
            episodes=total_episodes,
            ratings=f"{weighted}/10",
            arcs=arcs_average,
            nine_plus=f"{total_nine}/{total_episodes} ({percent_nine}%)",
            ten=f"{total_ten}/{total_episodes} ({percent_ten}%)",
            music=f"{music_summary}\nComposers: {composers or 'Irrelevant.'}",
            scenes=", ".join(scene_tags) if scene_tags else "N/A",
            review=(payload.get("averageReview") or "").strip(),
            history=average_history,
        )
    )
    show.rating = f"{final_score}/10"

    category_map: dict[int, dict[str, list[int]]] = {}
    for item in raw_installments:
        category_map.update(parse_category_lines(item.get("review", "")))

    return {
        "ok": True,
        "show": show.to_dict(),
        "table": render_show(show),
        "warnings": warnings,
        "summary": {
            "weightedAverage": weighted,
            "finalScore": final_score,
            "episodes": total_episodes,
            "installments": len(raw_installments),
            "ninePlus": total_nine,
            "perfect": total_ten,
            "days": sum(days_total) if days_total else None,
            "music": music_summary,
            "meanScore": round(mean(scores), 2) if scores else 0,
            "deviation": deviation(scores),
        },
        "categoryTables": category_tables(category_map, boundaries),
        "formattedScenes": formatted_scenes,
        "columns": COLUMNS,
    }
