# airmap toolchain: QGIS (PyQGIS, GDAL, PROJ) + PDF checking tools + bundled fonts.
# Base pinned by digest so renders are reproducible.
FROM qgis/qgis:4.4.0@sha256:193cda86c4eb89d39c3dc7adcdeb60500908eb9baa87b3939e20ed04707cc514

RUN apt-get update \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      poppler-utils python3-pymupdf osmium-tool python3-shapely \
 && rm -rf /var/lib/apt/lists/*

COPY fonts/ /usr/local/share/fonts/airmap/
RUN fc-cache -f && fc-list | grep -c "Fira Sans"

ENV QT_QPA_PLATFORM=offscreen \
    PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
