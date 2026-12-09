# Task B, fifth run: review the fourth safety fixes

Run this in a new session, on **Opus**, after [SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md) is built and
recorded in PLAN 7.5 ("Safety fixes 4"). Short: it reviews the fixes and what they touched.

Pin the commit: start with `git tag task-b-5` (if the tag exists, check it is the commit to review).
List `git log --oneline task-b-4..task-b-5`. Earlier runs: [TASK_B_RUN4.md](TASK_B_RUN4.md),
findings in [TASK_B_RUN4_FINDINGS.md](TASK_B_RUN4_FINDINGS.md) and
[TASK_B_RUN4_FINDINGS_OPUS.md](TASK_B_RUN4_FINDINGS_OPUS.md). Damaged copies and scripts (gitignored):
`build/scratch/review4/` (`dmg4.py`, `dmg5.py`, `fullbuild4.py`, `fullbuild5.py`, `draw5.py`, `se5.py`,
`web7.py`, `parts7.py`, `rerun7.sh`, which re-runs every copy of runs 1 to 4 and writes
`res7/SUMMARY.txt`), and `build/scratch/review2/fullbuild.py OUT key=PATH` (keys `aixm`, `obs`,
`enr22`, `enr55`, `vrp`).

## What is not a finding

The organiser decided on 2026-12-08 ([DECISIONS.md](DECISIONS.md), SAFETY_FIXES_4 "Decision") that the
build does **not** compare a cycle with the last one: the AIP is regulated data, and a snapshot
check warns on every real change. These limits are therefore accepted and written in HOW_IT_WORKS
section 4 and KNOWN_ISSUES; do not report them as findings, only report if a claim about them is untrue:

- an obstacle of 1,077 ft or more written in metres (`o_tallm`);
- a MATZ centre moved under 2 km; a VRP moved under 60 km and not in `reference/vrp_positions.json`.

A fault that the build could have seen by reading one source correctly, or by comparing two sources,
and did not, **is** a finding.

## Prompt

> Read PLAN.md 2.4, 5.6 and 7.5 (from "Safety fixes" on), docs/HOW_IT_WORKS.md section 4, the two
> run 4 findings files and docs/archive/SAFETY_FIXES_4.md. Review the code at the tag `task-b-5`
> **for safety only**: ways in which a printed sheet, a review square or the web map could omit or
> misrepresent airspace, obstacles, sites or their heights and limits without the reader being told.
> Fix nothing. Report findings, most serious first, each with a way to reproduce it, and say what
> you looked at and found sound. Write them to docs/TASK_B_RUN5_FINDINGS.md in the form of the run 4
> findings. About 120 tool calls; stop and write up at 200; no subagents; do not open images
> (compare by script; at most two cropped images, to settle a finding already reproduced). Always
> run `fullbuild.py` on the whole-UK data. Reproduce each finding or list it as unconfirmed.
>
> **1. Closed?** For each finding of the run 4 files, say closed, partly closed or open, from a
> reproduction. Re-run `rerun7.sh` and compare `res7/SUMMARY.txt` with the table in PLAN 7.5.
> The undamaged data must give exactly two warnings (RAASAY, CAPE WRATH), 194 CAS regions, 26 hidden ATZs.
>
> **2. Can each fix be got round?** Diff `task-b-4..task-b-5` per fix ("Safety fixes 4, fix N"):
> - Fix 2: a region cut by the frame into parts (a U or a ring) on a sheet, a square and the tiles;
>   a part just over `SMALL_MM2` and just over `FLOOR_MM2`; a part named only by a label that
>   touches it by the 0.5 mm buffer; `parts7.py` on every sheet and square.
> - Fix 4: a MATZ centre 1.9 km and 2.1 km out; one with no aerodrome of its name.
> - Fix 6: each record file missing, unreadable, empty (`{"areas": {}}`), one entry short of a key.
> - Fix 7: 21 items of one problem across the edge of a sheet; items whose names repeat; the viewer's
>   count against the header; `report.md` against the sheet.
> - Fix 8: every effect string in `airmap/` that says "may", "check" or "not" in lower case.
> - Fixes 9, 12: a label over six symbols; one cut by the frame and over a symbol; an obstacle with no
>   remark; a site with no name.
> - Fixes 10, 11: limits not sensible plus a changed limit; two VRPs of one name; one MATZ with two problems.
>
> **3. What did the fixes break?** Redraw the Solent sheet, the Farnborough test sheet, two squares and
> the Solent tiles; compare with the `task-b-4` outputs by script. Run `audit`, `check_pdf` and the
> whole test suite.
>
> **4. Claims.** Check what PLAN 7.5 ("Safety fixes 4"), HOW_IT_WORKS section 4, KNOWN_ISSUES,
> `deploy/README.md` and HANDOVER say against the code.
>
> End with a verdict: whether anything serious remains. Serious means a hazard, limit or height could
> be missing or wrong on a printed sheet, a review square or the web map with no warning a reader would see.

## What the organiser does with the result

If nothing serious is found, the web map can be announced (HANDOVER keeps that gate).
