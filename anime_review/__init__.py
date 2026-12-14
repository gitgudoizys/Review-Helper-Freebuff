"""Anime review toolkit — modernized core.

Pure, dependency-free modules behind the local web UI:

    models      data shapes for a show and its installments
    legacy      import/export of the old tabulate grid dump (Anime.txt)
    tablefmt    tiny grid-table renderer (replaces the `tabulate` dependency)
    metrics     averages, deviation, bingeability, rewatchability, episodes
    scenes      favourite-scene formatting
    reviews     category reviews, library search, comparison
    builder     the "Table" workflow: scores -> installments -> table
    renamer     episode/subtitle and music file renaming (plan + apply)
    templates   paste templates from the old "Review Formatting" mode
    store       JSON library persistence
"""

__version__ = "2.0.0"
