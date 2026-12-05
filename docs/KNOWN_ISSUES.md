# Known issues

Things seen on the sheets and left as they are. Look here first if one comes up again.

| Seen | What happens | Why left | A possible fix | Status (organiser) |
|---|---|---|---|---|
| Round 7 | The narrow-gauge railway at Exbury Gardens (Solent) draws as a small black tangle: a short, winding line with its cross-ticks on top of one another | A real railway, correctly placed | A general rule dropping narrow-gauge systems too small to read at 1:250,000 | Accepted (2026-12-05) |
| Round 7 | Three small Essex marsh islands behind creeks under 60 m wide join the mainland | A side effect of filling creeks too narrow to draw (`rules.coast` in `settings.yaml`) | Lower `fill_creeks_m`, or protect islands above a size | Noted, not raised |
| Web map | Tiles stop at zoom 12: further in, the picture is enlarged and blurs; no more detail appears | Enough for now ([WEB.md](WEB.md)) | Zoom 13 (about 0.5 GB more), or vector tiles | Accepted as a limitation (2026-12-05) |
