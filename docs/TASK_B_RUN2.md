# Task B, second run: review the safety fixes and what came after

Run this in a new session, on Opus, **after** the changes that alter what is printed (HANDOVER, "to do" items 5 to 9) so
that the review is of the code that will be published. Pin the commit: start by running `git tag task-b-2` and review that
tag, so later commits do not move the target. The first run is described in [archive/OPUS_TASK.md](archive/OPUS_TASK.md)
(prompt B), its findings in PLAN.md 7.5, and the fixes in [archive/SAFETY_FIXES.md](archive/SAFETY_FIXES.md).

## Prompt

> Read PLAN.md sections 2.4, 5.6 and 7.5, docs/HOW_IT_WORKS.md section 4 and docs/archive/SAFETY_FIXES.md. Review the
> code at the tag `task-b-2` **for safety only**: ways in which a printed sheet, a review square or the web map could omit
> or misrepresent airspace, obstacles, sites or their heights and limits without the reader being told. Fix nothing
> without being asked. Report findings, most serious first, each with a way to reproduce it, and say what you looked at
> and found sound.
>
> Three parts.
>
> **1. Do the nine safety fixes work, and can they be got round?** Diff `530a1a8..task-b-2` for the fix commits
> (`Safety fix 1` to `9`) and read each against its entry in SAFETY_FIXES.md. For each fix, try to defeat it with damaged
> copies of the sources under `build/scratch/` (the first run's damaged files are in `build/scratch/review/`, made with
> `damage.py`; make new ones). The first run's damaged files were only partly tried through the whole `build.run`:
> the swapped-coordinate and namespace-changed obstacle files were covered only by unit tests of `airmap/aero/sanity.py`.
> Run them through `bin/airmap aero-build` and check the build stops. Questions to answer:
> - Can a source still parse to something plausible but wrong (a unit, a datum, a column shifted, a limit swapped with
>   its reference, FL against ALT, M against FT) with no warning? What does `airmap/aero/sanity.py` not see?
> - Can a warning be lost between the build and the page: deduplication in `Issues.add`, the bounding box and the 10 km
>   pad, the "other warnings" count, page 2 of the PDF, the web viewer's filter, the review squares?
> - Does `INCOMPLETE SHEET:` appear whenever something is not drawn or the wrong shape?
> - Can the ELSE rules in `airmap/render/aero_style.py` and `tests/test_style_rules.py` miss a layer or attribute?
> - `reference/coast_checked.yaml`: can a stale entry hide a changed boundary?
>
> **2. The label placer (`airmap/labels/`, docs/LABELS.md) now decides what text is printed.** Airspace names and limits,
> obstacle figures, winch and cable heights, aerodrome names, ICAO codes and elevations, VRPs and P/R/D idents are all
> placed by the build and drawn pinned. Look for ways a tier 1 label can be dropped, overlapped, moved off its feature,
> cut by the frame, hidden under another label or drawn at the wrong angle with **no sheet warning**:
> - `labels/solve.py` (the last-resort step), `run.py` (`KINDS`, `place_page`), `sheet_edges.tier1_problems`,
>   `kinds.py` (airspace area floors, `FLOOR_MM2`), `graticule.py`, `write.py`;
> - a label whose feature is partly off the page, a label of a very long name, two obstacles at the same point, a region
>   under the floor, a wind-farm group, a heliport inside a CTR;
> - blocks (`sheet_edges.build_blocks`) for the web map: a label lost or doubled at a block join, a feature owned by two
>   blocks or by none;
> - the PDF check (`labels/check_pdf.py`) and the audit (`labels/audit.py`): do they check what they claim to? They found
>   a few names they could not match in the PDF's text.
> Try it with deliberately awkward data: a dense test sheet (`build/scratch/farnborough_test/`), an area with many
> obstacles, and one with no ground map built.
>
> **3. Other safety-relevant changes since the first run.** `git log --oneline 530a1a8..task-b-2` and the rounds listed in
> PLAN 7.5: the 1 NM site ring as ground geometry, the ATZ hiding and joining, class D dashes, obstacle grouping
> (`airmap/aero/obstacle_groups.py`: masts merge within 1.5 km of the tallest; can a taller mast be hidden?), the
> graticule (interval and figures), disused airfields, minor runways, dual carriageways, and whatever the "to do" items
> in HANDOVER changed. Also the web path (`airmap/web/`, `deploy/`): the notices and warnings the viewer carries, what a
> bare tile address shows without them, and the airspace data's date.
>
> Also: check the claims in PLAN.md and HOW_IT_WORKS.md section 4 against the code. Report any that are untrue.

## What the organiser does with the result

A findings list. If anything serious is found, write a plan in the style of `archive/SAFETY_FIXES.md` (one fix, one
commit, a test for each), build it, and run a third, shorter pass over only the fixes. Nothing is announced publicly
until a run finds nothing serious.
