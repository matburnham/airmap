# Putting the web map on a Dokploy server

Two small containers, and the map data beside them:

| Part | Holds | Updated by |
|---|---|---|
| `web` (nginx, built from [web/](web/)) | The viewer page, and the way through to the tiles | Redeploying from git |
| `tiles` (`go-pmtiles`) | Nothing of ours: it serves the data folder | Changing the version in the compose file |
| Data folder on the server | `airmap.pmtiles` and `airmap-info.json` (area, data dates, warnings) | Uploading a tile build |

Traefik, run by Dokploy, handles the domain and certificate. The map data is not in git.

**Not for navigation.** A public address hands unchecked airspace to anyone who finds it. The
safety review (task B, [docs/archive/OPUS_TASK.md](../docs/archive/OPUS_TASK.md)) has been run three times (PLAN 7.5). Serious findings remained after the third; do not give the address to anyone until a run finds nothing serious (HANDOVER).

## Set up (once)

1. New **Compose** service in Dokploy, from this git repository (it must be pushed), compose
   path `deploy/docker-compose.yml`.
2. **Environment:** `PUBLIC_URL=https://map.example.org` (your name for it).
3. **Domains:** add that name for service `web`, container port `80`, with HTTPS and Let's
   Encrypt. Point its DNS record at the server first.
4. **Deploy.** The page says that the map data cannot be read until it is uploaded.
5. Find where the server expects the data (run on the server):

   ```
   docker ps --filter name=web --format '{{.Names}}'
   docker inspect <name> --format '{{range .Mounts}}{{println .Source}}{{end}}'
   ```

   It should end `/files/airmap`, outside the `code` folder. If it does not, set
   `AIRMAP_FILES` in the Environment tab to a folder of your choosing and redeploy.

## Update the map data

On the build machine, after `bin/airmap fetch` and `bin/airmap aero-build`:

```
docker build -t airmap-toolchain:3 -f docker/Dockerfile .
bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent     # west,south,east,north
rsync -av build/web/solent/publish/ root@server:<data folder>/
```

Then restart the tiles container (`docker restart <name>`). `rsync` writes each file beside
the old one and renames it, so a half-uploaded file is never served. The restart is needed
for certain when the area covered has changed. Other clients may keep tiles for a day; the
viewer asks for a new build at once.

The build also writes `build/web/solent/airmap.mbtiles`, for QGIS without a connection.

## Update the web app

Change [web/](web/), push, and redeploy in Dokploy. The data is left alone. The viewer reads
`airmap-info.json`; if a change needs something new in it, upload new data as well.

## Addresses

| Use | Address |
|---|---|
| Viewer | `https://map.example.org/` |
| QGIS or another map (XYZ, zoom 8 to 12) | `https://map.example.org/airmap/{z}/{x}/{y}.webp` |
| Description of the tile set (TileJSON) | `https://map.example.org/airmap.json` |

The viewer does not show the tile address (organiser question, SAFETY_FIXES_2 fix 12: leave it
here only). A bare tile address carries none of the viewer's notices, no warnings and no OUT OF
DATE. Other sites may read the tiles
unless `CORS_ORIGINS` is set to a comma-separated list.

## Trying it without a server

```
AIRMAP_FILES=$PWD/build/web/solent/publish PUBLIC_URL=http://localhost:8088 \
  docker compose -f deploy/docker-compose.yml -f deploy/local.yml up --build
```

and open <http://localhost:8088/>.
