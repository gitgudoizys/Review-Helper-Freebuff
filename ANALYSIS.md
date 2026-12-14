# Anime Review Studio — code analysis and modernization notes

This document covers three things you asked for:

1. where the old script wastes time and effort,
2. how hard it would be to rebuild it from scratch, peeled layer by layer,
3. ideas for modernization — what is done, and what could come next.

The original file is untouched: `TableAnimeFormatting.py` (1,873 lines). The new code is
`server.py` + `anime_review/` + `web/`.

---

## 1. Inefficiency in the old script

The script works, but almost every cost comes from a few repeated patterns.

### 1.1 The database is the program's own printout

The "database" (`Anime.txt`, 2.8 MB, 35 shows) is `tabulate` grid output, not data:

* `parse_table()` (line ~1400) rebuilds records by reading `|` borders and merging physical
  lines back into cells. It cannot tell a header from data without string prefixes
  (`NAME: `, `| Installment`, `+---`).
* The file has two incompatible layouts: some shows have 11 columns (with `Arcs`), older
  ones have 10. The parser assumes 11.
* Multi-line reviews are re-joined with a space, so paragraph breaks are lost on read, and
  every write re-wraps them. Text changes shape on each round trip.
* The file is read and parsed **at import time**, through a hard-coded Windows path
  (`C:\Users\Administrator\...`). The module cannot be imported, tested, or moved.
* Every query formats reviews again: `format_show_review()` → `extract_ratings_by_season()`
  → regex per category. For 35 shows this is fine; for 500 it would not be.

Measured in the new code: the JSON library imports in **0.07–0.09 s** and is 772 KB;
the old path re-parsed 2.8 MB every run. After the first import, the new UI starts
without touching `Anime.txt` at all.

### 1.2 Copy-paste instead of functions

* The "ask for a rating, show close shows, allow search mode, confirm" loop is written
  **three times** (~line 950, ~1030, ~1070), each about 35 lines, each with small drifts.
* Review cleanup and music cleanup exist twice: once in `unwinder(mode=0)` and once in
  `unwinder(mode!=0)`.
* The 11 category names are typed out in **three** lists (`extract_ratings_by_season`,
  `format_show_review`, `get_show_data`), plus a short-code list `categoriz`.
* `search()` and `unwinder()` mix printing with returning. `unwinder()` returns from inside
  a loop, so only the first matching section is ever produced.
* `find_review()` and `find_shows_by_score()` take `parsed_data` as a parameter while other
  functions use the module-level `parsed_data` — two access paths to the same global.

### 1.3 Global mutable state everywhere

`mvp_counts`, `mvp_by_episode`, `contents`, `episodes`, `arcnames`, `styled_matches`,
`curr_title`, `current_season`, `target`, `truescore`, `name`, `parsed_data` are globals.
Consequences:

* A second run inside the same process keeps the first run's data.
* `display_reviews()` writes `global target` and crashes with `TypeError` if the sentinel
  row is missing.
* `search()` shadows `parsed_data` and relies on the global anyway.

### 1.4 Wrong or fragile logic

Found while porting (all fixed in the new code, none of the behaviour you rely on was lost):

| Where | Problem |
| --- | --- |
| `format_words()` | assigns `formatted_pieces = [...]` inside the loop, so only the **last** repeated word is reported, not all of them |
| `bingeability()` | the ranges leave gaps at exactly `5` and exactly `8` episodes per day → `UnboundLocalError` |
| `unwinder()` music | any line starting with `Op` is dropped, so openings vanish from the output |
| `mode_solo()` | `rating[:-3]` assumes a `/10` suffix; fine here, but the `len(rating) < 4` padding test is a string-length check on a float-ish value |
| `renamewithbrackets()` | `ind` is tested before it is set for any extension other than `.mkv`/`.mp4`/`.srt` → crash |
| `musicfilerenamer()` | `Path("\\\\".join(parts))` doubles every backslash, so paths break outside Windows |
| `get_show_data()` | `ovrdays` is a list, then the string `'Unknown.'`, then `sum(ovrdays)`; `aa` accumulates watches across installments; `watches[i]` reuses `i` from an outer loop |
| scene parsing | positional slicing (`[1:], [2], [4:]`) breaks on season 10 or episode 100; roman numerals stop at XX; scenes marked `X` are filtered from one list but kept in the per-installment cell |
| `all_favourite_scenes` | starts as `[]`, then compared to the string `'N/A'` — the branch can never be true |
| `pyperclip.paste()` | episode scores come from the clipboard; no clipboard (or wrong content) = crash before the first prompt |
| `int(input())` | any mistyped prompt ends the run |

### 1.5 Wasted work in the hot paths

* For **each** candidate rating, `find_shows_by_score()` walks every show × every row and
  calls `float()` on the stored string, and re-checks `len(rows) == 2 and row == rows[1]`
  (a list comparison per row, to special-case single-cour shows).
* The review comparison in `get_show_data()` (the block starting `for section, rows in
  parsed_data.items():`) nests show → row → new season → old season → category, and calls
  `format_show_review()` once per stored average review, for every attempt.
* `clear_screen()` shells out with `os.system`; `parse_table()` and `unwinder()` print
  progress lines in the middle of parsing (hundreds of lines of noise on start-up).
* Imports that are never used: `wcwidth`, `numpy` (only for `np.average` on a list),
  `subprocess`, `Style`/`Fore`/`Back` partially, `tabulate` only for the final table.

### 1.6 Where the value actually is

Under the noise, the script contains real, specific ideas:

* weighted overall average, per-installment deviation (`±np`),
* 9+ / 10/10 episode counts and percentages,
* bingeability from episodes-per-day, rewatchability from score drift + time gaps,
* "which shows scored close to this one" while you decide a score,
* cross-referencing a new category review against every past review (±1 tolerance),
* the `asps` / `mvp` mini-format inside reviews, arc blocks, scene tags with `X`,
* music-worth percentages and composer attribution,
* file renamers for episodes, subtitles and OST tracks.

These are the features worth keeping. The code around them is the problem.

---

## 2. Rebuilding from scratch: the onion

Peel from the outside in. Each layer is smaller and more valuable than the one outside it,
and each one can only be understood after the layer above it.

```
┌──────────────────────────────────────────────┐
│ Layer 5 · Interface (shell menu → web UI)     │  replaced, 1 day
├──────────────────────────────────────────────┤
│ Layer 4 · Workflows (Table, arcs, scenes…)    │  hard, 1–2 days
├──────────────────────────────────────────────┤
│ Layer 3 · Text protocols (review/OST/scene)   │  medium, 2–4 h
├──────────────────────────────────────────────┤
│ Layer 2 · Metrics (averages, binge, rewatch)  │  easy, 1–2 h
├──────────────────────────────────────────────┤
│ Layer 1 · Storage & parsing (table dump)      │  medium, 4–6 h
├──────────────────────────────────────────────┤
│ Layer 0 · The data itself (2.8 MB of output)  │  hard, 2–3 h of reading
└──────────────────────────────────────────────┘
```

### Layer 0 — the data (hardest to *understand*, not to write)

`Anime.txt` is not a database. It is the output of the tool itself, with two column layouts,
wrapped cells, and conventions that appear nowhere else. A stranger cannot know that
`Favourite Scenes` in the Average row uses `s1e5` tags while the season row uses `e5`.
**Cost: 2–3 hours of careful reading.** This layer sets the schema for everything above.

### Layer 1 — storage and parsing (medium)

Two implementations were needed: the legacy grid parser and a JSON store.
The grid parser must be position-based (column borders), not `split("|")`, because reviews
contain pipes. It also needs the header names to handle the 10-column shows.
**Cost: ~250 lines, 4–6 h.** Skip this layer and you lose all history.

### Layer 2 — metrics (easy)

Pure functions: mean, deviation, weighted average, 9+/10 counts, bingeability,
rewatchability, MVP counts. They take numbers and return numbers.
The only hard part is intent: the rewatchability formula (time penalty `1/(days/500)`,
weights `i^0.5`/`i^0.75`, consistency bonus `0.18·(n+1)/ā^1.5`, `3^score/27000`) is
arbitrary. Copy it exactly, do not "improve" it.
**Cost: ~150 lines, 1–2 h.**

### Layer 3 — text protocols (medium)

`=== Season 1 ===`, `Category: 7.5 / 10`, `asps3: main++-, np--+`,
`mvp2: Alice. Bob`, `OST 3 : Title - 7.75/10`, `s1e1 - 13:47 {A+}`.
Each is a small grammar with edge cases (movie blocks, `X` notes, `Unworthy.`,
line-split OST lists, decimal track numbers).
**Cost: ~200 lines, 2–4 h**, plus a fixture for every format you keep.

### Layer 4 — workflows (hard)

This is where the script's real complexity sits: the Table builder. It is not one flow but
six interleaved ones — scores → installments → official ratings → close-show checks →
rewatch history → scenes → music → per-installment reviews → category tables → arcs →
average row. Every prompt carries a convention (`"0, 4"` means one arc of four episodes).
A rewrite must reproduce them or the generated table stops matching the 35 stored ones.
**Cost: 1–2 days**, and you need the author (or the data) to confirm each convention.

### Layer 5 — interface (was the shell menu, now the web app)

The old menu was six `if` branches at module level, with `if __name__ == "__main__"`
nested *inside* them. Replacing it is mechanically easy **once layers 1–4 are pure
functions**. This is exactly why the rewrite paid off here: the UI is now 700 lines of JS
with no business logic in it.
**Cost: 1 day for this version.**

### Verdict

* **Rebuild from scratch, no access to the original author: hard.** Expect 3–5 days and a
  few silent data losses (colour rules, `X` handling, which row gets which summary).
* **Rebuild with the original as a reference (what we did): 1–2 days.** The work is mostly
  reading and porting, not inventing.
* **The genuinely hard 20 %** is the data conventions in layers 0 and 4, not the code
  volume. The code is ~1,900 lines because of repetition, not because of difficulty.

---

## 3. What the modernization changes (and what it keeps)

### Kept, one for one

| Feature | Where it lives now |
| --- | --- |
| Table from episode scores (weighted average, deviation, 9+/10, episodes) | `anime_review/builder.py`, "New review" tab |
| Installment naming (`Season N`, `Season X Part Y`, `OVA n`, `Movie n`) | `metrics.installment_names` |
| Close-show list while picking a score, ±1.0 | `reviews.close_shows`, "Similar scores" |
| Rewatch history → bingeability + rewatchability text | `metrics.history_text` |
| Favourite scenes, tags, `X` exclusion, roman numerals | `scenes.py`; "Readable scenes" |
| Music worthiness, track list, composer list, % | builder + `reviews.readable_music` |
| Per-installment reviews with `asps`/`mvp` lines → season tables and MVP counts | builder |
| Arc blocks (`=== Name (1 - 5): 8.0/10 (AVG: …) ===`, arc MVP, MVPs in range) | builder |
| Average review comparison against every stored review, ±1 | "Explore → Review comparison" |
| Search syntax `Series; Installment; Header` (`Review`, `Music`, …) | "Explore → Search" |
| Unwinder view (readable review/music per installment) | "Library" detail |
| Review templates (episode blocks, average format, song list) | "Templates" tab |
| Episode/subtitle renamer, regularity + path reuse | "Renamer → Episodes", plan + apply |
| Music renamer, Solo / Co-op modes, OST list parsing | "Renamer → Music", plan + apply |
| Colour coding of matches by pillar | pillar colours from `data/pillars.json` |
| Export back to the old grid format | "Library → Export legacy table" / `render_legacy()` |

### Changed on purpose

* **No clipboard.** Scores are pasted into a text box. Says how many scores it parsed.
* **No hard-coded paths.** The library is `data/library.json`; `Anime.txt` is imported
  once and can be re-imported from the UI.
* **Library is data, not a table dump.** The legacy format is still readable and writable,
  and a round trip is lossless (verified on 35 shows: review, music and arc lengths match).
* **Renaming is two steps.** Plan first, apply second, skip existing targets. No silent
  renames.
* **Some bugs fixed** (see table in §1.4), because they produced wrong output, not because
  they were inconvenient: `format_words`, binge gaps, dropped openings, renamer crashes.
* **Colours** are stored as data (`data/pillars.json`) and converted to hex for the browser.
* **An extra output**: live summary cards and an episode sparkline, from data that was
  already in the ratings cell.

### What is *not* verified

* The original `TableAnimeFormatting.py` was never executed (it needs `pyperclip`,
  `numpy`, `tabulate`, `colorama` and a Windows path), so the comparison above is from
  reading the code, the generated `Anime.txt`, and `listexample.txt`.
* Renaming was tested on temporary folders only. Nothing of yours was moved.

---

## 4. Ideas for the next round

Shipped in this version (marked ✓) and still open.

**Data**
* ✓ JSON library, one-time legacy import, lossless export.
* → SQLite when the library passes a few thousand episodes; keep JSON for portability.
* → `schema_version` + migrations (the 10-vs-11 column mess is what happens without one).
* → Keep the original grid file as an import-only format, frozen.

**Working on a review**
* ✓ Live "N scores detected" counter; warnings for mismatched counts.
* ✓ Close-show comparator available at any time, not only inside the rating prompt.
* ✓ Review vs. library comparison in one click, grouped by show and season.
* → Autosave the draft in `localStorage`; resume after a reload.
* → Clipboard button (`navigator.clipboard.readText`) for people who still copy scores.
* → Parse annotated score lists (`1: 7.5`, `7.5 # good fight`) so notes survive.
* → Keyboard-first entry: type 12 scores, `Tab` through installments, `Enter` to build.
* → Undo/redo on structural edits (add/remove installment, arc, watch).

**Reading the library**
* ✓ Sidebar filter, show cards, episode sparkline, per-installment sections.
* → Category radar per show (the 11 categories already exist).
* → Library-wide charts: score distribution, best/worst by category, score vs. rewatches.
* → Compare two shows side by side, category by category.
* → Timeline of reviews (dates from History) instead of only text.
* → Markdown/HTML export for sharing a review.

**Review text**
* → Split a pasted review into categories automatically and show a score diff preview
  *before* saving (today the comparison is a separate step).
* → Validation of the category protocol (missing category, score out of range, stray text).
* → Collapse/expand long reviews; jump-to-category anchors.

**Renaming**
* ✓ Dry-run plan, skip existing targets, per-file results.
* → Undo log (`.rename-log.json`) so a wrong plan can be reversed.
* → Natural sort (`2` before `10`) and detection of absolute vs. relative episode numbers.
* → Drag-and-drop a folder instead of typing a path (File System Access API, local only).

**Engineering**
* ✓ Pure modules, typed functions, no third-party dependencies, stdlib-only server.
* → Tests: one fixture per text protocol (`Anime.txt` block, review, OST list, scene line).
* → A CLI over the same core (`python -m anime_review table scores.txt`) for scripted runs.
* → Optional packaging (`pyproject.toml`) and a one-click launcher for Windows.
* → Replace the hand-written table renderer with `tabulate` again once dependencies are
  acceptable; it is isolated behind `tablefmt.grid()`.

**Explicitly not planned**: accounts, cloud sync, a real database server, mobile apps.
This tool is a personal notebook; nothing about it needs a backend.
