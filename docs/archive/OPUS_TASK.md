> Archived 2026-12-06: both tasks were run (A: docs/LABELS.md; B: first run's findings in PLAN 7.5; the second run, after the fixes, is still to do). Kept as the record of what was asked.

# One task for Opus

## Is Opus needed?

**Not for tidying the style.** Once the choice in [DECISIONS.md](../DECISIONS.md) is made, that is
mechanical work that the usual model can do and check by comparing sheets before and after.

**Worth one run for two things** where judgement matters more than typing. Neither writes a
feature, so it is a modest session and need not wait: A can be run at any time.

| | Task | Why Opus | Size |
|---|---|---|---|
| A (minimum) | Design how labels get placed | Clutter and missing names have come up in several reviews; the cause is structural (build and QGIS place labels separately), and a wrong design is expensive | One design document |
| B (if A leaves room) | Review the changes that can affect safety | The build now warns instead of stopping, and one general method replaced hand-traced coast boundaries | One review |

If only one short run is possible before a sheet is used by anyone else, do **B** first. This now
matters more: HANDOVER.md item 1 plans a public deployment, and a public address hands out
unchecked airspace.

## Prompt for A

**Run 2026-12-06:** result in [LABELS.md](../LABELS.md).


> Read PLAN.md, HANDOVER.md and docs/HOW_IT_WORKS.md. Do not change code. Design how labels are
> placed on the 1:250,000 chart, writing the result to docs/LABELS.md.
>
> The problem: the build places VRP boxes, bay names, large water names and airspace label lines
> (airmap/aero/vrp_place.py, airmap/build/candidates.py, airmap/build/waters.py,
> airmap/aero/bands.py); QGIS places everything else (airmap/render/style.py, aero_style.py).
> Build-placed names are dropped when QGIS labels they do not know about get in the way, and
> labels partly off the page are dropped. Rounds 10 to 13 added more
> build-placed text (ICAO codes, names for stacked airspace, glider-site names) and label direction
> on steep lines; take these into account. The organiser wants all labels able to move to reduce
> clutter while staying near enough, to act like a cartographer, for example AVONMOUTH and
> PORTISHEAD moved out over the sea on the Bristol square, a VRP box not covering the docks, and
> Colwell Bay shown on the Isle of Wight square (PLAN.md 7.5 review notes; HANDOVER.md "Open from
> round 5"). Also note graticule figures covering a name and aerodrome names allowed to overlap
> (HANDOVER.md "Next work").
>
> Compare at least: one placer in the build for all labels; the build placing only the important
> ones and feeding them to QGIS as obstacles; tuning QGIS's own engine. Recommend one. Cover
> priorities, candidate positions and costs, how to measure text size reliably, labels crossing
> the sheet edge, behaviour on a full A4 or A3 sheet of any area, what the organiser sees in QGIS
> Desktop, and how to test it. Split the work into steps that a smaller model can implement one
> at a time, each with a check that shows it worked. Spikes under build/scratch/ are fine.

## Prompt for B

> Read PLAN.md sections 2.4, 5.6 and 7.5, and docs/HOW_IT_WORKS.md section 4. Review
> `git diff 530a1a8..HEAD` (about 70 files, rounds 6 to 13) for safety only: ways in which a printed sheet could omit or
> misrepresent airspace, obstacles or sites without the reader being told. Besides the three areas
> below, check the later changes that alter what airspace is drawn or hidden: ATZs hidden under a
> continuous stack of controlled airspace and joined into one outline (dadb2cf, d2f212b), class D
> edges dashed (6699f42), airspace named inside at sheet edges (430f6d7), stacked-airspace names
> (997d2a8), and the 1 NM site circle as ground geometry (abed962). Look especially at
> airmap/issues.py and its callers (the build used to stop on unfamiliar source data and now
> warns), airmap/aero/coast.py (a general walker replaced hand-traced boundaries),
> airmap/aero/obstacle_groups.py (masts now merge within 1.5 km of the tallest) and whether
> warnings reach the printed page. Try it with deliberately damaged copies of the source data
> under build/scratch/. Report findings, most serious first, with a way to reproduce each. Fix
> nothing without being asked.
