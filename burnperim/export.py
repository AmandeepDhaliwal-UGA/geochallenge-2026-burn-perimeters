"""Write the perimeter, the dNBR raster and a JSON run report."""
import json
from dataclasses import asdict
from pathlib import Path

import rioxarray  # noqa: F401  (adds the .rio accessor)


def save(result, out_dir, name: str, inputs: dict, metrics: dict | None = None) -> Path:
    out = Path(out_dir) / name
    out.mkdir(parents=True, exist_ok=True)

    result.perimeter.to_crs(4326).to_file(out / f"{name}_perimeter.geojson", driver="GeoJSON")
    result.perimeter.to_file(out / f"{name}_perimeter.gpkg", driver="GPKG")

    dnbr = result.dnbr.astype("float32").rio.write_crs(result.crs)
    dnbr.rio.to_raster(out / f"{name}_dNBR.tif", compress="deflate")

    report = {"fire": name, "inputs": inputs,
              "results": {k: (round(v, 4) if isinstance(v, float) else v) for k, v in result.stats.items()},
              "validation": metrics, "params": asdict(result.params)}
    (out / f"{name}_report.json").write_text(json.dumps(report, indent=2))
    return out
