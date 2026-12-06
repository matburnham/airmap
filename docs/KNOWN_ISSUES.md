# Known issues

Things seen on the sheets and left as they are. Look here first if one comes up again.

| Seen | What happens | Why left | A possible fix | Status (organiser) |
|---|---|---|---|---|
| Round 7 | The narrow-gauge railway at Exbury Gardens (Solent) draws as a small black tangle: a short, winding line with its cross-ticks on top of one another | A real railway, correctly placed | A general rule dropping narrow-gauge systems too small to read at 1:250,000 | Accepted (2026-12-05) |
| Round 7 | Three small Essex marsh islands behind creeks under 60 m wide join the mainland | A side effect of filling creeks too narrow to draw (`rules.coast` in `settings.yaml`) | Lower `fill_creeks_m`, or protect islands above a size | Noted, not raised |
| Web map | Tiles stop at zoom 12: further in, the picture is enlarged and blurs; no more detail appears | Enough for now ([WEB.md](WEB.md)) | Zoom 13 (about 0.5 GB more), or vector tiles | Accepted as a limitation (2026-12-05) |
| Round 12 | Isle of Wight/Sandown (EGHN, a civil training aerodrome, grass) is drawn as the ordinary small aerodrome circle. The OS and CAA charts draw a circle there for a reason we have not found; the organiser expects to find similar sites | We do not know which data (ENR 5.5 training mark, no runway, grass) the charts' circle comes from, so it cannot be a rule yet | Collect the sites that show a circle on the charts, find what they share in the CSV and ENR 5.5 data, and draw the circle from that | To fix later (organiser, 2026-12-06) |
