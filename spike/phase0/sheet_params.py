"""Phase 0 spike sheet: A3 landscape, 1:250,000, centred on the Solent."""

SCALE = 250_000
PAGE_W_MM, PAGE_H_MM = 420.0, 297.0          # A3 landscape
MARGIN_MM = 6.0                               # assumed unprintable margin
STRIP_MM = 20.0                               # marginalia strip along the bottom

MAP_X_MM = MARGIN_MM
MAP_Y_MM = MARGIN_MM
MAP_W_MM = PAGE_W_MM - 2 * MARGIN_MM                    # 408
MAP_H_MM = PAGE_H_MM - 2 * MARGIN_MM - STRIP_MM         # 265

# Projection centre = map frame centre.
CENTRE_LAT = 50.78
CENTRE_LON = -1.30

HALF_W_M = MAP_W_MM / 2 / 1000 * SCALE        # 51.0 km
HALF_H_M = MAP_H_MM / 2 / 1000 * SCALE        # 33.1 km
PAD_M = 5_000                                 # data cut padding

PROJ = (f"+proj=tmerc +lat_0={CENTRE_LAT} +lon_0={CENTRE_LON} +k=1 "
        f"+x_0=0 +y_0=0 +ellps=WGS84 +towgs84=0,0,0 +units=m +no_defs +type=crs")
