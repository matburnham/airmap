# Adjusting the chart style in QGIS Desktop

Each run of the review sheets also writes a QGIS project per square,
`build/chart/<square>.qgs`, holding our layers as styled. If you copy a project to another computer,
take its `<square>_attachments.zip` (written by QGIS) with it, along with the rest of
the repository folder.

## Install (once)

1. Install QGIS Desktop 4.4, the version the build uses (3.32 is too old):
   `sudo apt install qgis`, or `flatpak install flathub org.qgis.qgis`. If several
   versions are installed, check which one opens (**Help > About**).
2. Install the chart fonts on the computer that runs QGIS, or it substitutes others and
   text looks different. On Linux, from the repository folder:
   `mkdir -p ~/.local/share/fonts && cp -r fonts/* ~/.local/share/fonts/ && fc-cache -f`
   On Windows, select the `.ttf` files under `fonts/`, right-click and **Install**, then
   restart QGIS.

## Open a square

1. From the repository folder: `qgis build/chart/salisbury_plain.qgs`
2. Straight away, **Project > Save As** under a new name in the same folder, for example
   `salisbury_plain_edit.qgs`. The next build overwrites the original.
3. Zoom as you like: each layer has a symbology reference scale of 1:250,000, so lines,
   symbols and text keep their proportion to the map. Sizes entered in the styling panel
   are the printed sizes at 1:250,000.
4. The chart scan is the last layer, switched off. Tick it (and untick ours, or drag it
   to the top and lower its opacity in this edited copy only) to compare.

## Why the map window differs from the PDF

- **The map window places labels itself**, for whatever area and size it is showing, so
  names move, appear or vanish. To see exactly what is printed, open **Project > Layouts >
  review sheet**: it is the page in the PDF (rendered here from a saved project, it
  matched pixel for pixel when checked in QGIS 3.44; not rechecked in 4.4).
- **Fonts:** without the Fira fonts (Install, step 2) text is substituted, with other
  widths and so other placement.
- **QGIS version:** a version other than 4.4 may place labels differently.
- **Scale:** at other than 1:250,000 there is more or less room per label, so the map
  window may show or drop different names.

On a sheet (`airmap sheet`) the build places almost every name itself (setting
`labels.placed_by_build`; [LABELS.md](LABELS.md)), and QGIS draws each at the spot given, so the
window and the PDF agree for those. Road numbers, river names and contour figures are still QGIS's.
The group **Labels (placed by the build)** at the top of the layer panel holds the placer's layers:
`label point`, `label line` and `label leader` are on; switch on `label box` (each label's
footprint) and `label dropped` (red: what did not fit, with its kind and the reason) to see why a
name is missing. `label dropped` is never printed.

Positions of names come from the build, not from QGIS; moving one needs a change to a rule in the
build. Dragging a label with the Move Label tool is not supported (not tried on these layers): say
instead which general rule the move points to. Review squares (`chart_sheet`) and web tiles still
use QGIS placement.

## Change something

- **F7** opens the Layer Styling panel. Choose a layer: "aero airspace", "aero cas_band",
  "aero site_ring", "D road" and so on.
- Symbol tab: colours, widths, dot size and spacing, dash pattern. Layers with several
  rules list one symbol per rule; double-click a rule.
- Labels tab (the "abc" icon): text size, colour, halo, wrapping.
- Do not use layer opacity, blend modes or draw effects: they turn the printed PDF into
  a picture. Use the opacity of a colour instead.

## Hand it back

Many colours, widths and sizes can be changed without QGIS, in `settings.yaml` at the top
of the repository. If you tried something in QGIS instead, save, then say which file you edited
and roughly what you changed: Claude reads your project and copies the values into
`settings.yaml`. An automatic comparison is not written. Changes to shapes or positions of data (not style) cannot be made
this way.
