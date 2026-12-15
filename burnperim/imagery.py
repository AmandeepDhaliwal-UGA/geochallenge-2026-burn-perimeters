"""Find Sentinel-2 L2A scenes on Planetary Computer and build cloud-masked median composites."""
from datetime import date, timedelta

import numpy as np
import odc.stac
import planetary_computer
import pystac_client
from pyproj import CRS

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
BANDS = ["B02", "B03", "B04", "B8A", "B12", "SCL"]
# SCL classes treated as invalid: nodata, saturated, cloud (medium/high), cirrus, snow.
# Dark-area (2) and shadow (3) are kept on purpose: fresh burn scars are often labelled as these.
SCL_INVALID = [0, 1, 8, 9, 10, 11]
SCL_WATER = 6


def utm_crs(lon: float, lat: float) -> CRS:
    return CRS.from_epsg((32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1)


def search(bbox, start: date, end: date, p, nearest: str) -> list:
    """Scenes for the `p.n_dates` clear dates nearest the fire ('latest' before, 'earliest' after)."""
    cat = pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)
    items = cat.search(collections=["sentinel-2-l2a"], bbox=bbox, datetime=f"{start}/{end}",
                       query={"eo:cloud_cover": {"lt": p.max_scene_cloud}}).item_collection()
    items = sorted(items, key=lambda it: it.datetime, reverse=(nearest == "latest"))
    dates = []
    for it in items:
        d = it.datetime.date()
        if d not in dates and len(dates) < p.n_dates:
            dates.append(d)
    return [it for it in items if it.datetime.date() in dates]


def composite(items, bbox, crs, p) -> dict:
    """Median NBR and reflectance over the selected dates, plus a water flag."""
    ds = odc.stac.load(items, bands=BANDS, bbox=bbox, crs=crs, resolution=p.resolution_m,
                       groupby="solar_day").compute()
    valid = ~ds.SCL.isin(SCL_INVALID) & (ds.B12 > 0)
    refl = {b: ds[b].where(valid).astype("float32") / 1e4 for b in BANDS[:-1]}
    nbr = (refl["B8A"] - refl["B12"]) / (refl["B8A"] + refl["B12"])
    return {
        "nbr": nbr.median("time"),
        "rgb": np.dstack([refl[b].median("time").values for b in ("B04", "B03", "B02")]),
        "ndwi": ((refl["B03"] - refl["B8A"]) / (refl["B03"] + refl["B8A"])).median("time"),
        "water": (ds.SCL == SCL_WATER).any("time"),
        "dates": sorted({str(d) for d in ds.time.dt.date.values}),
    }


def window(fire_start: date, fire_end: date, p):
    pre = (fire_start - timedelta(days=p.pre_days), fire_start - timedelta(days=1))
    post = (fire_end, fire_end + timedelta(days=p.post_days))
    return pre, post
