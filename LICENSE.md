# Licences and attributions

## Code

Copyright 2026 Mat Burnham.

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation, either version 3 of
the License, or (at your option) any later version. It is distributed in the hope that it will
be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
FITNESS FOR A PARTICULAR PURPOSE. The full text is in [COPYING](COPYING).

## Data

The data is downloaded from its publishers when the software runs. It is not part of this
repository. Anything made from it, including a printed sheet, must carry these attributions:

| Source | Attribution and terms |
|---|---|
| Ordnance Survey OpenData | Contains OS data © Crown copyright and database right 2026. [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |
| OpenStreetMap | © OpenStreetMap contributors. [Open Database Licence](https://www.openstreetmap.org/copyright). A printed sheet needs the attribution; a published database derived from OpenStreetMap must also be shared under the same licence |
| NATS (AIP, obstacle, VRP and aerodrome data) | Aeronautical data from NATS, transformed. [NATS terms](https://nats-uk.ead-it.com/cms-nats/opencms/en/agb/): for aviation use only; not for resale; the original files may not be redistributed. Responsibility for accuracy rests with whoever publishes the result |

State the AIRAC date of the aeronautical data on anything you issue.

The CAA 1:250,000 chart is used on local review sheets for comparison only. It is © CAA. Nothing
is traced or copied from it, and neither it nor those sheets may be published from this project.

`reference/matz_overrides.yaml` quotes short remarks from the UK AIP to identify the entries it
applies to.

## Not for navigation

Output from this software has not been checked or approved by any authority. It may be out of
date, incomplete or wrong, and comes with no warranty of any kind. Do not use it for navigation.
Use current official charts, the AIP and NOTAMs.

## Third-party material in this repository

| Material | Licence |
|---|---|
| Fira Sans and Fira Sans Condensed ([fonts/](fonts/)) | SIL Open Font License 1.1 ([fonts/OFL.txt](fonts/OFL.txt)) |
| Symbols ([airmap/render/symbols/](airmap/render/symbols/)) | Original drawings made for this project; GPL-3.0-or-later, as the code |

The software runs on QGIS, GDAL, PROJ, osmium-tool, Shapely, pyproj, PyYAML and PyMuPDF, each
under its own licence.
