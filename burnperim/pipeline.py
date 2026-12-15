"""The full workflow: area + dates in, burn perimeter out."""
from dataclasses import dataclass, field
from datetime import date, timedelta

import geopandas as gpd
import numpy as np

from . import imagery, threshold, vector
from .config import Params

ACRE_M2 = 4046.856


@dataclass
class Result:
    perimeter: gpd.GeoDataFrame
    dnbr: object                 # xarray.DataArray, offset-corrected
    mask: np.ndarray             # final burn mask
    crs: str
    transform: object
    params: Params
    stats: dict = field(default_factory=dict)
    pre_rgb: np.ndarray = None
    post_rgb: np.ndarray = None


def map_burn_perimeter(bbox, fire_start: str, fire_end: str | None = None,
                       params: Params = Params(), verbose: bool = True) -> Result:
    """
    bbox        (min_lon, min_lat, max_lon, max_lat), WGS84
    fire_start  'YYYY-MM-DD'
    fire_end    'YYYY-MM-DD' containment date; defaults to start + 7 days
    """
    p = params
    t0 = date.fromisoformat(fire_start)
    t1 = date.fromisoformat(fire_end) if fire_end else t0 + timedelta(days=7)
    crs = imagery.utm_crs((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)

    # 1-2  imagery and composites
    (pre_a, pre_b), (post_a, post_b) = imagery.window(t0, t1, p)
    pre_items = imagery.search(bbox, pre_a, pre_b, p, nearest="latest")
    post_items = imagery.search(bbox, post_a, post_b, p, nearest="earliest")
    if not pre_items or not post_items:
        raise RuntimeError(f"Not enough clear imagery ({len(pre_items)} pre, {len(post_items)} post scenes).")
    pre = imagery.composite(pre_items, bbox, crs, p)
    post = imagery.composite(post_items, bbox, crs, p)

    # 3  burn index, offset-corrected by the unburned border
    dnbr = pre["nbr"] - post["nbr"]
    water = pre["water"].values | post["water"].values | (pre["ndwi"].values > 0)
    valid = np.isfinite(dnbr.values) & ~water
    offset, noise = threshold.offset_and_noise(dnbr.values, valid, p)
    dnbr = dnbr - offset

    # 4  automatic thresholds and core-and-grow detection
    otsu, core, grow = threshold.thresholds(dnbr.values, valid, noise, p)
    mask = threshold.hysteresis(dnbr.values, valid, core, grow, p)

    # 5-6  clean up and vectorise
    mask = vector.clean_mask(mask, p)
    transform = dnbr.odc.geobox.affine
    geom = vector.to_polygon(mask, transform, p)

    stats = {"pre_dates": pre["dates"], "post_dates": post["dates"], "offset": offset, "noise": noise,
             "otsu": otsu, "core_thr": core, "grow_thr": grow,
             "burned_acres": geom.area / ACRE_M2, "perimeter_acres": vector.outer_area_m2(geom) / ACRE_M2}
    perimeter = gpd.GeoDataFrame(
        {"burned_acres": [round(stats["burned_acres"])], "perimeter_acres": [round(stats["perimeter_acres"])],
         "pre_dates": [",".join(pre["dates"])], "post_dates": [",".join(post["dates"])],
         "core_thr": [round(core, 3)], "grow_thr": [round(grow, 3)]},
        geometry=[geom], crs=crs)

    if verbose:
        print(f"pre {pre['dates']}  post {post['dates']}")
        print(f"offset {offset:+.3f}  noise {noise:.3f}  otsu {otsu:.3f}  core {core:.3f}  grow {grow:.3f}")
        print(f"burned {stats['burned_acres']:,.0f} ac  |  inside perimeter {stats['perimeter_acres']:,.0f} ac")

    dnbr.attrs = {}
    return Result(perimeter, dnbr.rename("dNBR"), mask, crs.to_string(), transform, p, stats,
                  pre["rgb"], post["rgb"])
