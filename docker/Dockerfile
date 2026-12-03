# airmap toolchain: QGIS LTR (PyQGIS, GDAL, PROJ) + PDF checking tools + bundled fonts.
# Base pinned by digest so renders are reproducible.
FROM qgis/qgis:3.44.16@sha256:9747181506ed024cd805532a2bb301abfb45a2b1a681902e259d5a9f9baaf66f

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      poppler-utils python3-pymupdf osmium-tool python3-shapely \
 && rm -rf /var/lib/apt/lists/*

COPY fonts/ /usr/local/share/fonts/airmap/
RUN fc-cache -f && fc-list | grep -c "Fira Sans"

ENV QT_QPA_PLATFORM=offscreen \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
