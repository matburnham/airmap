# Web map: feasibility (2026-12-05)

Asked after the first printed sheet. Nothing here is decided or built.

## Short answer

A static tiled map of Great Britain on GitHub Pages is plausible: about 0.3 GB, one URL for QGIS and
react-map-gl, no server. The work is not the hosting but building the whole country seamlessly.

## Measured (2 cores, 7 GB RAM)

| What | Result |
|---|---|
| A4 sheet, from downloaded data | 4 min: relief 11 s, ground map 3 min, drawing the rest |
| Ground map, 25 km square | 45 s, 0.3 GB memory |
| Ground map, 100 km square (around Reading) | 10.5 min, 2.5 GB memory, 17 MB on disk |
| Sample tiles from the Solent sheet, mean per 256 px tile, zoom 12 (66 tiles) | WebP q80 14 KB, WebP q90 18 KB, 256-colour PNG 20 KB |
| The same, zoom 11 (10 tiles) | 19 KB, 25 KB, 30 KB |
| GitHub Pages byte-range request (on pages.github.com) | Honoured (206), any origin allowed |

## Estimated for Great Britain

| What | Estimate | Basis |
|---|---|---|
| Ground map build | 5 to 10 hours, one block at a time | 2,858 10 km tiles hold land; 55 blocks of 100 km; 10.5 min for a busy one |
| Drawing tiles | Under an hour | Extrapolated from 76 tiles in a few seconds; a national project will be slower per tile |
| Tiles, zoom 8 to 12 | About 13,500 tiles, 0.3 GB | About 10,000 at zoom 12; the Solent is denser than average |
| Adding zoom 13 | About 0.75 GB in all | Not measured |
| Ground map layers on disk | Under 1 GB | 17 MB per 100 km block |
| Downloads on a new machine | About 12 GB | OS about 9.5 GB, OpenStreetMap 2.2 GB; already here (26 GB unpacked, 31 GB free) |
| Download for a new AIRAC cycle | About 11 MB | NATS files only |

An AIRAC change should need only the aeronautical build (about 1 min) and new tiles, except that
bay and water names are placed to avoid VRP boxes and airspace names, and that step is now part of
the ground map. It should be separated.

## Giving QGIS a URL

| Way | In QGIS | Hosting | For | Against |
|---|---|---|---|---|
| **XYZ tiles** (`…/{z}/{x}/{y}.png`) | Built in, every version | Static | Simplest; also feeds react-map-gl, Leaflet and phone apps | Thousands of files; fixed zooms; picture only |
| WMTS | Built in | Static (a capabilities file beside the tiles) | Tells QGIS the extent and zooms | Little else gained; can be added later |
| WMS (QGIS Server) | Built in | A server running the container | Sharp at any scale, printable from QGIS | Cost, upkeep, slow on dense areas; labels move between requests |
| PMTiles (raster) | Not in our QGIS: reading raster PMTiles needs GDAL 3.14, ours is 3.12.2 | Static, one file | One file to publish | QGIS users cannot use the URL yet |
| MBTiles download | Built in | Any download | Works offline | A download each cycle, not a URL |
| GeoTIFF (cloud optimised) | Built in, by URL | Static with range requests | Native resolution, no tiling scheme | Larger; poor on the web map |
| Vector tiles | Built in | Static | Small, restylable | Needs a second style and loses the chart's label placement; rejected in PLAN 5.1 |

Recommended: XYZ tiles. PMTiles for the web map only when it earns its place.

## PMTiles and hosting

PMTiles is a good fit for the web map and a poor one, for now, for QGIS. react-map-gl reads it
through the `pmtiles` package (with MapLibre, registered once at start-up).

| | GitHub Pages | Cloudflare R2 |
|---|---|---|
| Free allowance | 1 GB site; 100 GB a month, soft | 10 GB stored; no charge for traffic; 10 million reads a month |
| Catches | Git refuses files over 100 MiB; committing 0.3 GB each cycle bloats history; not for running an online business | An account; XYZ addresses from a PMTiles file need a small Worker (or upload the tiles singly) |
| Verdict | Enough for zoom 8 to 12 | The step up, for zoom 13, older cycles or heavy use |

On Pages, publish from a GitHub Actions deployment (or a branch replaced each time), not by adding
tiles to the code repository. Plain XYZ files avoid the 100 MiB limit; whether one large PMTiles
file can be published through Actions has not been tried.

With react-map-gl, XYZ tiles need no extra package:

```jsx
<Source id="airmap" type="raster" tiles={[`${BASE}/{z}/{x}/{y}.png`]}
        tileSize={256} minzoom={8} maxzoom={12} attribution={CREDITS}>
  <Layer id="airmap" type="raster" />
</Source>
```

## What the sample tiles showed

Rendering tiles straight from a sheet project works, but not well enough to publish:

- The sea is the page background, not a layer; the tile export has to set it.
- A VRP name box (Beaulieu) was missing at zoom 12 and present at zoom 11. Cause not checked.
- Some placements are made per sheet (names at sheet edges, VRP boxes, water names) and need a
  national equivalent.
- Ground map blocks have to join without seams: generalised shapes, name selection and spacing rules
  at block edges. Not built, and the main piece of work.
- The size of text on screen follows from the zoom and resolution chosen. Judge it in a browser.
- The sheet's notices, "not for navigation", data dates and any red warnings are in the margin.
  Tiles carry none of them, so the viewer must, and a bare QGIS URL cannot.

## Our own interface

A static React page on the same tiles can show the map, pick a sheet frame (drawn to scale) and
plot routes (saved as GPX or GeoJSON in the browser). Only making the PDF needs computing:

| Way | Cost |
|---|---|
| The page gives the `airmap sheet` command to run | Nothing |
| A GitHub Actions job | Free on a public repository; needs the national ground map stored where it can fetch it; slow to start |
| A small server running the container | Money and upkeep; about 1 min a sheet if the national ground map is built beforehand (inferred), 3 GB memory |

## Suggested order

1. Build one large region in blocks and make the joins good.
2. Tile export, and a minimal viewer carrying the notices.
3. Publish (after PLAN section 9 and the safety review: a public URL distributes unchecked airspace).
4. Basemap on airfieldmap.com; then frame picking and routes.

## Sources

[GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits),
[large files](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github),
[GDAL raster PMTiles](https://gdal.org/en/latest/drivers/raster/pmtiles.html),
[R2 pricing](https://developers.cloudflare.com/r2/pricing/),
[PMTiles with MapLibre](https://docs.protomaps.com/pmtiles/maplibre).
