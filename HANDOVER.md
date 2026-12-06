# Handover: where to pick up

Written 2026-12-06, after the first web map. [PLAN.md](PLAN.md) is the full record (7.5); this file is the plan for the next session. To start one: "Continue with HANDOVER.md", plus any review notes. Earlier handovers are in git (`git log -p HANDOVER.md`).

## Where we are

- Safety fixes 1 to 9 done and task B run again (see Next work). Phases 0–2 done. The first printed Solent sheet had rulers the right size and lined up over the real chart (organiser). Phase 3 rounds 9 to 12 built, **not yet reviewed** (rounds 10 to 12 are in PLAN 7.5; Solent sheet rebuilt after each). Phase 4 started: `airmap sheet`.
- Web map: `airmap tiles` and [deploy/](deploy/) (Dokploy compose) built; Solent region tiles in `build/web/solent/`. Tried with the compose file on this machine and a headless browser; **not deployed, not reviewed** (PLAN 7.5).
- 231 tests pass. QGIS 4.4.0 (`airmap-toolchain:3`, which adds `pmtiles`). GPL-3.0-or-later.
- `build/aero/` and `build/sheet/solent.pdf` are current with the code; the review squares in `build/chart/` were redrawn with the placer on 2026-12-06.
- Commits are local: check `git status -sb` before assuming `origin/main` has them.

## For the organiser (nothing below is answered yet)

1. Push, then deploy from git: [deploy/README.md](deploy/README.md). Task B found faults, now fixed, and was run again afterwards (the organiser reports it done; **its findings are not in the repository: put them in PLAN 7.5 or tell the next session**). Plans are in [docs/archive/](docs/archive/).
2. Look at the web map: text size on your screens and phone; which area it should cover.
3. Next for the web: a national build with good joins, or something else?
4. Look at `build/sheet/solent.pdf`: dashed class D edges, circle sizes, the "VRP" boxes at Beaulieu and Stoney Cross. Should class E (Farnborough CTA) stay solid? Should the heliport circle change?
5. From round 8: ATZs at Lee-on-Solent; SOLENT CTA 3500' and FARNBOROUGH CTA named inside.
6. Confirm the split of rules between `settings.yaml` and the code, and how far to go in making this available to others ([docs/DECISIONS.md](docs/DECISIONS.md)).

## Round 10 to 12 follow-ups

- Look at the Solent sheet for: roundabout holes (rule is our guess at the OS one), dual carriageway width, extra runways at other aerodromes (74 added nationally; duplicates not checked), ICAO codes, glider-site names in busy areas, "SOLENT CTA" names inside CTRs, label direction on steep lines (only the Solent sheet seen).
- No tests were added for rounds 10 to 12 (services, minor runways, `mark_dual`, `above_names`, roundabout holes).
- Tiles: `build/web/solent/` was rebuilt on 2026-12-06 with the placed labels; not reviewed.

## Earlier answers worth keeping

- Coast hand traces and the hand-drawn Solent lettering are now general rules. Still special: "LTMA" (confirmed) and [reference/matz_overrides.yaml](reference/matz_overrides.yaml) (AIP free text). Also hand-set: the boxes excluding Northern Ireland, the Isle of Man and the Channel Islands (`airmap/aero/gb.py`); an empty NOTAM override list.
- Whether the GitHub repository is public has not been checked (it matters for GitHub Pages).
- The "dashed airspace lines" asked about after the first print: none were dashed then; whether that question is settled by round 9 was not said.

## Next work

Start with any review. Otherwise, in the order below unless the organiser says differently.

- **Safety fixes: done, plan archived** ([docs/archive/SAFETY_FIXES.md](docs/archive/SAFETY_FIXES.md); results in PLAN 7.5). Organiser questions, each built with its default: (a) stop the build when under 50% of a source's checked count (fix 2), and print a count difference on every sheet until `EXPECTED` in `airmap/aero/sanity.py` is updated; (b) an unknown site kind is a magenta ring and "?" (fix 6); (c) check RAASAY and CAPE WRATH (SOUTH EAST) against the current chart, then record them in `reference/coast_checked.yaml`: both warn on every sheet that reaches them until then (fix 7); (d) the 150 mm² floor for naming airspace on a sheet; 600 was the old floor (fix 8); (e) an obstacle with no height is not drawn and is warned (fix 9). Also: look at the Farnborough test sheet (CTA 3 and CTA 6 not named, thin strips); the web viewer's warnings list only those in the tiled area. `aero-build` warns twice on the 2026-11-26 data (RAASAY, CAPE WRATH): correct until (c).
- After the fixes, `aero-build` warns twice on the 2026-11-26 data (RAASAY, CAPE WRATH): that is correct until (c) is done. Rebuilding the review squares and the Solent PDF for a pixel comparison has not been done; the Solent sheet was redrawn (`resheet.py solent`) and has no airspace names missing.
- Web map: fix anything from deployment first. Then national coverage: ground map in blocks with good joins; label-safe joins between tile blocks (today only an area of up to 20 × 48 zoom-12 tiles is seamless, `airmap/web/tilemath.py`); a sea background for empty blocks; airspace named inside, as `sheet_edges` does; water-name placement moved out of the aero-dependent ground build, so that an AIRAC change redraws tiles only.
- Later, not now (organiser): 1:500,000 chart switched by zoom; airspace overlay for other maps (probably OS 1:50,000).
- Phase 4 exit (PLAN 7, 8): rebuild on the 2026-12-24 AIRAC cycle; rebuild from scratch on a clean machine.
- **Label placement** ([docs/LABELS.md](docs/LABELS.md), approved 2026-12-06; progress in its section 11): steps 0 to 11 are built and the QGIS-label fallback is removed (organiser, 2026-12-06). Sheets, review squares and tiles place every name except road numbers, river names and contour figures with the build's placer; not reviewed by the organiser. Graticule figures are hard limits and tier 1 problems are sheet warnings. National tiles are placed in blocks of 150 km that hold earlier labels fixed (tried only on Solent with small blocks). Left: a real national build to try; the older sheet programs (below, Tidy). A ground map built before 2026-12-06 must be rebuilt (it lacks `water_anchor`). Look at the Solent and Farnborough sheets first. What is left of the design is listed in LABELS.md section 12.
- Sheet labels: POOLE BAY is now dropped on Solent (it only fitted under a graticule figure); an inside airspace name may print over a village name in tight airspace; aerodrome names are now allowed to overlap.
- Open from round 5: rock ledges off Brook; unnamed dock roads at Portishead; Colwell Bay's name; Terrain 50 summits where VectorMap has no spot height.
- Tidy: candidates B and C are removed (2026-12-06; A stays because D builds on it). Still to remove: the two older sheet programs `render/compare_sheet.py` and `aero_sheet.py`; `chart_sheet`, `sheet` and `tiles` borrow `Panels`, `add_map`, `add_label` and the page constants from them, and `chart_sheet` borrows `square_listing`, so move those first. Removing them is checked by the review squares and the Solent sheet coming out pixel-identical (`build/scratch/full.sh`, `diff.py`).
- From earlier rounds: Rowridge masts unlit in the NATS data (organiser to check a current chart); village names (Shalcombe, Mottistone, Yafford); frequencies and squawk codes; railway and road order; new review squares (TMZ, wind farm, cable, microlight site); ICAO codes; CONTRIBUTING.md; the PLAN 7.3 chart checks.
- Accepted oddities and limits are in [docs/KNOWN_ISSUES.md](docs/KNOWN_ISSUES.md).

## How to run

```
bin/airmap aero-build                                      # about 1 min; read its warnings
bin/airmap compare-build --cand D --cand L --skip-terrain  # review squares' ground map (after aero-build)
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf and <square>.qgs
bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent --title "Solent and Isle of Wight"   # about 3.5 min; --skip-terrain to repeat
bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent  # about 7 min; --skip-build to redraw only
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
