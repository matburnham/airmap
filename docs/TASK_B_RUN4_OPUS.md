# Task B, fourth run: Opus second pass

The fourth run's findings ([TASK_B_RUN4_FINDINGS.md](TASK_B_RUN4_FINDINGS.md)) were written by
Sonnet, not Opus as [TASK_B_RUN4.md](TASK_B_RUN4.md) asks. Run this in a new session, on Opus.

## Prompt

> You are the second reviewer of task B's fourth run, on the tag `task-b-4` (e320d2a). Review for
> safety only: ways in which a printed sheet, a review square or the web map could omit or
> misrepresent airspace, obstacles, sites or their heights and limits without the reader being
> told. Fix nothing. Report; do not diagnose root cause or propose fixes.
>
> Read first: docs/TASK_B_RUN4.md (the original brief, including its budget and method rules, which
> apply here), docs/TASK_B_RUN4_FINDINGS.md (the Sonnet pass you are checking),
> build/scratch/review4/prep/RESULTS.md (stage A's raw output; do not re-run it), PLAN.md 2.4, 5.6
> and 7.5 from "Safety fixes" on, docs/HOW_IT_WORKS.md section 4, docs/archive/SAFETY_FIXES_3.md
> (each fix's entry when you reach it). Use `git diff task-b-3..task-b-4 -- <file>` rather than
> reading whole files. My damaged copies and scripts are in `build/scratch/review4/` (`dmg4.py`,
> `fullbuild4.py`, `batch4.sh`, `batch5.sh`, `res/`); run builds in the container
> (`bin/airmap --sh '...'`), always on the whole-UK data, in one parallel background batch.
> Do not open images except at most two cropped ones, to settle a finding already reproduced by
> script. About 100 tool calls; stop at 150. No subagents.
>
> Do three things, in this order, and write the result to docs/TASK_B_RUN4_FINDINGS_OPUS.md in the
> form of TASK_B_RUN3_FINDINGS.md (under 300 lines):
>
> **A. Re-run and confirm or refute findings 1 to 3 of the Sonnet findings** (obstacles of 1,077 ft
> or more in metres: `dmg4.py o_tallm`; MATZ moved 4.6 km and a renamed VRP moved 30 km:
> `m_move4`, `v_newflip`; missing `reference/vrp_positions.json`: `fullbuild4.py NOVRPREC`). For
> each say what the sheet, square and web map would then show (read the build's `warnings`, not the
> log). Also say whether you think each is serious by the rule "a hazard, limit, height or position
> could be wrong with no warning a reader would see", and whether it can arise from a realistic
> source fault or only from a deliberately chosen one.
>
> **B. Audit the Sonnet pass's judgements.** From `prep/repro_raw.txt`, `prep/builds.tsv`,
> `builds3.tsv`, `diffs.txt`, `textdiff.txt`, `cmp_out.txt`, `checkpdf_*.txt` and `audit_*.txt`,
> say for each of the third run's findings 1 to 10 whether you agree with "closed / partly closed /
> open" in part 1 of the Sonnet findings, and why. Specifically check: (i) finding 3 (Limerstone
> Down) is called "closed as a warning" although the cable altitude still is not legible on the
> Solent sheet; (ii) finding 9 (red "label dropped" in tiles) was closed by reading only: confirm
> with the tile layers or the mbtiles that no review layer is drawn; (iii) part 3's claim that
> nothing airspace-related is lost on the Farnborough sheet (the LTMA name at the bottom edge,
> "2500'+", three 'D' words): compare the placed labels of the two sheets by script, per airspace,
> and say whether every airspace name that was on the `task-b-3` sheet is still named; (iv) the 19
> changed damaged copies in `builds.tsv`: is any warning lost that mattered (`a_base55` has 193
> regions against 194); (v) finding 4 (effects with no capital alarm word do not make a sheet
> INCOMPLETE): is "not serious" right?
>
> **C. Attack what the Sonnet pass skipped or only read.** Not attempted by it: an unknown site with
> no winch marker, built end to end; a record from an older version of `airspace_areas.json` (no
> `type`, `lower`, `upper`: the limits comparison is skipped silently); Channel Islands, Manx and
> Irish VRPs moved or flipped; a full sheet, review square and tile set drawn from the
> `b_nolimits` build (no top on a danger area, no base on SOLENT CTA 1); the six review squares
> not redrawn (salisbury_plain, bournemouth, malvern, portland, reading, southampton: redraw two
> from the tag and compare with `build/scratch/review4/prep/` and `cmpsheet.py`); two wind farms
> about 2 km apart, and a coastal onshore farm on ground at or under 10 ft (`WIND_LINK_SEA_M`
> applies to every turbine whose ground is 10 ft or less); the "printed over" warning names at most
> three symbols (`covers[:3]` in `labels/solve.py`); an airspace moved just under 250 m, and an
> airspace limit change that keeps both limits "plausible" for a new uuid matched by name;
> `Issues.summarised` merging more than 20 items with an identical problem and effect (does any
> merged line lose which obstacle, site or VRP is meant); the web viewer's status line counting
> lines, not items. Give each at most two attacks; stop at the first reproduction that fails.
>
> Findings must be reproduced; suspicions you could not reproduce in about 5 calls go in a short
> "unconfirmed" list. For things found sound, one line each. End with a verdict: whether anything
> serious remains, and whether the web map can be announced under HANDOVER's rule, saying where you
> disagree with the Sonnet verdict. Start the file with one line saying which model you are.
