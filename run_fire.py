"""
Map the burn perimeter of one fire.

  python run_fire.py pine_gulch_2020                      # a fire listed in fires.json
  python run_fire.py my_fire --point -80.87 27.10 --radius-km 12 --start 2026-02-12 --end 2026-02-14
  python run_fire.py my_fire --bbox -108.9 39.2 -108.2 39.6 --start 2020-07-31
"""
import argparse
import json
from pathlib import Path

import geopandas as gpd

from burnperim import aoi_from_point, map_burn_perimeter, save, validate

ROOT = Path(__file__).parent


def fire_inputs(args) -> dict:
    """Inputs from fires.json, overridden by anything given on the command line."""
    fires = json.loads((ROOT / "fires.json").read_text())
    f = dict(fires.get(args.name, {}))
    for key in ("bbox", "point", "radius_km", "start", "end", "reference"):
        if getattr(args, key) is not None:
            f[key] = getattr(args, key)
    if "bbox" not in f and "point" in f:
        f["bbox"] = list(aoi_from_point(*f["point"], f.get("radius_km", 10)))
    if "bbox" not in f or "start" not in f:
        raise SystemExit("Give --bbox or --point, and --start (or add the fire to fires.json).")
    return f


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--bbox", nargs=4, type=float, metavar=("MINLON", "MINLAT", "MAXLON", "MAXLAT"))
    ap.add_argument("--point", nargs=2, type=float, metavar=("LON", "LAT"))
    ap.add_argument("--radius-km", dest="radius_km", type=float)
    ap.add_argument("--start"), ap.add_argument("--end")
    ap.add_argument("--reference", help="reference perimeter file for validation")
    ap.add_argument("--out", default=str(ROOT / "outputs"))
    args = ap.parse_args()

    f = fire_inputs(args)
    result = map_burn_perimeter(f["bbox"], f["start"], f.get("end"))
    metrics = validate(result, gpd.read_file(ROOT / f["reference"])) if f.get("reference") else None
    if metrics:
        print(json.dumps(metrics, indent=2))
    print("saved to", save(result, args.out, args.name, f, metrics))


if __name__ == "__main__":
    main()
