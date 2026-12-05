# airmap

Open-data VFR charts of Great Britain, for printing for microlight competitions.

**Not for navigation.** This is unfinished software. Its output has not been checked or approved
by any authority and is no substitute for a current official chart, the AIP or NOTAMs.

## State

It builds aeronautical data for the whole of Great Britain, and A4 review sheets that compare
26 km squares at 1:250,000 with the CAA chart. It cannot yet make a flyable sheet of an area you
choose; that is the next milestone. [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) says what it
does and what is missing.

## Requirements

- Linux with Docker. The toolchain (QGIS, GDAL, fonts) runs in a container.
- About 30 GB of free disk space for source data.

## Use

```
docker build -t airmap-toolchain:1 -f docker/Dockerfile .
bin/airmap fetch                                           # download source data
bin/airmap reference                                       # CAA chart squares, for comparison
bin/airmap aero-build                                      # airspace, sites, obstacles (all GB)
bin/airmap compare-build --cand D --cand L                 # ground map for the review squares
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf, <square>.qgs
bin/airmap --sh "python3 -m pytest -q tests"               # tests (need the downloaded data)
```

Print review sheets on A4 at actual size. After `aero-build`, read the warnings at the top of
`build/aero/report.md`: when source data holds something unfamiliar the build carries on, and an
item may be missing or drawn wrongly.

## Documents

| File | Content |
|---|---|
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | Overview: pipeline, sources, our own rules, weaknesses |
| [docs/QGIS.md](docs/QGIS.md) | Opening a sheet in QGIS Desktop |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions still open |
| [PLAN.md](PLAN.md) | Requirements, decisions and progress |
| [HANDOVER.md](HANDOVER.md) | Where work stopped and what is next |

## Data and licences

Source data is downloaded from NATS, Ordnance Survey and OpenStreetMap and is not part of this
repository. Attributions and terms are in [LICENSE.md](LICENSE.md). No licence has yet been
chosen for the code.
