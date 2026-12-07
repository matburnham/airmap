# Handover: where to pick up

Written 2026-12-06, after the first web map. [PLAN.md](PLAN.md) is the full record (7.5); this file is the plan for the next session. To start one: "Continue with HANDOVER.md", plus any review notes. Earlier handovers are in git (`git log -p HANDOVER.md`).

## Where we are

- Safety fixes 1 to 9 done; the second fix plan ([docs/archive/SAFETY_FIXES_2.md](docs/archive/SAFETY_FIXES_2.md)), from task B run 2, **is built (2026-12-07)**; the third, shorter task B run over those fixes is still to do (to do 1). Phases 0–2 done. The first printed Solent sheet had rulers the right size and lined up over the real chart (organiser). Phase 3 rounds 9 to 12 built, **not yet reviewed** (rounds 10 to 12 are in PLAN 7.5; Solent sheet rebuilt after each). Phase 4 started: `airmap sheet`.
- Web map: `airmap tiles` and [deploy/](deploy/) (Dokploy compose) built. **Deployed on Dokploy (organiser, 2026-12-06)**; auto-deploy on push is not set up yet. Not reviewed.
- 296 tests pass (239 at the tag `task-b-2`). QGIS 4.4.0 (`airmap-toolchain:3`, which adds `pmtiles`). GPL-3.0-or-later.
- `build/aero/` and `build/sheet/solent.pdf` are current with the code; the eight review squares in `build/chart/` and the Solent tiles were redrawn on 2026-12-07 with the code of `task-b-3`.
- Commits are local: check `git status -sb` before assuming `origin/main` has them.

## Organiser's answers (2026-12-06) and what follows from them

Answered: count checks as built (stop under 50%, warn on every sheet on any other difference); unknown site kind as a magenta ring and "?"; 150 mm² floor; class D dashes, circle sizes and the heliport circle all good, class E (Farnborough CTA) stays solid; POOLE BAY dropped is fine; Rowridge masts unlit on the organiser's 2024 chart (the data is right); the GitHub repository is public. Not answered: (e) an obstacle with no height (built: not drawn, warned).

To do, in the order I would take them:

1. **Task B third run: done 2026-12-07 on the tag `task-b-3`; serious findings remain** ([docs/TASK_B_RUN3_FINDINGS.md](docs/TASK_B_RUN3_FINDINGS.md), findings 1 to 5). **The third fix plan is written, awaiting the organiser's approval: [docs/SAFETY_FIXES_3.md](docs/SAFETY_FIXES_3.md)** (23 fixes, strictly one commit each, covering findings 1 to 10 and the nine untrue claims). Do not start it until approved. Then a short fourth run over those fixes. New damaged copies and scripts: `build/scratch/review3/`. A worktree at `task-b-2` with its outputs is at `/home/mat/dev/airmap2-b2` (`git worktree remove` it when done). Earlier history of this item: **Task B third run** (task B second run, 2026-12-07 on the tag `task-b-2`, found serious faults: [docs/TASK_B_RUN2_FINDINGS.md](docs/TASK_B_RUN2_FINDINGS.md)). **All 13 fixes of [docs/archive/SAFETY_FIXES_2.md](docs/archive/SAFETY_FIXES_2.md) are built** (fixes 1 to 9 one commit each; 10 to 13 in one commit, because they share sheet.py, sheet_edges.py and tiles.py; results in PLAN 7.5 "Safety fixes 2"). Next: the third, shorter task B pass over only the fixes: prompt in [docs/TASK_B_RUN3.md](docs/TASK_B_RUN3.md) (Opus, new session; it starts by tagging `task-b-3`). The damaged copies and scripts are in `build/scratch/review2/` (`rerun_all.sh` runs every copy; results in `rerun.txt`). **Organiser questions from the second plan, each built with its default:** (fix 2) the area check's threshold, 2% and 0.5 km² (the 2% is meant to absorb new coastline data), and that a cycle's real changes warn on every sheet that reaches them until `python3 -m airmap.aero.shapes record` is run after checking the cycle: yes; (fix 4) stop the build for bulk unit or column faults in obstacles (default: stop), and draw an obstacle with a lighting flag that is not YES or NO as **lit** (default: lit); (fix 11) stop rather than warn when the aeronautical build is not of the data fetched (default: stop; run `bin/airmap aero-build`); (fix 12) the viewer no longer shows the bare tile (XYZ) address; `deploy/README.md` keeps it with its warning (default: hidden). **Noticed, not fixed:** an unplaced airspace name found by QGIS (fix 10b) is a sheet warning ("NOT PRINTED") but its region is not also counted as unnamed and re-named inside, as the plan asked: that needs the placer run again with the stretch excluded; a malformed VRP latitude or longitude in the CSV still crashes `_vrps` (no flag); the warning text for a label placed over a symbol repeats the label text in item and effect; the tile check of unplaced labels renders the whole area once at sheet scale, not each band at its own resolution. The deployed web map hands out airspace: do not tell anyone the address until a run finds nothing serious.
2. **Auto-deploy on push in Dokploy.** The organiser is setting this up (webhook from GitHub, or Dokploy's auto-deploy option). Only the web app image builds from git; the map data (`airmap.pmtiles`, `airmap-info.json`) is uploaded separately ([deploy/README.md](deploy/README.md)). Push first (commits are local).
3. **Show the organiser which files are current** (they are confused about new against old). Current outputs: `build/sheet/solent.pdf` (the Solent sheet), `build/sheet/scratch_farnborough.pdf` (dense test sheet), `build/chart/review_<square>.pdf` for the eight squares (bournemouth, bristol, iow_west, malvern, portland, reading, salisbury_plain, southampton), `build/web/solent/publish/` (tiles). Everything else in `build/` is working data. Move stale files (`*.qgs~`, `scratch_park.*`, old `build/compare/` squares nobody reviews, anything in `build/scratch/` older than today) into `build/archive/<date>/` (see `build/archive/README.md`), and put a short `build/README.md` listing what is what. Ask before moving the organiser's `build/chart/iow_west-tmp.qgs.qgz`: do not touch it.
4. **Sheets for checking RAASAY and CAPE WRATH (SOUTH EAST)** (fix 7). The organiser needs to see them against the current chart. Make an A4 sheet centred on each with `airmap sheet --centre <lat>,<lon> --paper a4 --name <name>`; RAASAY is about 57.4,-6.08 and Cape Wrath about 58.6,-5.0. Then the organiser says whether the boundary is right, and the airspace goes into `reference/coast_checked.yaml` (airspace, note, coast_m, checked). Until then both warn on every sheet that reaches them.
5. **Farnborough names, round 14: mostly done; two things open (organiser's notes, 2026-12-06 night).** Done and looked at on the Farnborough test sheet (`build/sheet/scratch_farnborough.pdf`): thin strips named turned; where space is tight the place word is dropped as on the CAA chart (`FARNBOROUGH CTA` becomes `CTA`: tried inside the zone, then beside it, and along a boundary where the stretch is too short or has no free place); a zone too small even for that gets the name beside it, nearest free place, two lines preferred, with a visible arrow pointing into the zone (`kinds.outside`; PLAN 7.5 round 14); the CTR named once. Open:
   - **The thin tip of the Farnborough CTR beside D133B (near Bisley)** has no name or arrow of its own. It is a narrow part of the big CTR region, which is named along its south edge, so the placer counts it as named. Wanted: a name beside it with an arrow, as for the other small zones. Not built. Needs a rule that is general, not for this place: a thin tip of a zone (say under X mm wide for at least Y mm) that is more than Z mm from any name of that airspace gets its own name outside with an arrow. Choose X, Y and Z by looking at the sheet; check it does not put arrows on every narrow corner of the LTMA. Place the work in `labels/run.py` `_airspace` (where `named` is worked out per region; it would need to work per part) and `kinds.outside`.
   - **"D 2000'-2500'" near Effingham is one line outside**, where two lines were wanted: every two-line position collides with the obstacle figure "487 (384)" and the WISLEY name (both tier 1). Option: let the solver's repair step move the obstacle figure to make room.
   - The eight review squares and the Solent tiles were redrawn on 2026-12-07 with the code of `task-b-3` (they show round 14); the Solent sheet was redrawn too.
6. ~~Graticule in degrees and minutes at 30'~~ **Done**: `2°W`, `1°30'W`; `sheet.graticule.interval_minutes: 30`.
7. ~~Disused airfield labels the size of in-use ones~~ **Done**: 7.9 pt (Beaulieu included).
8. ~~One name for the Farnborough CTR~~ **Done**: only the longest side of an outline always carries the name, another side repeats it only if it is itself 160 mm long (`air.cas.label_every_mm`).
9. ~~Dual carriageways no wider than single~~ **Done**: only the thin white centre line shows (`ground.road.dual_extra_mm` removed).
10. **How long would a national build take, and how to speed it up.** Time the stages first (ground map about 10 min for the Solent region; tiles 6 to 15 s; placer 3 to 8 s per A4 sheet) and extrapolate by area; then look for what can be parallel or skipped (ground map in blocks across processes, zoom 12 only drawn once, caching unchanged blocks when only the AIRAC cycle changes).
11. **Tidy before the organiser reviews the whole codebase** (older sheet programs and candidates B and C are gone; names that describe phases remain) (they want that, then the questions of the `settings.yaml` split and sharing with others, [docs/DECISIONS.md](docs/DECISIONS.md)). See Tidy, below. Aim for a code base without dead programs.

To look at the web map yourself: `AIRMAP_FILES=$PWD/build/web/solent/publish PUBLIC_URL=http://localhost:8088 docker compose -f deploy/docker-compose.yml -f deploy/local.yml up --build`, then open <http://localhost:8088/> (also in deploy/README.md, "Trying it without a server"). Redraw tiles: `bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent --skip-build`. The organiser still has to judge text size on their screens and phone, and which area it should cover.

Still to look at on paper (not reviewed): the label placer on the Solent and Farnborough sheets and the Bristol and Isle of Wight squares (AVONMOUTH and PORTISHEAD over the sea, the M5 AVON BRIDGE box, Colwell Bay, nothing on a graticule figure); round 8's ATZs at Lee-on-Solent.

## Round 10 to 12 follow-ups

- The organiser saw the Solent sheet and said "not bad" (roundabout holes, extra runways, ICAO codes, glider-site names, label direction on steep lines). Duplicates among the 74 added runways are not checked; only the Solent sheet has been seen.
- No tests were added for rounds 10 to 12 (services, minor runways, `mark_dual`, `above_names`, roundabout holes).
- Tiles: `build/web/solent/` was rebuilt on 2026-12-06 with the placed labels; not reviewed.

## Earlier answers worth keeping

- Coast hand traces and the hand-drawn Solent lettering are now general rules. Still special: "LTMA" (confirmed) and [reference/matz_overrides.yaml](reference/matz_overrides.yaml) (AIP free text). Also hand-set: the boxes excluding Northern Ireland, the Isle of Man and the Channel Islands (`airmap/aero/gb.py`); an empty NOTAM override list.
- The GitHub repository is public (organiser), so GitHub Pages is possible.
- The "dashed airspace lines" asked about after the first print: none were dashed then; whether that question is settled by round 9 was not said.

## Next work

Start with any review. Otherwise, in the order below unless the organiser says differently.

- **Safety fixes, first plan: done, archived** ([docs/archive/SAFETY_FIXES.md](docs/archive/SAFETY_FIXES.md); results in PLAN 7.5). The second plan, from task B run 2, is built (to do 1, above). Organiser questions, each built with its default: (a) stop the build when under 50% of a source's checked count (fix 2), and print a count difference on every sheet until `EXPECTED` in `airmap/aero/sanity.py` is updated; (b) an unknown site kind is a magenta ring and "?" (fix 6); (c) check RAASAY and CAPE WRATH (SOUTH EAST) against the current chart, then record them in `reference/coast_checked.yaml`: both warn on every sheet that reaches them until then (fix 7); (d) the 150 mm² floor for naming airspace on a sheet; 600 was the old floor (fix 8); (e) an obstacle with no height is not drawn and is warned (fix 9). Answers are in the section above. The web viewer's warnings list only those in the tiled area. `aero-build` warns twice on the 2026-11-26 data (RAASAY, CAPE WRATH): correct until (c).
- After the fixes, `aero-build` warns twice on the 2026-11-26 data (RAASAY, CAPE WRATH): that is correct until (c) is done. Rebuilding the review squares and the Solent PDF for a pixel comparison has not been done; the Solent sheet was redrawn (`resheet.py solent`) and has no airspace names missing.
- Web map: fix anything from deployment first. Then national coverage: ground map in blocks with good joins; label-safe joins between tile blocks (today only an area of up to 20 × 48 zoom-12 tiles is seamless, `airmap/web/tilemath.py`); a sea background for empty blocks; airspace named inside, as `sheet_edges` does; water-name placement moved out of the aero-dependent ground build, so that an AIRAC change redraws tiles only.
- Later, not now (organiser): 1:500,000 chart switched by zoom; airspace overlay for other maps (probably OS 1:50,000).
- Phase 4 exit (PLAN 7, 8): rebuild on the 2026-12-24 AIRAC cycle; rebuild from scratch on a clean machine.
- **Label placement** ([docs/LABELS.md](docs/LABELS.md), approved 2026-12-06; progress in its section 11): steps 0 to 11 are built and the QGIS-label fallback is removed (organiser, 2026-12-06). Sheets, review squares and tiles place every name except road numbers, river names and contour figures with the build's placer; not reviewed by the organiser. Graticule figures are hard limits and tier 1 problems are sheet warnings. National tiles are placed in blocks of 150 km that hold earlier labels fixed (tried only on Solent with small blocks). Left: a real national build to try. A ground map built before 2026-12-06 must be rebuilt (it lacks `water_anchor`). Look at the Solent and Farnborough sheets first. What is left of the design is listed in LABELS.md section 12.
- Sheet labels: POOLE BAY is dropped on Solent (it only fitted under a graticule figure; organiser: fine); an inside airspace name may print over a village name in tight airspace; aerodrome names are now allowed to overlap.
- Open from round 5: rock ledges off Brook; unnamed dock roads at Portishead; Colwell Bay's name; Terrain 50 summits where VectorMap has no spot height.
- Tidy: candidates B and C and the two older sheet programs (`compare_sheet`, `aero_sheet`, with the Phase 2 styles in `style.py`) are removed (2026-12-06); `render/panels.py` holds what the sheets shared. Left: names that describe phases, not purpose (`candidate_a`/`candidate_d`, `compare-build`, `ROUND` in `chart_sheet`); `build/candidates.py` is 500 lines of mixed jobs. The organiser wants to review the whole codebase after this.
- From earlier rounds: village names (Shalcombe, Mottistone, Yafford); frequencies and squawk codes; railway and road order; new review squares (TMZ, wind farm, cable, microlight site); ICAO codes; CONTRIBUTING.md; the PLAN 7.3 chart checks.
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
