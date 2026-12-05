# Decisions

## Made

| Subject | Decision (organiser, 2026-12-05) |
|---|---|
| Code licence | GPL, version 3 or later ([COPYING](../COPYING)) |
| Where style lives | One settings file, [settings.yaml](../settings.yaml) (done) |
| Abbreviations | Only the London TMA, to LTMA |

## The settings file: what we lose, and what limits it

| We lose | How much it matters | What limits it |
|---|---|---|
| Value and use side by side: to see what a number affects you look in two places | Some. The main cost to whoever works on the code | Each setting named for what it draws, with a comment in the file |
| Sums beside the value (one size worked out from another) | Little. There are few | Derived sizes stay in code; the file holds only the inputs |
| Mistakes caught early: a misspelt Python name fails at once, a misspelt setting can be silently ignored | Matters | The build stops on an unknown, missing, repeated, wrongly typed or out-of-range setting, naming it. No default values are hidden in code. A test fails if a setting is never read |
| Freedom to change anything: only what is in the file can be edited without code | Some | Add settings as you ask for them |
| Reasons recorded next to the code ("organiser, round 3") | Little | They are comments in the file |

## To confirm

**Which of our own rules are in the settings file.** Done on this split, which you have not
separately confirmed:

- **In the file** (appearance and clutter): spot heights, town and village selection, built-up
  areas, woods and lakes, rivers, coast, foreshore, roads, roundabouts, disused railways, cliffs,
  power stations, bay and water names.
- **Kept in code** (what is shown as a hazard): which airspace is drawn, height limits, MATZ
  exceptions, wind farms and cables, obstacle and aerodrome merging, airspace band widths and
  shapes, the size of the 1 NM site circle. A careless value here could hide something.

Also in code: which feature gets which style, label wording and priorities, white fills and some
fine white edges, and the older comparison sheets.
