# Putting the web map on a Dokploy server

Two small containers: `tiles` (`go-pmtiles`, reads one PMTiles file) and `web` (nginx: the
viewer page, and the way through to the tiles). Traefik, run by Dokploy, handles the domain
and certificate. The map data is not in git; you upload it.

**Not for navigation.** A public address hands unchecked airspace to anyone who finds it. The
safety review in [docs/OPUS_TASK.md](../docs/OPUS_TASK.md) (task B) has not been run.

## 1. Build the tiles

On the build machine, after `bin/airmap fetch` and `bin/airmap aero-build`:

```
docker build -t airmap-toolchain:3 -f docker/Dockerfile .
bin/airmap tiles --bbox=-2.2,50.5,-0.7,51.2 --name solent     # west,south,east,north
```

This writes `build/web/solent/publish/` (what the server needs) and
`build/web/solent/airmap.mbtiles` (for QGIS without a connection).

## 2. Create the service in Dokploy

1. New **Compose** service, provider **Raw**; paste [docker-compose.yml](docker-compose.yml).
   (With a Git provider, `../files` from this folder falls inside the cloned code, which each
   deployment replaces.)
2. **Environment:** `PUBLIC_URL=https://map.example.org` (your name for it).
3. **Domains:** add that name for service `web`, container port `80`, with HTTPS and Let's
   Encrypt. Point its DNS record at the server first.
4. **Deploy.** The address answers "403 Forbidden" until the data is there.

## 3. Upload the data

Find where the server keeps the files (run on the server):

```
docker ps --filter name=web --format '{{.Names}}'
docker inspect <name> --format '{{range .Mounts}}{{println .Source}}{{end}}'
```

The folder ending `/files/airmap/site` shows the path. Then, from the build machine:

```
rsync -av build/web/solent/publish/ root@server:<path>/files/airmap/
```

## A new AIRAC cycle

Rebuild, repeat the `rsync`, then restart the tiles container (`docker restart <name>`, or
Redeploy in Dokploy). `rsync` writes each file beside the old one and renames it, so a
half-uploaded file is never served. The restart is needed for certain when the area covered
has changed. Other clients may keep tiles for a day; the viewer asks for a new build at once.

## Addresses

| Use | Address |
|---|---|
| Viewer | `https://map.example.org/` |
| QGIS or another map (XYZ, zoom 8 to 12) | `https://map.example.org/airmap/{z}/{x}/{y}.webp` |
| Description of the tile set (TileJSON) | `https://map.example.org/airmap.json` |

A bare tile address carries none of the viewer's notices. Other sites may read the tiles
unless `CORS_ORIGINS` is set to a comma-separated list.

## Trying it without a server

```
AIRMAP_FILES=$PWD/build/web/solent/publish PUBLIC_URL=http://localhost:8088 \
  docker compose -f deploy/docker-compose.yml -f deploy/local.yml up
```

and open <http://localhost:8088/>.
