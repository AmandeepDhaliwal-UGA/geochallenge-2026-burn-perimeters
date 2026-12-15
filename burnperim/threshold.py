"""Scene-derived dNBR thresholds and hysteresis (core-and-grow) burn detection."""
import numpy as np
from scipy import ndimage as ndi
from skimage.filters import threshold_otsu
from skimage.morphology import binary_opening, disk, remove_small_objects


def border_ring(shape, frac: float) -> np.ndarray:
    ny, nx = shape
    by, bx = max(1, int(ny * frac)), max(1, int(nx * frac))
    ring = np.zeros(shape, bool)
    ring[:by], ring[-by:], ring[:, :bx], ring[:, -bx:] = True, True, True, True
    return ring


def offset_and_noise(dnbr, valid, p):
    """Median (offset) and robust spread (noise) of dNBR in the unburned border ring."""
    v = dnbr[border_ring(dnbr.shape, p.border_frac) & valid]
    offset = float(np.median(v))
    noise = float(1.4826 * np.median(np.abs(v - offset)))
    return offset, noise


def thresholds(dnbr, valid, noise, p):
    """Core = Otsu (held to [core_min, core_max]); grow = noise_k x noise (>= grow_floor, <= core)."""
    vals = dnbr[valid & (dnbr > -1) & (dnbr < 1.5)]
    otsu = float(threshold_otsu(vals))
    core = float(np.clip(otsu, p.core_min, p.core_max))
    grow = float(np.clip(p.noise_k * noise, p.grow_floor, core))
    return otsu, core, grow


def hysteresis(dnbr, valid, core_thr, grow_thr, p) -> np.ndarray:
    """Burn = connected regions above `grow_thr` that contain a real core patch above `core_thr`."""
    core = remove_small_objects(binary_opening((dnbr > core_thr) & valid, disk(1)), min_size=p.mmu_px)
    labels, _ = ndi.label((dnbr > grow_thr) & valid, structure=np.ones((3, 3)))
    seeds = np.unique(labels[core])
    return np.isin(labels, seeds[seeds > 0])
