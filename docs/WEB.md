# Web map: options and trade-offs (2026-12-05)

The options as weighed before building. Since built, for a region: the two size fixes, tile export,
a viewer and a Dokploy Compose file ([deploy/README.md](../deploy/README.md); PLAN 7.5). Where this
page and those differ, they are right. Sizes marked "measured" come from the Solent area or a 100 km block on the
development machine (2 cores, 7 GB RAM); figures for Great Britain are scaled up from those.

## Recommendation

| Choice | Recommended |
|---|---|
| Tiles | Raster, zoom 8 to 12, drawn by QGIS from the chart style (organiser: "I think I agree") |
| Vector | Later, and only as an overlay for things to click or switch on (airspace, routes) |
| Packaging | One PMTiles file, replaced each AIRAC cycle (a close call; see "On the CX33 with Docker") |
| Hosting | The Hetzner CX33: `pmtiles serve` behind the web server, giving QGIS and the web the same XYZ address |
| QGIS | A small project or connection file pointing at that address; an offline MBTiles download if wanted |
| PDF on a server | Later. Build the national layers on the development machine and upload them; about 5 GB is acceptable (organiser), smaller preferred |

## Zoom 12 is the limit (accepted, organiser 2026-12-05)

Zoom 12 is the deepest level made. At 51°N a pixel is 24 m of ground, equal to about 265 dpi on the
1:250,000 chart. Zooming further enlarges those pixels: text and lines grow and blur, and no detail
appears. Zoom 13 would add about 0.4 to 0.5 GB for Great Britain (estimated) and holds no more
detail than the chart has, only sharper edges.

## Raster or vector tiles

Measured on the Solent sheet area (about 3,200 km²), zoom 8 to 12:

| | Raster | Vector |
|---|---|---|
| This area | About 3 MB (WebP q90; estimated from 76 sample tiles) | 1.7 MB (built; geometry and attributes, no style) |
| Great Britain (estimated) | About 0.3 GB | About 0.15 to 0.2 GB |
| Looks like the PDF | Yes: same style, same renderer, same label placement | No: a second style in MapLibre, with its own label placement |
| Work | Tile export and national joins | The same joins, plus rewriting the whole style: reversed class boxes on curved names, dotted ATZs, scallops, hatching, pylons, obstacle figures |
| Beyond zoom 12 | Blurs | Stays sharp |
| High-resolution screens | Sharp only at reduced size | Sharp |
| Rotating the map (track up) | Names rotate too | Names stay upright |
| Clicking a feature for its details | No | Yes |
| Switching layers off | No | Yes |
| QGIS | XYZ layer, built in, looks right at once | Vector tile layer is built in; needs the second style, imported only in part |
| New AIRAC cycle | Redraw all tiles (under an hour, estimated) | Remake the aeronautical layer only |
| Risk | Little | Two styles drift apart; hazards have to be checked twice |

**Raster is the better choice for a chart.** The value of the project is the cartography, and raster
keeps it. PLAN 5.1 rejected a second style for this reason, and the size saving is modest.
Vector earns its place as a thin layer over the raster: airspace outlines as GeoJSON or vector
tiles, drawn transparently, so that a click names the airspace and its limits (`aero.gpkg`, all of
GB, is 11 MB).

## Ways of delivering tiles

| Way | In QGIS | Server | For | Against |
|---|---|---|---|---|
| XYZ files (`/{z}/{x}/{y}.png`) | Built in | Any static host | Simplest; every client reads it | About 13,500 files each cycle |
| PMTiles, served as XYZ by `pmtiles serve` | Built in (sees XYZ) | A small program | One file to publish, XYZ to clients | A process to keep running |
| PMTiles, read directly | Not raster: needs GDAL 3.14, ours is 3.12.2 | Any static host with byte ranges | One file, no program | Web only (`pmtiles` package) |
| WMTS | Built in | Static (a capabilities file beside XYZ tiles) | Tells QGIS extent and zooms | Little else; can be added |
| WMS (QGIS Server) | Built in | The container, running | Sharp at any scale; picks up changes at once | Memory and upkeep; slow in dense areas; labels move between requests |
| MBTiles download | Built in, offline | Any download | Works with no connection | A new download each cycle |
| Cloud-optimised GeoTIFF | Built in, by address | Static with byte ranges | One file, native resolution | Larger; not for the web map |

### What PMTiles adds over plain files

| | Plain XYZ files | PMTiles |
|---|---|---|
| Publishing | Copy about 13,500 files | Copy one file |
| Changing cycle | Swap a folder; a half copy shows mixed cycles unless care is taken | Rename one file: all or nothing |
| Keeping old cycles | Folders of files | One file each |
| Identical tiles (open sea) | Stored every time | Stored once |
| Extent, zooms, credits | Kept elsewhere | Inside the file |
| Reading it | Anything | A library in the web page, or `pmtiles serve`; not raster in our QGIS |
| Changing one tile | Copy one file | Rewrite the archive |
| Size and speed | Same tiles, same speed for practical purposes | |

It adds tidiness and safe publishing, not quality or speed. Made by drawing tiles to MBTiles and
running `pmtiles convert`.

## A single QGIS file

Three different things could be meant:

| What | Size, Great Britain | Offline | Looks like the chart | Updates |
|---|---|---|---|---|
| **Project or layer file pointing at the tile address** | A few KB | No | Yes (to zoom 12) | By itself, if the address stays the same |
| **MBTiles of the raster map** | About 0.3 GB (estimated) | Yes | Yes (to zoom 12) | Download again each cycle |
| GeoPackage of the vector data with styles | About 0.4 GB (estimated from 5 MB per 3,500 km²) | Yes | Only near 1:250,000, and only with our fonts and symbols; QGIS places the names afresh | Download again |

All are plausible and none is massive. **Prefer the address:** everyone gets the current cycle.
Offer the MBTiles for use in the field. The GeoPackage suits someone who wants to edit the chart,
not read it; it is also the least likely to look right on another machine (not tried).

A tile map carries none of the sheet's notices. Put the data date and "not for navigation" in the
layer's attribution and name, and in the tiles themselves if a bare address is to be shared.

## Hosting: Hetzner CX33 or a free service

CX33: 4 shared vCPU, 8 GB RAM, 80 GB disk, 20 TB traffic a month (third-party listings; check your
console, and what the server already uses).

| | Hetzner CX33 | Cloudflare Pages (free) | Cloudflare R2 (free tier) | GitHub Pages |
|---|---|---|---|---|
| Space | Whatever is free of 80 GB; tiles need 0.3 GB a cycle | 20,000 files, 25 MiB each | 10 GB | 1 GB site |
| Traffic | 20 TB a month | Not limited on the page checked | No charge; 10 million reads a month | 100 GB a month, soft |
| Zoom 8 to 12 as files | Yes | Yes (about 13,500 files; little room) | Yes (uploading counts against 1 million writes) | Yes |
| One 0.3 GB PMTiles file | Yes | No | Yes | Not tried |
| XYZ address from PMTiles | `pmtiles serve` | No | Needs a Worker: 100,000 requests a day free, roughly 1,000 map sessions | No |
| Making PDFs | Yes | No | No | No |
| Needs | Your upkeep, a certificate, a domain | An account | An account and a domain on Cloudflare (the `r2.dev` address is rate limited, for development) | A public repository on a free account |
| Speed | One site in Europe; fine for the UK | Worldwide cache | Cached through your domain | Cached |

**Space and bandwidth on the CX33 are ample for tiles.** A map session of 100 tiles is about 2 MB,
so 20 TB is some millions of sessions.

- Use the CX33 if you want PDFs from the same place later, no file or request limits, and one thing
  to understand.
- Use Cloudflare Pages if you want nothing to maintain and zoom 12 stays the limit.
- Both together is possible: the CX33 as the source with Cloudflare's cache in front. Check
  Cloudflare's terms for serving mostly images before relying on it.

## On the CX33 with Docker: one PMTiles file or many files

| | One PMTiles file and a `protomaps/go-pmtiles` container | Plain files and a web server |
|---|---|---|
| New moving parts | One small container (a single program) | None, if a Caddy or nginx container already serves files; else one |
| Publishing a cycle | Upload one file, then rename it over the old one | Upload about 13,500 files, then switch a folder link |
| Half-finished upload | Cannot be served | Can, without the folder switch |
| Old cycles | One file each | One folder each |
| Looking at a single tile | `pmtiles tile` | Open the file |
| Getting files back | No single command; keep the MBTiles on the build machine | Already files |

**Recommended: one PMTiles file.** It makes publishing a one-file copy. Plain files are just as good
to serve, and the choice is easy to reverse while the build keeps its MBTiles.

A sketch (not tried):

```yaml
services:
  tiles:
    image: protomaps/go-pmtiles        # pin a version
    command: serve /data --cors=https://airfieldmap.com --public-url=https://tiles.example.org
    volumes: ["./tiles:/data:ro"]      # holds airmap.pmtiles
    restart: unless-stopped            # listens on 8080, behind the existing reverse proxy
```

QGIS and the web then use `https://tiles.example.org/airmap/{z}/{x}/{y}.webp` (the extension must
match the tiles in the file). Keep the file name the same each cycle so the address does not change.
From reading its source, the server picks up a replaced file without a restart; not tested, and a
restart is the sure way. It sets no cache lifetime, so set one in the reverse proxy.

## What a server needs to make PDFs

| Server does | Data on it | Disk | Time per A4 | State |
|---|---|---|---|---|
| Serves tiles only | Tiles | 0.3 GB a cycle | none | Needs the national tile build |
| PDFs from national layers built elsewhere | Ground layers and `aero.gpkg`; container image | About 5 GB (image 4.4 GB measured; layers under 0.5 GB estimated) | About 1 min (inferred) | Needs the national build and `airmap sheet` changed to read it |
| PDFs from raw data (works today) | Below, and the image | About 30 GB | 4 min (measured on 2 cores) | Nothing to build but the web service |

Raw data, unpacked (measured): OS Open Zoomstack 12.6 GB, VectorMap District 7.9 GB, Open Names
2.2 GB, Open Roads 2.2 GB, Terrain 50 0.16 GB, Open Rivers 0.12 GB, NATS about 0.1 GB, filtered
OpenStreetMap 9 MB. So **about 25 GB more than serving tiles**. Refreshing it on the server also
needs room for the downloads (about 9.5 GB OS, and 2.3 GB for the full OpenStreetMap extract, which
can be deleted after filtering) beside the old copy: allow 60 GB at the peak, or delete first. That is tight on
80 GB. Trimming Zoomstack to the layers used has not been tried.

**Making the 5 GB smaller.** Almost all of it is the software: the image is 4.4 GB, of which the
official QGIS base is about 4.3 GB. It carries things a headless renderer is unlikely to need (a web
browser engine, two compilers' libraries, graphics drivers, GRASS, translations, plotting
libraries). An image built up from a plain distribution with only the QGIS Python packages might
reach 1.5 to 2.5 GB with the data (a guess; not tried). Deleting files on top of the present base
saves nothing. Worth doing only if the disk is needed.

Memory: a 25 km square took 0.3 GB and a 100 km square 2.5 GB. An A4 or A3 sheet should need 1 to
2 GB (estimated), so the CX33 could make two at once. The build uses one core, so more cores do not
shorten one sheet. A public PDF service also needs a queue and a limit on requests.

## A web PDF generator, or printing from QGIS

| | Web generator (our code on a server) | QGIS with a sheet's vector project | QGIS printing the web tiles |
|---|---|---|---|
| Who can use it | Anyone with a browser | Someone with QGIS 4.x, our fonts and data | Anyone with QGIS |
| Output | Vector PDF | Vector PDF | Picture, about 265 dpi at 1:250,000 |
| Scale and north | Right by construction | Right, if the project's projection and scale are kept | Right only if set up as below |
| Names at sheet edges, airspace named inside, VRP boxes kept on | Yes | As built for that sheet; not redone if the frame moves | No |
| Notices, check lines, data date, out-of-date and red warnings | Always | In the sheet's layout; the user can remove or miss them | None |
| Current data | Yes | Only if downloaded again | Yes |
| Adding a task track or notes | Only what we build | Anything QGIS does | Anything QGIS does |
| Our work | National layers, a service, a queue and limits | Packaging a sheet so that it opens elsewhere (not done) | A layout template and instructions |
| Wait | About 1 min (inferred) | Interactive | Interactive |

Use the generator for sheets handed to competitors: every one is complete and the same. Use QGIS
for the organiser's own additions. The two can meet: `airmap sheet` already writes a `.qgs` beside
each PDF, which a service could offer with its data for editing.

## Projections

| Where | Projection | What follows |
|---|---|---|
| Source data | OS in British National Grid (EPSG:27700); NATS and OpenStreetMap in latitude and longitude (EPSG:4326) | Converted when drawn |
| PDF | Transverse Mercator centred on each sheet | True north up; 100 mm is 25 km; meridians lean at most 0.7° at an A3 edge |
| Web tiles | Web Mercator (EPSG:3857) | North up everywhere and shapes true locally, but scale changes with latitude |
| QGIS | Whatever the project is set to; tiles arrive in 3857 | See below |

**Web Mercator scale.** A zoom 12 pixel covers 24.6 m at 50°N, 24.1 m at 51°, 21.9 m at 55° and
20.3 m at 58°. Across the 45 km height of an A4 landscape sheet scale changes by about 0.9%, some
1.6 mm. A printout of the web map is therefore not a 1:250,000 chart: print from `airmap sheet`.

**Routes.** A straight line drawn on a Web Mercator map is not quite the shortest track: over
100 km east to west at 51°N the two differ by about 250 m (calculated). Compute distances and tracks
on the ellipsoid, not from the screen.

**QGIS.** With the project in EPSG:3857 the tiles are sharp, and distances and scale need
ellipsoidal measurement. Set to 27700 or a sheet's projection, QGIS resamples the tiles: softer,
and in 27700 tilted by up to 3.4° in west Scotland (0.5° on the Isle of Wight). For measuring or
printing accurately use a sheet's `.qgs`, which is vector in its own projection.

### Printing from QGIS

1. Best: open the sheet's `.qgs` from `airmap sheet`. Projection, scale and layout are set.
2. Your own frame: make a custom projection centred on it, as the sheets do, and use it for the
   project:
   `+proj=tmerc +lat_0=50.85 +lon_0=-1.45 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs`
   (centre latitude and longitude changed to suit). In a print layout set the map to 1:250,000 and
   export at 300 dpi. North is up at the centre and 100 mm is 25 km. This works with the tile layer
   too (resampled, so slightly soft; not yet tried on paper).
3. Quick alternative: British National Grid (EPSG:27700). Scale is within 0.1%, but north is up to
   3.4° off true unless the map is rotated.
4. Do not print to scale in Web Mercator (EPSG:3857): at 51°N a layout set to 1:250,000 comes out at
   about 1:157,000 on the ground.

## Sizes in tiles away from 51°N

Web Mercator stretches the ground more the further north: a pixel covers 24.1 m at 51°N and 20.3 m
at 58°N. Anything held as a shape on the ground stretches with the map and stays right: coast,
roads, airspace boundaries, ATZs, MATZs, danger areas, parachute circles. Anything given in
millimetres on paper is drawn as a fixed number of pixels, so further north it covers less ground.

| Drawn at paper size | Effect at 58°N, tiles sized for 51°N | Matters |
|---|---|---|
| **1 NM circle at glider and hang-glider sites** | Stands for 0.84 NM (1.02 at 50°, 0.91 at 55°) | **Yes: its size is a distance pilots avoid** |
| Text, symbols, line widths, dot sizes | Same pixels, 16% less ground; small beside the map | Only in print: 7 pt prints as about 5.9 pt at 1:250,000 |
| Room worked out on the ground for paper-sized things: VRP boxes, obstacle figures, water names | Reserved room is 19% too large for what is drawn there; further south than 51° slightly too small | Little: placement a bit loose or tight |
| Things placed on the ground to suit paper-sized things: airspace tint bands and the names along them, ATZ dot spacing | Bands and gaps look 19% large beside text and dots | Cosmetic |

The PDF has none of this: each sheet is in its own projection at true scale, anywhere in GB.

**Fix, before any national tiles:**
- Draw the 1 NM circle as a shape on the ground. It is then right in any viewer or setting.
- Draw tiles in bands of latitude (say half a degree), each at its own resolution
  (166 / cos latitude dots per inch at zoom 12; 264 at 51°N). Every paper size then means the same
  ground everywhere, as on the PDF, to within about 0.6%, and tiles printed at 1:250,000 have the
  right text size. Not tried; check the joins between bands.

## Later features (organiser, 2026-12-05: noted, not for now)

- **A 1:500,000 chart too, switched by zoom.** One zoom level is a factor of two, so 1:500,000 at
  zoom 11 and below and 1:250,000 at zoom 12 fit one address. Needs its own style and rules (PLAN
  3.3 has its topographic key). Until then zooms 8 to 11 are the 250k design seen small.
- **Airspace over other maps**, for experiments with (probably) OS 1:50,000, where airspace is the
  missing piece. The shapes already exist for all GB in `build/aero/aero.gpkg` (latitude and
  longitude, 11 MB) and can be added in QGIS now, unstyled and unchecked. The chart's styling would
  not carry over: its tint bands are 625 m wide on the ground, 12.5 mm at 1:50,000. It wants its own
  overlay of lines and names, as vector layers or transparent tiles.

## Building Great Britain

| What | Figure |
|---|---|
| Ground map, 100 km square around Reading (measured) | 10.5 min, 2.5 GB memory, 17 MB |
| Ground map, Great Britain | 5 to 10 hours, one block at a time (estimated: 55 blocks) |
| Tiles, zoom 8 to 12 | About 13,500, 0.3 GB; under an hour to draw (estimated) |
| Mean raster tile, zoom 12 (measured, 66 tiles) | WebP q80 14 KB, q90 18 KB, 256-colour PNG 20 KB |
| Downloads on a new machine | About 12 GB |
| Download for a new AIRAC cycle | About 11 MB |

PNG is safest for old clients; WebP is a little smaller at q90 and QGIS reads it.

An AIRAC change should need only the aeronautical build and new tiles, except that bay and water
names are placed to avoid VRP boxes and airspace names in the ground build. Separate that first.

## What the sample tiles showed

Not good enough to publish as they are:

- The sea is the page background, not a layer; the export has to set it.
- A VRP name box (Beaulieu, since replaced by "VRP") was missing at zoom 12 and present at 11. Cause
  not checked.
- Names at sheet edges, VRP boxes and water names are placed per sheet and need a national
  equivalent.
- Ground map blocks have to join without seams. Not built; the main piece of work.
- Sheet notices and red warnings sit in the margin, so tiles carry none.

## Our own interface

A static React page with react-map-gl can show the tiles, draw a sheet frame to scale and plot
routes (saved as GPX or GeoJSON). Only making the PDF needs a server. Until there is one, the page
can give the `airmap sheet` command.

```jsx
<Source id="airmap" type="raster" tiles={[`${BASE}/{z}/{x}/{y}.png`]}
        tileSize={256} minzoom={8} maxzoom={12} attribution={CREDITS}>
  <Layer id="airmap" type="raster" />
</Source>
```

How large text looks on screen follows from the resolution the tiles are drawn at. Judge it in a
browser.

## Suggested order

1. Draw the 1 NM circle on the ground; tiles by latitude band; separate water-name placement from
   the aeronautical build.
2. Build one large region in blocks and make the joins good.
3. Tile export to MBTiles and PMTiles; a minimal viewer carrying the notices.
4. Publish on the CX33, after the safety review (a public address distributes unchecked airspace)
   and PLAN section 9.
5. Basemap on airfieldmap.com; frame picking and routes; a PDF service.

## Sources

[Cloudflare Pages limits](https://developers.cloudflare.com/pages/platform/limits/),
[R2 pricing](https://developers.cloudflare.com/r2/pricing/),
[R2 public buckets](https://developers.cloudflare.com/r2/buckets/public-buckets/),
[Workers limits](https://developers.cloudflare.com/workers/platform/limits/),
[pmtiles command](https://docs.protomaps.com/pmtiles/cli),
[PMTiles on Cloudflare](https://docs.protomaps.com/deploy/cloudflare),
[GDAL raster PMTiles](https://gdal.org/en/latest/drivers/raster/pmtiles.html),
[GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits),
[CX33 listing](https://cloudpylon.com/hetzner/instances/cx33) and
[comparison](https://vpsfor.dev/posts/hetzner-cx32-vs-cx33-2026/) (not Hetzner's own page).
