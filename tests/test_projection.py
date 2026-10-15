"""Guard against cartopy/PROJ combinations that misplace PlateCarree data.

cartopy < 0.26 with PROJ >= 9.8 shifts data transformed from PlateCarree (coastlines, gridlines) ~25 km north at
UK latitudes, while points given in Geodetic coordinates are correct.
"""
import cartopy.crs as ccrs

from kasbex_essd import config
from kasbex_essd.custom_osgb import CustomOSGB


def test_platecarree_and_geodetic_agree():
    crs = CustomOSGB()
    lon, lat = config.CHILBOLTON_LON, config.CHILBOLTON_LAT
    x_pc, y_pc = crs.transform_point(lon, lat, ccrs.PlateCarree())
    x_geo, y_geo = crs.transform_point(lon, lat, ccrs.Geodetic())
    # PlateCarree is spherical in cartopy, so allow for a small (~100 m) difference.
    assert abs(x_pc - x_geo) < 500
    assert abs(y_pc - y_geo) < 500


def test_chilbolton_osgb_position():
    # CAMRa's WGS84 position converted to British National Grid (EPSG:27700) with PROJ: E 439381, N 138564.
    x, y = CustomOSGB().transform_point(config.CHILBOLTON_LON, config.CHILBOLTON_LAT, ccrs.Geodetic())
    assert abs(x - 439381) < 10
    assert abs(y - 138564) < 10
