"""Compare a mapped perimeter with a reference perimeter (e.g. MTBS)."""
import numpy as np
import rasterio.features
from shapely.ops import unary_union


def _rasterize(geoms, shape, transform):
    return rasterio.features.rasterize([(g, 1) for g in geoms if not g.is_empty], out_shape=shape,
                                       transform=transform, dtype="uint8").astype(bool)


def validate(result, reference) -> dict:
    ref = reference.to_crs(result.crs)
    shp, tf = result.mask.shape, result.transform
    pred = _rasterize(result.perimeter.geometry, shp, tf)
    truth = _rasterize(ref.geometry, shp, tf)

    tp, fp, fn = (pred & truth).sum(), (pred & ~truth).sum(), (~pred & truth).sum()
    precision, recall = tp / (tp + fp), tp / (tp + fn)
    gap = result.perimeter.geometry.iloc[0].boundary.hausdorff_distance(unary_union(list(ref.geometry)).boundary)
    to_acres = result.params.px_ha * 2.47105
    return {
        "IoU": round(float(tp / (tp + fp + fn)), 3),
        "F1": round(float(2 * precision * recall / (precision + recall)), 3),
        "precision": round(float(precision), 3),
        "recall": round(float(recall), 3),
        "mapped_acres": round(float(pred.sum() * to_acres)),
        "reference_acres": round(float(truth.sum() * to_acres)),
        "hausdorff_m": round(float(gap)),
    }
