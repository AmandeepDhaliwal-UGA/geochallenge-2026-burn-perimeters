"""
Export the pre- and post-fire NIR/SWIR composites as one GeoTIFF that ENVI opens directly,
so the same burn mapping can be repeated (and cross-checked) in ENVI and ENVI Agent.

  python scripts/export_for_envi.py pine_gulch_2020

Bands (surface reflectance, 0-1): 1 pre_B8A  2 pre_B12  3 post_B8A  4 post_B12
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import odc.stac
import rioxarray  # noqa: F401
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from burnperim import aoi_from_point, imagery  # noqa: E402
from burnperim.config import Params  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def median_bands(items, bbox, crs, p):
    ds = odc.stac.load(items, bands=["B8A", "B12", "SCL"], bbox=bbox, crs=crs,
                       resolution=p.resolution_m, groupby="solar_day").compute()
    ok = ~ds.SCL.isin(imagery.SCL_INVALID) & (ds.B12 > 0)
    return [(ds[b].where(ok) / 1e4).median("time").astype("float32") for b in ("B8A", "B12")]


def main(name):
    f = json.loads((ROOT / "fires.json").read_text())[name]
    bbox = f.get("bbox") or aoi_from_point(*f["point"], f.get("radius_km", 10))
    p = Params()
    t0 = date.fromisoformat(f["start"])
    t1 = date.fromisoformat(f["end"]) if f.get("end") else t0 + timedelta(days=7)
    crs = imagery.utm_crs((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    (pa, pb), (qa, qb) = imagery.window(t0, t1, p)

    pre = median_bands(imagery.search(bbox, pa, pb, p, "latest"), bbox, crs, p)
    post = median_bands(imagery.search(bbox, qa, qb, p, "earliest"), bbox, crs, p)
    names = ["pre_B8A", "pre_B12", "post_B8A", "post_B12"]
    stack = xr.concat(pre + post, dim="band").assign_coords(band=[1, 2, 3, 4])
    stack = stack.rio.write_crs(crs).rio.write_nodata(float("nan"))
    stack.attrs = {"long_name": tuple(names)}

    out = ROOT / "outputs" / name / "envi"
    out.mkdir(parents=True, exist_ok=True)
    tif = out / f"{name}_pre_post_B8A_B12.tif"
    stack.rio.to_raster(tif, compress="deflate", tiled=True)
    print("wrote", tif, stack.shape)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "pine_gulch_2020")
