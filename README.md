# Anime Review Studio

A personal tool to write anime reviews and build the review table.

The old version was one Python file that ran in the shell (`TableAnimeFormatting.py`).
This version is a small local web app. It has no outer dependencies: Python 3.9 or newer
is all you need.

Read [ANALYSIS.md](ANALYSIS.md) for the study of the old code, the rebuild layers and
the plan for the next round.

## Run it

### Windows

1. Install Python 3.9 or newer from <https://www.python.org/downloads/>.
   Tick **Add python.exe to PATH** in the installer.
2. Open the folder.
3. Double-click `run.bat`.

### macOS and Linux

```bash
./run.sh
```

If the file is not executable, run `chmod +x run.sh` one time.

### Any system, by hand

```bash
python3 server.py
```

Then open <http://127.0.0.1:3000>. The browser opens by itself on most systems.
Stop the server with `Ctrl+C`.

Options:

| Setting | Default | Meaning |
| --- | --- | --- |
| `PORT` | `3000` | Port to use. `PORT=8080 python3 server.py` |
| `HOST` | `127.0.0.1` | Use `0.0.0.0` to let other machines on your network connect. |
| `OPEN_BROWSER` | `1` | Set to `0` to stop the automatic browser start. |

## Your data

* `data/library.json` is your library. It is made one time from `Anime.txt` (the old
  table dump) when you first start the app.
* `data/library.json` is not in git: it is your own data.
* `Anime.txt` stays untouched. Use **Library → Export legacy table** to write the old
  format again, or **Import legacy table** to read a file in that format.
* `data/pillars.json` holds the colours. `data/legend.json` holds the colour names.
* To use another data file, copy the folder and run the app from there.

Back up `data/library.json` from time to time. It is the only copy of your reviews.

## What is in the app

| Tab | What it does |
| --- | --- |
| **Library** | All shows, filter, scores, sparkline, full detail, export and import. |
| **New review** | Paste episode scores, then fill installments, ratings, history, arcs, scenes and music. Gives the table, category tables and readable scenes. |
| **Explore** | Search (`Show; Installment; Header`), close-score comparator, review comparison. |
| **Renamer** | Plan and apply file renames for episodes, subtitles and OST tracks. |
| **Templates** | Copy-ready text blocks for reviews, average rows and OST lists. |

## Files

```
server.py                 start here: server, routes, static files
anime_review/             the core, one module per job
  models.py               data classes
  legacy.py               read and write the old grid table
  store.py                JSON library, first import
  tablefmt.py             table renderer (replaces tabulate)
  metrics.py              averages, bingeability, rewatchability
  scenes.py               scene tags and notes
  reviews.py              review text, close shows, music
  builder.py              the New review workflow
  renamer.py              file renamers
  templates.py            text templates
  api.py                  JSON API handlers
web/                      the interface (HTML, CSS, JS, no build step)
data/                     colours, legend, your library
Anime.txt                 old table dump, source of the first import
TableAnimeFormatting.py   the original script, kept as a reference
```

## Notes

* The app listens on your own machine only (`127.0.0.1`). It is not on the internet.
* Renaming always shows a plan first. Nothing moves until you press **Apply**.
* The old script needed the clipboard for scores. Now you paste the scores into a box.
