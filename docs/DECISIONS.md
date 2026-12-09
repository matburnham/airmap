# Decisions

## Made

| Subject | Decision (organiser, 2026-12-05) |
|---|---|
| Code licence | GPL, version 3 or later ([COPYING](../COPYING)) |
| Where style lives | One settings file, [settings.yaml](../settings.yaml) (done) |
| Abbreviations | The London TMA to LTMA (the only airspace one); "RAILWAY STATION" in a VRP name to "RLWY STN" (2026-12-09) |
| Trust in published data (2026-12-08) | The AIP is regulated and assumed right. The build checks that *we read it correctly* (counts, units, box, another source agreeing, e.g. MATZ centre against its aerodrome within 2 km), not that this cycle equals the last. No new snapshot records of a checked cycle; reasons and the limits it leaves in [SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md). Existing records (`airspace_areas.json`, `vrp_positions.json`, `coast_checked.yaml`) kept; whether to keep them is open |

## Open: making it available to others

Nothing is decided. PLAN has a command line for v1, then national tiles and a viewer, then a web
frame picker, and section 9 to be revisited before wider publication. Possible steps, in order:

| Step | What others get | Needed first |
|---|---|---|
| 1. Share PDFs | Ready-made sheets | A printed sheet measured; airspace checked against the AIP; the safety review ([task B](archive/OPUS_TASK.md)) |
| 2. Others run it | The code from GitHub (GPL) | A rebuild on a clean machine, and on the next AIRAC cycle; install notes; a try on Windows; CONTRIBUTING.md |
| 3. A web service | Pick a frame, download a sheet | Hosting, a way to rebuild each cycle, and an answer on responsibility for accuracy (NATS terms place it on the publisher) |

A slippy map and QGIS address: options and recommendations are in [WEB.md](WEB.md); decided so far: zoom 12 is enough for now, raster tiles (organiser: "I think I agree"), and about 5 GB on a server for PDFs is acceptable. A region is now built for a Dokploy server ([deploy/README.md](../deploy/README.md)), not yet deployed.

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
