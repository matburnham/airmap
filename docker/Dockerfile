# airmap toolchain: QGIS (PyQGIS, GDAL, PROJ) + PDF checking tools + bundled fonts.
# Base pinned by digest so renders are reproducible.
FROM qgis/qgis:4.4.0@sha256:193cda86c4eb89d39c3dc7adcdeb60500908eb9baa87b3939e20ed04707cc514

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      poppler-utils python3-pymupdf osmium-tool python3-shapely \
 && rm -rf /var/lib/apt/lists/*

# MBTiles to PMTiles, for publishing web tiles; the same program serves them (deploy/).
COPY --from=protomaps/go-pmtiles:v1.31.2@sha256:06574f01f55a78f78f887bc7ebf729a5c093c0d6e17d9876300cfcb0758b59d3 \
     /go-pmtiles /usr/local/bin/pmtiles

COPY fonts/ /usr/local/share/fonts/airmap/
RUN fc-cache -f && fc-list | grep -c "Fira Sans"

ENV QT_QPA_PLATFORM=offscreen \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
