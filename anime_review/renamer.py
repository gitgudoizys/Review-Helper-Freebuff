"""File renaming: episodes/subtitles, and music tracks from an OST list.

Every action is two steps: *plan* (nothing is touched) and *apply* (renames the
planned pairs). The web UI shows the plan first.
"""

from __future__ import annotations

import re
from pathlib import Path

OST_RE = re.compile(r"OST\s+(\d+(?:\.\d+)?)\s*:\s*(.+?)\s*-\s*([\d.]+/\d+)")
MEDIA_EXT = {".mkv", ".mp4", ".avi", ".webm"}
SUB_EXT = {".srt", ".ass", ".ssa", ".vtt"}
AUDIO_EXT = {".flac", ".mp3", ".ogg", ".m4a", ".wav"}


# -- music -------------------------------------------------------------------
def sanitize(value: str) -> str:
    value = re.sub(r'[\\"/:]+', "-", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_ost_list(text: str) -> tuple[dict[str, tuple[str, str]], list[str]]:
    """'OST 3 : Title - 7.75/10' lines -> {number: (title, rating)}."""
    mapping: dict[str, tuple[str, str]] = {}
    errors: list[str] = []
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        match = OST_RE.match(line.strip())
        if not match:
            errors.append(f"Skipped: {line.strip()}")
            continue
        number, title, rating = match.groups()
        key = str(int(float(number))) if float(number).is_integer() else str(float(number))
        # Only the title needs cleaning: the rating keeps its '/10' suffix.
        mapping[key] = (sanitize(title), rating.strip())
    return mapping, errors


def _music_name(track: str, title: str, rating: str, suffix: str) -> str:
    short = rating[:-3] if rating.endswith("/10") else rating
    if short.endswith("5") and len(short) < 4:
        short += "0"
    numeric = float(track)
    number = f"{int(numeric):02d}" if numeric.is_integer() else f"{numeric:.1f}"
    return f"[{short}] {title}, #{number}{suffix.lower()}"


def plan_music(folder: str, mode: str, ost_text: str) -> dict:
    path = _folder(folder)
    if isinstance(path, dict):
        return path
    mapping, warnings = parse_ost_list(ost_text)
    if not mapping:
        return {"ok": False, "error": "No valid OST lines found. Expected: OST 3 : Title - 7.75/10"}

    files = sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXT)
    if not files:
        return {"ok": False, "error": "No audio files (.flac, .mp3, ...) in that folder."}

    pairs: list[dict] = []
    if mode == "solo":
        items = list(mapping.items())
        if len(files) != len(items):
            warnings.append(f"{len(files)} files vs {len(items)} OST entries; pairing by order.")
        for file, (track, (title, rating)) in zip(files, items):
            pairs.append(_pair(file, _music_name(track, title, rating, file.suffix)))
    else:
        for file in files:
            match = re.match(r"(\d+)", file.name)
            if not match:
                continue
            key = str(int(match.group(1)))
            if key not in mapping:
                continue
            title, rating = mapping[key]
            pairs.append(_pair(file, _music_name(key, title, rating, file.suffix)))

    return {"ok": True, "pairs": pairs, "warnings": warnings, "count": len(pairs)}


# -- episodes ----------------------------------------------------------------
def plan_media(folder: str, show: str, season: int, language: str = "") -> dict:
    path = _folder(folder)
    if isinstance(path, dict):
        return path
    files = sorted(p for p in path.iterdir() if p.is_file())
    video = [f for f in files if f.suffix.lower() in MEDIA_EXT]
    subtitles = [f for f in files if f.suffix.lower() in SUB_EXT]
    if not video and not subtitles:
        return {"ok": False, "error": "No video or subtitle files in that folder."}

    cleaned = sanitize(show)
    prefix = f"[{sanitize(language)}] " if language.strip() else ""
    pairs: list[dict] = []
    for index, file in enumerate(video, start=1):
        pairs.append(_pair(file, f"{cleaned} [{season}x{index:02d}]{file.suffix.lower()}"))
    for index, file in enumerate(subtitles, start=1):
        pairs.append(_pair(file, f"{prefix}{cleaned} [{season}x{index:02d}]{file.suffix.lower()}"))
    return {"ok": True, "pairs": pairs, "warnings": [], "count": len(pairs)}


def apply_plan(pairs: list[dict]) -> dict:
    renamed, skipped, errors = [], [], []
    for pair in pairs:
        source, target = Path(pair["from"]), Path(pair["to"])
        if source == target:
            skipped.append({"from": source.name, "reason": "same name"})
            continue
        if not source.exists():
            errors.append({"from": source.name, "reason": "missing"})
            continue
        if target.exists():
            skipped.append({"from": source.name, "reason": f"target exists: {target.name}"})
            continue
        try:
            source.rename(target)
            renamed.append({"from": source.name, "to": target.name})
        except OSError as exc:
            errors.append({"from": source.name, "reason": str(exc)})
    return {"ok": True, "renamed": renamed, "skipped": skipped, "errors": errors}


def _folder(folder: str) -> Path | dict:
    raw = (folder or "").strip().strip('"').strip("'")
    if not raw:
        return {"ok": False, "error": "Enter a folder path."}
    path = Path(raw).expanduser()
    if not path.is_dir():
        return {"ok": False, "error": f"Not a folder: {raw}"}
    return path


def _pair(source: Path, name: str) -> dict:
    return {"from": str(source), "to": str(source.with_name(name)), "old": source.name, "new": name}
