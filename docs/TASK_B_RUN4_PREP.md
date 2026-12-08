# Task B, fourth run, stage A: the mechanical work (run on Sonnet)

Run this in a new session, on Sonnet, **before** [TASK_B_RUN4.md](TASK_B_RUN4.md) (stage B, Opus),
and after all 23 fixes of [SAFETY_FIXES_3.md](archive/SAFETY_FIXES_3.md) are built. This stage
runs things and records raw results. It does **not** judge, diagnose or write findings: Opus does
that from your table. Do not open images. Do not spawn subagents. Aim for about 60 tool calls.

## Prompt

> Read docs/TASK_B_RUN4.md (only to know what stage B will need), docs/TASK_B_RUN3.md and
> docs/TASK_B_RUN3_FINDINGS.md (for the reproductions and the names of the damaged copies). Write
> everything to `build/scratch/review4/prep/`, ending with `RESULTS.md`, which is all Opus will
> read. Do not edit any file under `airmap/`, `docs/` or `reference/`.
>
> 1. **Pin.** `git tag task-b-4` (if it exists, record where it points and whether it is HEAD).
>    Record `git log --oneline task-b-3..task-b-4`. Make a worktree of `task-b-3` at
>    `build/scratch/review4/wt3` if there is none.
> 2. **Damaged copies.** List every damaged copy in `build/scratch/review/`, `review2/` and
>    `review3/` with the source key it replaces (`aixm`, `obs`, `enr22`, `enr55`, `vrp`), taking
>    the pairing from the scripts (`run3.sh`, `rerun_all.sh`, the findings files). If a copy has
>    gone, say so and do not re-make it. Write `copies.tsv`.
> 3. **Builds.** Time one `build/scratch/review2/fullbuild.py` run on the undamaged data. Then
>    run every copy through `fullbuild.py` in parallel (as many at once as memory allows, each to
>    its own OUT under `prep/out/`), with `NW=40`. Write `builds.tsv`: copy, stopped or completed,
>    warning count, CAS regions, hidden ATZs, and the warning lines (source | item | problem |
>    effect) verbatim. Do the same for the same copies at `task-b-3` (in the worktree) into
>    `builds3.tsv`, so the two can be compared row by row. The undamaged row must be copied
>    out in full.
> 4. **Third run's reproductions.** For each of findings 1 to 10 and the nine untrue claims of
>    TASK_B_RUN3_FINDINGS.md, run the reproduction exactly as written, at the tag. Record the
>    command and its raw output (trimmed to 30 lines) in `repro.md`. Do not say closed or open.
>    If a reproduction cannot be run as written, record why.
> 5. **Outputs.** Redraw (or use the current) Solent sheet, Farnborough test sheet, two review
>    squares and the Solent tiles at both tags, using the commands in PLAN and
>    `build/scratch/review3/` (`resheet3.py`, `cmpsheet.py`, `cmptiles.py`). Record the
>    pixel-difference counts, the `pdftotext` diff (trimmed to 60 lines per sheet), the gpkg
>    layer and feature-count diffs, the output of `labels/audit.py` and of `check_pdf` on both
>    sheets, and file hashes. Do not view the images.
> 6. **Tests.** Run the whole test suite once. Record the pass and fail counts and the names and
>    first error line of any failure.
> 7. **Write `RESULTS.md`:** the timing, one table per step above (pointing to the files for the
>    long ones), then a list headed "Differences from task-b-3" containing every row of
>    `builds.tsv` or output that differs from `builds3.tsv` or the task-b-3 outputs, with no
>    comment on whether it matters. End with a list of anything you could not run and why.
