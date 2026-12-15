"""All tunable settings in one place. The defaults are used for every fire."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # imagery
    resolution_m: float = 20.0     # native resolution of B8A and B12
    pre_days: int = 60             # search window before the fire start
    post_days: int = 45            # search window after the fire end
    max_scene_cloud: float = 40.0  # scene-level cloud cover limit (%)
    n_dates: int = 3               # clear dates per composite, nearest the fire

    # thresholds
    border_frac: float = 0.08      # outer ring of the AOI used as "unburned" reference
    core_min: float = 0.15         # Otsu core threshold is held to this range
    core_max: float = 0.44
    noise_k: float = 3.0           # grow threshold = noise_k x background noise
    grow_floor: float = 0.05       # ... but never below this

    # clean-up and vector
    mmu_ha: float = 4.0            # minimum mapping unit
    min_frag_frac: float = 0.01    # drop fragments < 1 % of the total burn
    smooth_m: float = 40.0         # buffer out / in
    simplify_m: float = 20.0
    fill_island_ha: float = 50.0   # unburned islands smaller than this are filled

    @property
    def px_ha(self) -> float:
        return self.resolution_m ** 2 / 1e4

    @property
    def mmu_px(self) -> int:
        return max(1, round(self.mmu_ha / self.px_ha))
