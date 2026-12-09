# Known issues

Things seen on the sheets and left as they are. Look here first if one comes up again.

| Seen | What happens | Why left | A possible fix | Status (organiser) |
|---|---|---|---|---|
| Round 7 | The narrow-gauge railway at Exbury Gardens (Solent) draws as a small black tangle: a short, winding line with its cross-ticks on top of one another | A real railway, correctly placed | A general rule dropping narrow-gauge systems too small to read at 1:250,000 | Accepted (2026-12-05) |
| Round 7 | Three small Essex marsh islands behind creeks under 60 m wide join the mainland | A side effect of filling creeks too narrow to draw (`rules.coast` in `settings.yaml`) | Lower `fill_creeks_m`, or protect islands above a size | Noted, not raised |
| Web map | Tiles stop at zoom 12: further in, the picture is enlarged and blurs; no more detail appears | Enough for now ([WEB.md](WEB.md)) | Zoom 13 (about 0.5 GB more), or vector tiles | Accepted as a limitation (2026-12-05) |
| Round 12 | Isle of Wight/Sandown (EGHN, a civil training aerodrome, grass) is drawn as the ordinary small aerodrome circle. The OS and CAA charts draw a circle there for a reason we have not found; the organiser expects to find similar sites | We do not know which data (ENR 5.5 training mark, no runway, grass) the charts' circle comes from, so it cannot be a rule yet | Collect the sites that show a circle on the charts, find what they share in the CSV and ENR 5.5 data, and draw the circle from that | To fix later (organiser, 2026-12-06) |
| Task B run 4 | A single obstacle of 1,077 ft or more written in metres under a feet unit is drawn at about 30% of its height with no warning (`o_tallm`: Arfon, Belmont, Caldbeck, Emley Moor, Skelton) | The fault would be in the published file; no check inside one record can see it, and comparing with the last cycle was rejected ([SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md)) | A tall-obstacle list of the checked cycle (rejected) | Accepted (2026-12-08) |
| Task B run 4 | A MATZ centre wrong by under 2 km is drawn there with no warning | The limit is set from the real distances (Leuchars is 1.5 km from its aerodrome) | A smaller limit with a listed exception | Accepted (2026-12-08) |
| Task B run 4 | A VRP not in the record of checked positions, wrong by under 60 km, is drawn there with no warning | It is checked only against its aerodrome; comparing with the last cycle was rejected ([SAFETY_FIXES_4.md](archive/SAFETY_FIXES_4.md)) | None proposed | Accepted (2026-12-08) |
