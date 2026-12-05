# Open decisions

Two choices are waiting for you. Neither blocks a sheet for any point in GB.

## 1. Where should style live?

Today colours, widths and type sizes are in two Python modules (`render/style.py`, about 620
lines, and `render/aero_style.py`, about 450). Sizes that the build also needs (to keep names
off symbols) are now together in `airmap/dimensions.py`.

| | A. Stay in Python, tidied | B. One editable file (`style.yaml`) | C. QGIS style files (QML) |
|---|---|---|---|
| What you edit | Python modules | A short, commented list of colours, sizes and rule values | Layers in QGIS Desktop, then save |
| Edit without reading code | No | Yes | Yes, by mouse |
| See the effect | Rebuild | Rebuild | Immediately on screen |
| One place for a size used by both build and drawing | Yes (`dimensions.py`) | Yes | No: the build would have to read it back out of QML, or hold a copy |
| Reviewing a change in git | Clear | Clearest | Poor: long machine-written XML |
| QGIS versions (build 3.44, yours 4.4) | One version to satisfy | One version to satisfy | Files saved in 4.4 may not load as intended in 3.44 |
| Rules that vary by feature (label wording, priorities, band geometry) | Natural | Stay in Python | Expressions buried in XML; band geometry stays in Python anyway |
| Work to get there | Small: move constants into named tables | Medium: choose the settings, read and check them | Large: write out every layer, rewrite the loading, then compare all sheets |
| Main risk | You cannot easily change it | The file only offers what was put in it | Two sources of truth in practice |

**Recommendation: B**, kept small. It covers what you have asked to change in reviews (colours,
line widths, symbol and type sizes, thresholds), and it can hold the rules in question 2 below.
PLAN 5.1 originally said C. I would drop that: the labels and airspace geometry are driven by
code, so QML could only ever hold part of the style. You can still experiment in QGIS Desktop and
tell us the numbers.

## 2. Do you want to change our own rules yourself?

What the question means: [HOW_IT_WORKS.md](HOW_IT_WORKS.md) section 6 lists choices we made
because the chart's rule is not published, for example "spot heights need 150 ft of prominence"
or "masts within 1.5 km merge into the tallest". Today changing one means editing a number in
Python, so in practice you ask in a review and wait for the next round.

The alternative is to put those numbers in the same file as the style, so you can change one,
rebuild and look.

| | Rules stay in code | Rules in the settings file |
|---|---|---|
| Trying "2 km instead of 1.5 km" | Ask for it | Edit, rebuild (a few minutes), compare |
| Understanding what a number does | Read the code | Each needs a plain description beside it |
| Risk | Slow to tune | A careless value could hide hazards (merge too many masts, say) |

Suggested split, if you want it:

- **Yours to tune** (appearance and clutter): spot heights, town and village selection,
  built-up areas, woods and lakes, roads, cliffs, power stations, bay and water names.
- **Kept in code** (what is shown as a hazard, and read from the AIP): which airspace is drawn,
  height limits, MATZ exceptions, wind farms and cables, aerodrome merging. Obstacle merging
  distance could go either way; I would keep it in code, with its tallest-is-printed guarantee.

**Questions:** do you want to tune the first group yourself? Anything to move between groups?

## 3. Code licence

You asked to discuss this before deciding. Not legal advice.

What constrains it: the drawing code is written against QGIS's Python interface. QGIS is GPL
version 2 or later, and the usual view in the QGIS community is that code built on it, if
distributed, must be under a GPL-compatible licence. The other libraries used by `airmap/`
(Shapely, pyproj, GDAL, PyYAML) are permissive. PyMuPDF is AGPL; only the first trial in
`spike/` imports it, though the container installs it. osmium-tool (GPL) is run as a separate
program.

This choice covers the code only. Sheets you print are governed by the data terms in
[LICENSE.md](../LICENSE.md).

| Option | Others may | They must | Fits QGIS | Suits you if |
|---|---|---|---|---|
| **GPL-3.0-or-later** | Use, change, share, sell | Share source of distributed versions under the GPL | Yes, simplest | You want improvements to stay open |
| **MIT** (or Apache-2.0, which adds a patent grant) | Anything, including closed products | Keep your notice | Compatible; the whole as run with QGIS still follows the GPL | You want parts such as the AIXM reader reused anywhere |
| **AGPL-3.0-or-later** | As GPL | Also share source if they only run it as a web service | Yes | A web version is likely and you want hosted forks shared |
| **No licence** (now) | Read it | Ask you for anything else | Fine while only you distribute nothing | You are not ready for others to use it |

Things that would change my answer:

- Do you want other competition organisers to use it? Then pick one now; without a licence they
  may not.
- Would you mind someone selling a product built on it, without giving changes back? If yes, GPL
  or AGPL. If not, MIT is possible.
- Might you move away from QGIS later? MIT keeps more options for the parts that do not use it.
  As sole author you can also relicense your own code later; contributions from others would
  need their agreement.

**Recommendation: GPL-3.0-or-later.** It fits QGIS without any argument about boundaries, and
suits a free tool for a small community.
