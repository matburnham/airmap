# airmap

Open-data VFR charts of Great Britain, for printing for microlight competitions.

**Not for navigation.** This is unfinished software. Its output has not been checked or approved
by any authority and is no substitute for a current official chart, the AIP or NOTAMs.

## State

It builds aeronautical data for the whole of Great Britain, a first version of an A4 or A3 sheet
at 1:250,000 centred anywhere in it, and A4 review sheets that compare 26 km squares with the
CAA chart. [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) says what it
does and what is missing.

## Requirements

- Linux with Docker. The toolchain (QGIS, GDAL, fonts) runs in a container.
- About 30 GB of free disk space for source data.

## Use

```
docker build -t airmap-toolchain:3 -f docker/Dockerfile .
bin/airmap fetch                                           # download source data
bin/airmap aero-build                                      # airspace, sites, obstacles (all GB)
bin/airmap sheet --centre 50.85,-1.45 --paper a4 --name solent --title "Solent"
                                                           # build/sheet/solent.pdf and .qgs
bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent  # web map of a region (deploy/)
bin/airmap reference                                       # CAA chart squares, for comparison
bin/airmap compare-build --cand D --cand L                 # ground map for the review squares
bin/airmap --sh "python3 -m airmap.render.chart_sheet"     # build/chart/review_<square>.pdf, <square>.qgs
bin/airmap --sh "python3 -m pytest -q tests"               # tests (need the downloaded data)
```

How the chart looks and how much is on it is set in [settings.yaml](settings.yaml): edit, rebuild
and look. The build stops, naming the setting, if the file holds a mistake.

A sheet also takes `--portrait`. Print at actual size and measure the check lines. After `aero-build`, read the warnings at the top of
`build/aero/report.md`: when source data holds something unfamiliar the build carries on, and an
item may be missing or drawn wrongly.

## Documents

| File | Content |
|---|---|
| [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md) | Overview: pipeline, sources, our own rules, weaknesses |
| [docs/QGIS.md](docs/QGIS.md) | Opening a sheet in QGIS Desktop |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decisions made and still open |
| [PLAN.md](PLAN.md) | Requirements, decisions and progress |
| [HANDOVER.md](HANDOVER.md) | Where work stopped and what is next |

## Data and licences

The code is licensed under the GNU GPL, version 3 or later ([COPYING](COPYING)). Source data
is downloaded from NATS, Ordnance Survey and OpenStreetMap and is not part of this repository;
its attributions and terms are in [LICENSE.md](LICENSE.md).
