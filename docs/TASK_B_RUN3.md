# Task B, third run: review the second safety fixes

Run this in a new session, on Opus, **after all 13 fixes of [SAFETY_FIXES_2.md](archive/SAFETY_FIXES_2.md)
are built** and recorded in PLAN 7.5 ("Safety fixes 2"). The run is shorter than the second: it
reviews the fixes and the code they touched, not the whole system again.

Pin the commit: start with `git tag task-b-3` (if the tag exists, check it is the commit to review
and say where it points) and review that tag. List `git log --oneline task-b-2..task-b-3`. Any
commit there that is not one of the fixes is reviewed only for whether it changes what is
printed, warned or drawn.

The second run is described in [TASK_B_RUN2.md](TASK_B_RUN2.md). Its findings are in
[TASK_B_RUN2_FINDINGS.md](TASK_B_RUN2_FINDINGS.md); its damaged copies and scripts are in
`build/scratch/review2/` (`dmg.py`, `fullbuild.py`, `cmp.py`, `farm.py`, `farm2.py`, `clip.py`,
`unk.py`). The first run's copies are in `build/scratch/review/`. All are gitignored: if any have
gone, re-make them as the findings file and SAFETY_FIXES_2 describe.

## Prompt

> Read PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), docs/HOW_IT_WORKS.md section 4,
> docs/TASK_B_RUN2_FINDINGS.md and docs/archive/SAFETY_FIXES_2.md. Review the code at the tag `task-b-3`
> **for safety only**: ways in which a printed sheet, a review square or the web map could omit or
> misrepresent airspace, obstacles, sites or their heights and limits without the reader being
> told. Fix nothing without being asked. Report findings, most serious first, each with a way to
> reproduce it, and say what you looked at and found sound. Write them to
> docs/TASK_B_RUN3_FINDINGS.md in the form of TASK_B_RUN2_FINDINGS.md.
>
> Damaged sources are run through the whole build, never only through a parser: use
> `build/scratch/review2/fullbuild.py OUT key=PATH`, which runs `build.run()` (what `airmap
> aero-build` runs) with output in OUT, so `build/aero/` is not touched. Put new damaged copies and
> scripts in `build/scratch/review3/`.
>
> Four parts.
>
> **1. Are the second run's findings closed?** For each of findings 1 to 15, run the reproduction
> given in the findings file at the tag and say: closed, partly closed (what is left), or open.
> Re-run every damaged copy in `build/scratch/review/` and `build/scratch/review2/` through
> `fullbuild.py` and tabulate the result: stopped, or built, with its warnings, region count and
> hidden ATZs. On the undamaged 2026-11-26 data the build must still give exactly two warnings
> (RAASAY, CAPE WRATH), 194 CAS regions and 26 hidden ATZs. Any other warning on that data is a
> finding (a false alarm teaches readers to ignore warnings).
>
> **2. Can each fix be got round?** Diff `task-b-2..task-b-3` for each fix commit and read it
> against its entry in SAFETY_FIXES_2.md. Then try to defeat it with new damaged copies:
> - Fix 2 (shapes): arcs reversed in only one or a few airspaces; a change just under the 2% /
>   0.5 km² threshold that still matters (an ATZ moved, a CTR edge shifted 300 m); a changed
>   airspace with a new uuid, so it is "new", not "changed"; a vertex moved so that the ring is
>   still valid; an invalid ring whose lost part is just under 0.05 km². Is
>   `reference/airspace_areas.json` complete for every drawn row, and does a stale or missing file
>   stop, warn or pass silently?
> - Fix 3 (limits): values just inside each rule (top 500 ft, FL 660, base one foot under top);
>   a base given in FT that should be FL and still lies under the top (`55 FT` for FL55); an AGL
>   top (`SFC` reference) that is too low; a limit missing altogether.
> - Fix 4 (obstacles): metres in only some of the file (0.5%, 5%, 50%); lighting `yes` or `true`;
>   a group of obstacles with height over elevation; offshore obstacles near sea level (must not
>   warn). Is the stop for a whole source still right when only part of it is wrong?
> - Fix 5 (sites): other wordings of a site kind (`HANG-GLIDING SITE`, `PARAGLIDING`, `GLIDING
>   CLUB`), a winch marker on a microlight or parachute site, an unknown site with a winch and no
>   elevation.
> - Fix 6: VRP and MATZ positions with a sign flipped (W read as E) rather than swapped.
> - Fix 7: a sheet and a review square with 150 and 400 warnings (`clip.py`, made to read every
>   page): every item printed? Does every effect that means "something is missing" now start
>   INCOMPLETE SHEET, on the sheet, the review square and the web? Look for effects added by the
>   fixes that do not use the agreed words.
> - Fixes 8, 9, 10 (the label placer and QGIS): a label forced over a symbol or off the frame;
>   problems that come and go as the map changes height (fix 9: does the printed map always have
>   the placed height?); a boundary stretch just long enough for the placer and too short for
>   QGIS; a turned name; a name beside its zone with an arrow. Does `labels/qgis_check.py` see what
>   QGIS really drew (compare with `labels/audit.py` and the PDF text), on the sheet, the review
>   squares and the tiles? Does `check_pdf` now check limits, second lines and boundary names, and
>   match ligatured names?
> - Fix 11 (dates): a manifest one cycle newer than the build; an older one; no `report.json`;
>   a report from before fix 11. Does the sheet stop, and does `airmap tiles` stop too?
> - Fix 12 (web): the placer's problems in `airmap-info.json`; the status line when incomplete;
>   what the viewer shows when `airmap-info.json` is from before fix 12; what a bare tile address
>   shows (and whether the viewer still offers it, as the organiser chose).
> - Fixes 1 and 13: the wind-farm figures over Whitelee (`farm.py`, `farm2.py`: how many figures
>   and sheet warnings now?) and over an offshore farm; each small fix.
>
> **3. What did the fixes break?** Redraw or use the current Solent sheet, the Farnborough test
> sheet, two review squares and the Solent tiles. Compare them with the `task-b-2` outputs:
> anything that changed beyond the warnings, the wind-farm figures and the intended label fixes
> is a finding if it could hide or misstate a hazard. Run `labels/audit.py` and `check_pdf` on
> both sheets. Run the whole test suite and say how many pass.
>
> **4. Claims.** Check what PLAN 5.6 and 7.5 ("Safety fixes 2"), HOW_IT_WORKS section 4,
> `deploy/README.md` and HANDOVER now say against the code. Report any that are untrue.
>
> End with a verdict: whether anything serious remains. Serious means a hazard, limit or height
> could be missing or wrong on a printed sheet, a review square or the web map with no warning a
> reader would see.

## What the organiser does with the result

If nothing serious is found, the web map can be announced (HANDOVER keeps that gate). Otherwise a
third fix plan in the style of SAFETY_FIXES_2.md, built one fix per commit, and another short run
over only those fixes.
