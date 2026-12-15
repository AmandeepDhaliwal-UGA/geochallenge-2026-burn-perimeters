"""Clean the burn mask and turn it into a smooth perimeter polygon."""
import numpy as np
import rasterio.features
from scipy import ndimage as ndi
from shapely.geometry import MultiPolygon, Polygon, shape
from shapely.ops import unary_union
from skimage.morphology import binary_closing, binary_opening, disk, remove_small_holes, remove_small_objects


def clean_mask(mask, p) -> np.ndarray:
    mask = binary_opening(mask, disk(1))
    mask = binary_closing(mask, disk(2))
    mask = remove_small_objects(mask, min_size=p.mmu_px)
    labels, n = ndi.label(mask)
    if n:
        sizes = ndi.sum(mask, labels, index=np.arange(1, n + 1))
        mask = np.isin(labels, np.flatnonzero(sizes >= p.min_frag_frac * sizes.sum()) + 1)
    return remove_small_holes(mask, area_threshold=round(p.fill_island_ha / p.px_ha))


def _fill_islands(geom, min_area_m2):
    keep = lambda g: Polygon(g.exterior, [h for h in g.interiors if Polygon(h).area >= min_area_m2])
    if geom.is_empty:
        return geom
    return keep(geom) if isinstance(geom, Polygon) else MultiPolygon([keep(g) for g in geom.geoms])


def to_polygon(mask, transform, p):
    shapes = rasterio.features.shapes(mask.astype("uint8"), mask=mask, transform=transform)
    geom = unary_union([shape(g) for g, v in shapes if v == 1]) if mask.any() else Polygon()
    geom = geom.buffer(p.smooth_m, join_style=1).buffer(-p.smooth_m, join_style=1).simplify(p.simplify_m)
    return _fill_islands(geom, p.fill_island_ha * 1e4)


def outer_area_m2(geom) -> float:
    """Area inside the outer line, islands included (how incident sizes are usually reported)."""
    parts = [geom] if isinstance(geom, Polygon) else list(getattr(geom, "geoms", []))
    return sum(Polygon(g.exterior).area for g in parts)
