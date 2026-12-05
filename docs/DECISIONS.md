# Decisions

## Made

| Subject | Decision (organiser, 2026-12-05) |
|---|---|
| Code licence | GPL, version 3 or later ([COPYING](../COPYING)) |
| Where style lives | One editable settings file: go ahead, limiting the losses below (plan in [HANDOVER.md](../HANDOVER.md)) |
| Abbreviations | Only the London TMA, to LTMA |

## The settings file: what we lose compared with now

Today style is Python: `render/style.py`, `render/aero_style.py` and `dimensions.py`.

| We lose | How much it matters | What limits it |
|---|---|---|
| Value and use side by side: to see what a number affects you look in two places | Some. The main cost to whoever works on the code | Each setting named for what it draws, with a comment in the file |
| Sums beside the value (one size worked out from another) | Little. There are few | Keep derived sizes in code; the file holds only the inputs |
| Mistakes caught early: a misspelt Python name fails at once, a misspelt setting can be silently ignored | Matters | The build checks the file and stops on an unknown, missing or absurd setting |
| Freedom to change anything: only what has been put in the file can be edited without code | Some | Add settings as you ask for them |
| Reasons recorded next to the code ("organiser, round 3") | Little | Move them to comments in the file |

We lose nothing in the output, in git history (changes get easier to read), or in QGIS Desktop:
you can still experiment there, and numbers are still copied back by hand, but into one file.

Things that stay in Python: which features get which style, label wording and priorities, and
geometry such as airspace bands.

## Still open

**Which of our own rules go in the settings file?** Going ahead with the split below unless you
say otherwise. Rules such as "spot heights need 150 ft of
prominence" or "masts within 1.5 km merge into the tallest" ([HOW_IT_WORKS.md](HOW_IT_WORKS.md)
section 6) could go in the same file, so you edit, rebuild and look instead of asking.

Suggested split:

- **In the file** (appearance and clutter): spot heights, town and village selection, built-up
  areas, woods and lakes, roads, cliffs, power stations, bay and water names.
- **Kept in code** (what is shown as a hazard): which airspace is drawn, height limits, MATZ
  exceptions, wind farms and cables, obstacle and aerodrome merging. A careless value here could
  hide something.
