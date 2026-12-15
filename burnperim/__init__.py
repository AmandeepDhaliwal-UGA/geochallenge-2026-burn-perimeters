"""burnperim - automated wildfire burn perimeters from Sentinel-2 (Microsoft Planetary Computer)."""
from .config import Params
from .export import save
from .imagery import utm_crs
from .pipeline import Result, map_burn_perimeter
from .validate import validate


def aoi_from_point(lon: float, lat: float, radius_km: float) -> tuple:
    """Square WGS84 bounding box around a point (e.g. a reported point of origin)."""
    import math
    dlat = radius_km / 111.0
    dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
    return (lon - dlon, lat - dlat, lon + dlon, lat + dlat)


__all__ = ["Params", "Result", "map_burn_perimeter", "validate", "save", "aoi_from_point", "utm_crs"]
