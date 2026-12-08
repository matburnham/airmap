# Task B, fourth run: review the third safety fixes

Run this in a new session, on Opus, **after all 23 fixes of [SAFETY_FIXES_3.md](archive/SAFETY_FIXES_3.md)
are built** and recorded in PLAN 7.5 ("Safety fixes 3"). The run is shorter than the third: it
reviews the fixes and the code they touched, not the whole system again.

Pin the commit: start with `git tag task-b-4` (if the tag exists, check it is the commit to review
and say where it points) and review that tag. List `git log --oneline task-b-3..task-b-4`. Any
commit there that is not one of the fixes is reviewed only for whether it changes what is
printed, warned or drawn.

The third run is described in [TASK_B_RUN3.md](TASK_B_RUN3.md). Its findings are in
[TASK_B_RUN3_FINDINGS.md](TASK_B_RUN3_FINDINGS.md); its damaged copies and scripts are in
`build/scratch/review3/` (`dmg3.py`, `run3.sh`, `rerun_all.sh`, `sitelab.py`, `farm3.py`,
`clip3.py`, `dates3.py`, `resheet3.py`, `cmpsheet.py`, `cmptiles.py`, `seaturb.py`,
`boxlines3.py`). Runs 1 and 2's copies are in `build/scratch/review/` and `build/scratch/review2/`.
All are gitignored: if any have gone, re-make them as the findings files and SAFETY_FIXES_3
describe. A worktree at the tag `task-b-3` is useful for comparing outputs.

## Prompt

> Read PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), docs/HOW_IT_WORKS.md section 4,
> docs/TASK_B_RUN3_FINDINGS.md and docs/archive/SAFETY_FIXES_3.md. Review the code at the tag
> `task-b-4` **for safety only**: ways in which a printed sheet, a review square or the web map
> could omit or misrepresent airspace, obstacles, sites or their heights and limits without the
> reader being told. Fix nothing without being asked. Report findings, most serious first, each
> with a way to reproduce it, and say what you looked at and found sound. Write them to
> docs/TASK_B_RUN4_FINDINGS.md in the form of TASK_B_RUN3_FINDINGS.md.
>
> Damaged sources are run through the whole build, never only through a parser:
> `build/scratch/review2/fullbuild.py OUT key=PATH` runs `build.run()` with output in OUT (keys
> `aixm`, `obs`, `enr22`, `enr55`, `vrp`). Put new damaged copies and scripts in
> `build/scratch/review4/`.
>
> **Stage A has already been run on Sonnet** ([TASK_B_RUN4_PREP.md](TASK_B_RUN4_PREP.md)). Start by
> reading `build/scratch/review4/prep/RESULTS.md` and the files it points to. It holds the tag,
> the damaged-copy build tables at both tags, the raw output of the third run's reproductions, the
> redraw, pixel, text and audit diffs, and the test-suite counts. **Do not re-run any of it.** Your
> work is to judge it: say closed, partly closed or open for each earlier finding from the raw
> output; judge each "Difference from task-b-3"; do part 2's attacks (run only those); and check
> part 4's claims. If RESULTS.md is missing or its tag is not the one to review, stop and say so.
> The mechanical instructions in parts 1 and 3 below are what stage A did; use them only to know
> what the tables mean, and re-run a single item only if its raw output looks wrong.
>
> **Budget and method (these limits are part of the task).**
> - Aim for about 120 tool calls and 3 hours; stop and write up at 200 calls. Do not spawn subagents.
> - Builds, redraws and the test suite are stage A's. Only your own new damaged copies (part 2)
>   go through `fullbuild.py`: run them as one background batch, in parallel, and read only a
>   one-line result per copy, not the build logs.
> - Read only what is named: the PLAN and HOW_IT_WORKS sections above, the findings file, and each
>   fix's own entry in SAFETY_FIXES_3.md when you reach that fix. Do not read whole source files:
>   use `git diff task-b-3..task-b-4 -- <file>` and grep.
> - Do not open images (the Read tool on a PNG or PDF page). Compare outputs by script: file
>   hashes, `pdftotext` diffs, `cmpsheet.py` / `cmptiles.py` pixel-difference counts, layer and
>   feature diffs of the gpkg, `labels/audit.py` and `check_pdf`. If a difference is found,
>   describe it by its numbers (where, how many pixels, which feature) and by cropping to text
>   with `pdftotext -bbox`; look at at most **two** cropped images in the whole run, each only to
>   settle a finding already reproduced by script.
> - Always run `fullbuild.py` on the whole-UK data: the "exactly two warnings, 194 regions, 26
>   hidden ATZ" baseline and the extent and count checks only mean something for the whole
>   source, and a reduced area would change them. Save time by running the copies in parallel
>   instead, each to its own OUT directory. Redraw only the sheets and squares named in part 3,
>   never all of them.
> - Re-use the run 1 to 3 scripts. Write a new script only for an attack in part 2 with no
>   existing one; keep it under 40 lines.
> - Part 2 is the main work. Give each fix at most **two** attacks (the two the list below names
>   first that apply). Spend more only on an attack that has already produced a finding. Do not
>   hunt beyond the list; one line "not attempted" per skipped item is fine.
> - Stop investigating a finding once you have a reproduction that fails. Do not diagnose root
>   cause or propose the fix.
> - Findings must be reproduced. A suspicion you could not reproduce within about 5 calls goes in
>   a short "unconfirmed" list, not the findings.
> - Final findings file: findings in the form of RUN3 findings, aiming for under 400 lines. For
>   things found sound, one line each, not a paragraph.
> - If the budget runs out before part 4 or part 3, write what is done and list exactly which
>   items were not reached; that is better than a thinner pass over everything.
>
> Four parts, done in this order: 1, 3, 2, 4 (3 reuses the outputs of 1, and tells you where to
> aim 2).
>
> **1. Are the third run's findings closed?** For each of findings 1 to 10 and the nine untrue
> claims, run the reproduction in the findings file at the tag and say: closed, partly closed
> (what is left), or open. Re-run every damaged copy of runs 1, 2 and 3 through `fullbuild.py`
> and tabulate: stopped, or built with its warnings, regions and hidden ATZs. On the undamaged
> 2026-11-26 data the build must still give exactly two warnings (RAASAY, CAPE WRATH), 194 CAS
> regions and 26 hidden ATZs. Any other warning on that data is a finding.
>
> **2. Can each fix be got round?** Diff `task-b-3..task-b-4` for each fix commit ("Safety fixes
> 3, fix N") and read it against its entry in SAFETY_FIXES_3.md. Then try to defeat it:
> - Fixes 3 and 4 (positions): a MATZ or VRP moved less than the thresholds (5 km, 60 km, 100 m)
>   but enough to matter; a VRP with a new name (not in `reference/vrp_positions.json`) near an
>   aerodrome of the wrong code; a sign error near Greenwich; Channel Islands, Manx and Irish VRPs.
> - Fix 5 (obstacles): metres in obstacles 1,077 ft or more high (5 on 2026-11-26); an obstacle
>   at exactly 328 ft; a group exchange of elevation and height.
> - Fixes 6, 7, 8 (labels and sites): a symbol partly on the map at each edge and corner; a site
>   with a winch marker of each kind and wording; an unknown site with and without a winch marker.
> - Fixes 9 to 13 (the shape and limits record): airspace moved by just under 250 m; limits changed
>   to a plausible value (2500 for 3500, FL65 for FL55); a new uuid with a new name; a recorded
>   airspace removed from the source; two airspaces with the same type, name and base (the
>   designator is part of the key: does a danger area written without one match wrongly?); a
>   missing record file; a record from an older version of the file (no `type`, `lower`, `upper`).
> - Fix 14 (offshore farms): Walney, Rampion, Whitelee; two farms about 2 km apart that now merge.
> - Fix 15 (over a symbol): each relaxed placement names what it covers; the INCOMPLETE rule
>   (`issues.ALARMS`) on the sheet, the review square and the web; effects in the code that carry
>   an alarm word in lower case.
> - Fixes 16, 17 (tiles, no limit): the tiles and the placer on a source with no top or no base.
> - Fixes 18 to 23 (minor): the item count; ENR pages of mixed cycles; one MATZ outside the box and
>   a source whose every item is outside; `check_pdf` against a label cut by the frame; the
>   review square's box at 27 and 150 warnings; the summarised warnings (does a merged line still
>   reach every sheet its items concern; does the web viewer read `warnings` and not
>   `warnings_items`).
>
> **3. What did the fixes break?** Redraw or use the current Solent sheet, the Farnborough test
> sheet, two review squares and the Solent tiles. Compare them with the `task-b-3` outputs: anything
> that changed beyond the intended label fixes, the wind-farm figures and the new warnings is a
> finding if it could hide or misstate a hazard. Run `labels/audit.py` and `check_pdf` on both
> sheets. Run the whole test suite and say how many pass.
>
> **4. Claims.** Check what PLAN 5.6 and 7.5 ("Safety fixes 3"), HOW_IT_WORKS section 4,
> `deploy/README.md` and HANDOVER now say against the code. Report any that are untrue.
>
> End with a verdict: whether anything serious remains. Serious means a hazard, limit or height
> could be missing or wrong on a printed sheet, a review square or the web map with no warning a
> reader would see.

## What the organiser does with the result

If nothing serious is found, the web map can be announced (HANDOVER keeps that gate). Otherwise a
fourth fix plan in the style of SAFETY_FIXES_3.md, and another short run over only those fixes.
