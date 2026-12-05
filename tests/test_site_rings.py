"""The 1 NM site circle is ground geometry, so right at any latitude (docs/WEB.md)."""
import pytest
from pyproj import Geod
from shapely.geometry import Point

from airmap.aero import build as B

GEOD = Geod(ellps="WGS84")


@pytest.mark.parametrize("lat", [50.0, 58.0])
def test_radius_is_one_nautical_mile_on_the_ground(lat):
    rows = [({"kind": "glider", "name": "A"}, Point(-4.0, lat)),
            ({"kind": "microlight", "name": "B"}, Point(-4.0, lat))]
    (attrs, ring), = B.site_rings(rows)
    assert attrs["name"] == "A"
    for lon, y in ring.exterior.coords:
        assert GEOD.inv(-4.0, lat, lon, y)[2] == pytest.approx(1852.0, abs=0.01)
