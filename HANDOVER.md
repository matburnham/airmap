# Handover: where to pick up

Written 2026-12-05, after the first printed sheet. [PLAN.md](PLAN.md) is the full record (7.5); this file is the plan for the next session. To start one: "Continue with HANDOVER.md", plus any review notes. Earlier handovers are in git (`git log -p HANDOVER.md`).

## Where we are

- Phases 0–2 done. The printed Solent sheet had rulers the right size and lined up over the real chart (organiser). Phase 3 round 8 reviewed in part. Phase 4 started: `airmap sheet`.
- Since that print: aerodrome and disused circles doubled, **not yet reviewed**.
- 157 tests pass. QGIS 4.4.0 (`airmap-toolchain:2`). GPL-3.0-or-later.
- `build/sheet/solent.pdf` and the review squares in `build/chart/` are current with the code.

## For the organiser (nothing below is answered yet)

1. Look at the larger airfield circles on `build/sheet/solent.pdf`. Should the heliport circle grow too?
2. Dashed lines: which did you mean? No airspace boundary on the Solent sheet is dashed; disused aerodrome circles and dismantled railways are.
3. Web map: read [docs/WEB.md](docs/WEB.md). Go ahead with a large region built in blocks and a minimal viewer?
4. From round 8: ATZs at Lee-on-Solent; SOLENT CTA 3500' and FARNBOROUGH CTA named inside.
5. Confirm the split of rules between `settings.yaml` and the code, and how far to go in making this available to others ([docs/DECISIONS.md](docs/DECISIONS.md)).

## Earlier answers worth keeping

- Coast hand traces and the hand-drawn Solent lettering are now general rules. Still special: "LTMA" (confirmed) and [reference/matz_overrides.yaml](reference/matz_overrides.yaml) (AIP free text). Also hand-set: the boxes excluding Northern Ireland, the Isle of Man and the Channel Islands (`airmap/aero/gb.py`); an empty NOTAM override list.
- Whether the GitHub repository is public has not been checked (it matters for GitHub Pages).

## Next work

Start with any review. Otherwise, in the order below unless the organiser says differently.

- Web map, if agreed ([docs/WEB.md](docs/WEB.md), suggested order): national ground map in blocks with good joins; move water-name placement out of the aero-dependent ground build; tile export with sea background; the missing Beaulieu VRP box at zoom 12. Sample tile scripts: `build/scratch/tiles/`; block timing: `build/scratch/time_block.py KM LAT LON`.
- Phase 4 exit (PLAN 7, 8): rebuild on the 2026-12-24 AIRAC cycle; rebuild from scratch on a clean machine.
- Label placement design: [docs/OPUS_TASK.md](docs/OPUS_TASK.md) task A (task B, the safety review, before anything is published). Not run.
- Sheet labels: graticule figures can cover a name; an inside airspace name may print over a village name in tight airspace.
- Open from round 5: rock ledges off Brook; unnamed dock roads at Portishead; Colwell Bay's name; Terrain 50 summits where VectorMap has no spot height.
- Tidy: remove candidates A to C and the two older sheet programs (candidate D builds on A).
- From earlier rounds: Rowridge masts unlit in the NATS data (organiser to check a current chart); village names (Shalcombe, Mottistone, Yafford); frequencies and squawk codes; railway and road order; new review squares (TMZ, wind farm, cable, microlight site); ICAO codes; CONTRIBUTING.md; the PLAN 7.3 chart checks.
- Accepted oddities are in [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## How to run

```
bin/airmap aero-build                                      # about 1 min; read its warnings
bin/airmap compare-build --cand D --cand L --skip-terrain  # review squares' ground map (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent --title "Solent and Isle of Wight"   # about 3.5 min; --skip-terrain to repeat
bin/airmap --sh "python3 -m pytest -q tests"
```

Ad-hoc scripts go in `build/scratch/` and run with `PYTHONPATH=/work:$PYTHONPATH`. A change to the OSM filter needs the extract re-filtered (`bin/airmap fetch --only osm`).

To prove a change alters nothing: `build/scratch/full.sh <dir>` rebuilds everything and records data digests and sheet rasters; `build/scratch/diff.py <dir1> <dir2>` compares them. Builds repeat exactly.

## Things to know

- **Sheet edges.** `airmap/render/sheet_edges.py` writes `build/sheet/<name>_edges.gpkg` at each render. Its text sizes are estimates (character widths), so check a render after changing label sizes. Inside names are allowed to overlap other text.
- **ATZ dots** are placed by the aero build: after changing `air.atz.dots_mm`, run `aero-build`.
- **Quick re-render.** `build/scratch/resheet.py solent` (or `farn`) redraws a sheet whose ground map is already built, in well under the full time. `warnsheet.py` renders the Solent sheet with made-up warnings. A dense test sheet near Farnborough (centre 51.33,-0.75) was moved to `build/scratch/farnborough_test/`; rebuild it with `airmap sheet --name scratch_farnborough` before using `resheet.py farn`.
- **Coordinates.** Aero layers are EPSG:4326; ground-map layers (`build/compare/<name>/D.gpkg`) are EPSG:27700. Reading one with the other's bounds returns nothing, silently.
- **`note-for-whatsapp.txt`** in the root is the organiser's, untracked: leave it out of commits.

- **Settings.** A new look or clutter value goes in `settings.yaml` and is declared in `airmap/settings.py`; read it with a literal name (`get("…")`, `group("…")`), or the every-setting-is-read test fails.
- **QGIS labels.** A feature that matches no renderer rule is not labelled. A feature whose label text is NULL is not a label obstacle. Both are handled with an invisible symbol rule and a blocking label rule (PLAN 7.5). `FromSymbolBounds` placement ignores a marker's bottom anchor (see the obstacle label distance in `style.py`; checked in 3.44).
- **PDF.** Keep it vector: colour alpha only. `pdfimages -list` lists nothing on a full sheet, and only the chart scan on a review sheet.
- **Style editing.** The organiser may experiment in QGIS Desktop ([docs/QGIS.md](docs/QGIS.md)); values are copied back into `settings.yaml`. `build/chart/iow_west-tmp.qgs.qgz` is the organiser's copy: do not overwrite or delete.
- **Working agreements.** PLAN 12.1. Never commit `data/`, `build/`, `one-off-data/` or `.env`.
