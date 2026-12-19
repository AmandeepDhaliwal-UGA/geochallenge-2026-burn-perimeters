"""
StoryMap figures for every fire in fires.json, in one house style.

  python scripts/make_figures.py          -> storymap_assets/
"""
import json
import pickle
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from burnperim import aoi_from_point, map_burn_perimeter, validate  # noqa: E402

OUT, CACHE = ROOT / "storymap_assets", ROOT / "outputs" / "cache"

# ---------------------------------------------------------------- style
INK, ASH, CONCRETE, PAPER, RED, LIGHT = "#161616", "#6b6b68", "#d8d6d0", "#ffffff", "#e4002b", "#efeeea"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 15, "axes.titleweight": "bold", "axes.labelweight": "bold", "axes.labelsize": 15,
                     "xtick.labelsize": 13, "ytick.labelsize": 13, "text.color": INK, "axes.labelcolor": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.unicode_minus": False})
BURN = LinearSegmentedColormap.from_list("burn", ["#f3f2ee", CONCRETE, "#f2a07b", RED, "#5c0011"])
CREDIT = "Sentinel-2 L2A (Copernicus) via Microsoft Planetary Computer"
HALO = [pe.withStroke(linewidth=3, foreground=INK)]


# ---------------------------------------------------------------- data
def load_result(name, f):
    """Run the workflow once per fire; later runs reuse the cached result."""
    cache = CACHE / f"{name}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    bbox = f.get("bbox") or aoi_from_point(*f["point"], f["radius_km"])
    r = map_burn_perimeter(bbox, f["start"], f.get("end"))
    CACHE.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(pickle.dumps(r))
    return r


def stretch(rgb):
    lo, hi = np.nanpercentile(rgb, [1, 99], axis=(0, 1))
    return np.nan_to_num(np.clip((rgb - lo) / (hi - lo), 0, 1) ** 0.85)


def extent(r):
    b = r.dnbr.odc.geobox.extent.boundingbox
    return [b.left, b.right, b.bottom, b.top]


# ---------------------------------------------------------------- map furniture
def scalebar(ax, ext):
    w, h = ext[1] - ext[0], ext[3] - ext[2]
    km = min([1, 2, 5, 10, 20], key=lambda k: abs(k * 1000 - w / 6))
    x0, y0, t = ext[0] + w * 0.04, ext[2] + h * 0.05, h * 0.012
    ax.add_patch(Rectangle((x0 - w * 0.012, y0 - t * 2.2), km * 1000 + w * 0.024, t * 6.2, fc=PAPER, alpha=0.92, zorder=9))
    ax.add_patch(Rectangle((x0, y0), km * 500, t, fc=INK, ec=INK, zorder=10))
    ax.add_patch(Rectangle((x0 + km * 500, y0), km * 500, t, fc=PAPER, ec=INK, zorder=10))
    ax.text(x0, y0 + t * 1.6, "0", fontsize=13, fontweight="bold", zorder=11)
    ax.text(x0 + km * 1000, y0 + t * 1.6, f"{km} km", fontsize=13, fontweight="bold", ha="center", zorder=11)
    xn, yn = ext[1] - w * 0.045, ext[3] - h * 0.12
    ax.annotate("N", xy=(xn, yn + h * 0.06), xytext=(xn, yn), ha="center", color=PAPER, zorder=11, fontsize=15, fontweight="bold",
                arrowprops=dict(arrowstyle="-|>", color=PAPER, lw=1.6), path_effects=HALO)


def map_figure(r, img, path, tag, ref=None, perimeter=False, **imshow):
    ext = extent(r)
    height = 10 * (ext[3] - ext[2]) / (ext[1] - ext[0])
    foot = 0.45 / (height + 0.45)
    fig = plt.figure(figsize=(10, height + 0.45))
    ax = fig.add_axes([0, foot, 1, 1 - foot])
    im = ax.imshow(img, extent=ext, interpolation="nearest", **imshow)
    if ref is not None:
        ref.to_crs(r.crs).boundary.plot(ax=ax, color=PAPER, lw=1.6, ls=(0, (4, 2)), zorder=5)
    if perimeter:
        r.perimeter.boundary.plot(ax=ax, color=RED, lw=1.8, zorder=6,
                                  path_effects=[pe.withStroke(linewidth=3.2, foreground=INK, alpha=0.55)])
    ax.set_axis_off(); ax.set_xlim(ext[:2]); ax.set_ylim(ext[2:])
    scalebar(ax, ext)
    ax.text(ext[0] + (ext[1] - ext[0]) * 0.02, ext[3] - (ext[3] - ext[2]) * 0.03, tag, fontsize=19, fontweight="bold",
            color=PAPER, va="top", zorder=11, path_effects=HALO)
    fig.text(0.01, foot / 2, CREDIT, fontsize=11, color=ASH, va="center")
    if "cmap" in imshow:
        cax = fig.add_axes([0.62, foot * 0.62, 0.35, foot * 0.16])
        cb = fig.colorbar(im, cax=cax, orientation="horizontal")
        cb.outline.set_visible(False); cb.ax.tick_params(labelsize=12, length=0)
        cax.set_title("dNBR: little change to severe burn", fontsize=12, loc="left", color=ASH, pad=4)
    fig.savefig(path, dpi=250, facecolor=PAPER); plt.close(fig)


def hero(r, path):
    fig = plt.figure(figsize=(16, 9)); ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(stretch(r.post_rgb), extent=extent(r))
    r.perimeter.boundary.plot(ax=ax, color=RED, lw=2.4, path_effects=[pe.withStroke(linewidth=4.5, foreground=INK, alpha=0.5)])
    b = r.perimeter.total_bounds
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    hw = max(b[2] - b[0], (b[3] - b[1]) * 16 / 9) * 0.62
    ax.set_xlim(cx - hw, cx + hw); ax.set_ylim(cy - hw * 9 / 16, cy + hw * 9 / 16); ax.set_axis_off()
    fig.savefig(path, dpi=150, pil_kwargs={"quality": 88}); plt.close(fig)


# ---------------------------------------------------------------- charts
def histograms(results, fires, path):
    fig, axs = plt.subplots(1, len(results), figsize=(12, 4.8), constrained_layout=True)
    edges = np.linspace(-0.4, 1.1, 221); mid = (edges[:-1] + edges[1:]) / 2
    for ax, (name, r) in zip(axs, results.items()):
        s = r.stats
        counts, _ = np.histogram(r.dnbr.values[np.isfinite(r.dnbr.values)], edges)
        colors = np.where(mid > s["core_thr"], RED, np.where(mid > s["grow_thr"], "#f2a07b", CONCRETE))
        ax.bar(mid, counts, width=edges[1] - edges[0], color=colors, log=True, linewidth=0)
        for x, label in [(s["grow_thr"], "grow"), (s["core_thr"], "core")]:
            ax.axvline(x, color=INK, lw=1)
            ax.text(x + 0.01, ax.get_ylim()[1] * 0.4, f"{label}  {x:.2f}", fontsize=14, fontweight="bold", rotation=90, va="top")
        ax.set_title(fires[name]["label"], loc="left", fontsize=17)
        ax.set_xlabel("dNBR (offset-corrected)"); ax.set_ylabel("pixels (log scale)")
    fig.savefig(path, dpi=250, facecolor=PAPER); plt.close(fig)


def validation_chart(metrics, results, fires, path):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.4), constrained_layout=True, gridspec_kw={"width_ratios": [1, 1.1]})
    labels, vals = ["IoU", "F1 score", "Precision", "Recall"], [metrics[k] for k in ("IoU", "F1", "precision", "recall")]
    a.barh(labels[::-1], [1] * 4, color=LIGHT, height=0.55)
    a.barh(labels[::-1], vals[::-1], color=INK, height=0.55)
    for i, v in enumerate(vals[::-1]):
        a.text(v - 0.015, i, f"{v:.2f}", color=PAPER, va="center", ha="right", fontsize=15, fontweight="bold")
    a.set_title("Pine Gulch: agreement with MTBS", loc="left", fontsize=17)

    for i, name in enumerate(results):
        ours, official = results[name].stats["perimeter_acres"], fires[name]["official_acres"]
        b.barh(i + 0.18, 1, color=CONCRETE, height=0.32)
        b.barh(i - 0.18, 1, color=LIGHT, height=0.32); b.barh(i - 0.18, ours / official, color=RED, height=0.32)
        b.text(0.02, i + 0.18, f"Official  {official:,.0f} ac", va="center", fontsize=13, fontweight="bold")
        b.text(0.02, i - 0.18, f"This workflow  {ours:,.0f} ac  ({100 * (ours - official) / official:+.1f}%)",
               va="center", fontsize=13, fontweight="bold", color=PAPER)
    b.set_yticks(range(len(results)), [fires[n]["label"].split(",")[0].replace(" Fire", "") for n in results])
    b.set_title("Area inside the perimeter vs. official size", loc="left", fontsize=17)
    for ax in (a, b):
        ax.set_xlim(0, 1.05); ax.set_xticks([]); ax.tick_params(length=0)
        ax.spines[["bottom", "left"]].set_visible(False)
    fig.savefig(path, dpi=250, facecolor=PAPER); plt.close(fig)


def workflow_diagram(path):
    steps = [("Find imagery", "3 clear Sentinel-2 dates\nbefore and after the fire"),
             ("Mask & composite", "Clouds, snow and water\nmasked; median per period"),
             ("Burn index", "NBR, dNBR, offset by the\nunburned border"),
             ("Auto threshold", "Otsu core grows into\nconnected low-severity\nburn"),
             ("Clean up", "Speckle removal, 4 ha\nminimum mapping unit"),
             ("Perimeter", "Polygon, smoothed,\nislands < 50 ha filled"),
             ("Validate & export", "IoU / F1 vs. reference;\nGeoJSON, GPKG, GeoTIFF")]
    fig = plt.figure(figsize=(14, 3.0)); ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 14); ax.set_ylim(0, 3.0); ax.axis("off")
    w, gap = 1.78, 0.2
    for i, (title, text) in enumerate(steps):
        x, hot = 0.12 + i * (w + gap), i == 3
        fg = PAPER if hot else INK
        ax.add_patch(Rectangle((x, 0.5), w, 2.35, fc=RED if hot else PAPER, ec=INK, lw=1.4))
        ax.text(x + 0.12, 2.72, str(i + 1), fontsize=24, fontweight="bold", color=fg, va="top")
        ax.text(x + 0.12, 1.92, title, fontsize=13, fontweight="bold", color=fg, va="top")
        ax.text(x + 0.12, 1.42, text, fontsize=9.6, color=PAPER if hot else ASH, va="top", linespacing=1.3)
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + w + gap - 0.02, 1.7), xytext=(x + w + 0.02, 1.7),
                        arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2))
    ax.text(0.12, 0.2, "Inputs: area of interest + fire dates.   Everything else is computed from the imagery, "
            "with the same settings for every fire.", fontsize=12.5, fontweight="bold")
    fig.savefig(path, dpi=250, facecolor=PAPER); plt.close(fig)


# ---------------------------------------------------------------- main
def main():
    OUT.mkdir(exist_ok=True)
    fires = json.loads((ROOT / "fires.json").read_text())
    results, metrics = {}, {}
    for name, f in fires.items():
        r = results[name] = load_result(name, f)
        ref = gpd.read_file(ROOT / f["reference"]) if f.get("reference") else None
        if ref is not None:
            metrics[name] = validate(r, ref)
        s, pre, post = r.stats, stretch(r.pre_rgb), stretch(r.post_rgb)
        map_figure(r, pre, OUT / f"{name}_1_prefire.png", f"Before  {s['pre_dates'][0]} to {s['pre_dates'][-1]}")
        map_figure(r, post, OUT / f"{name}_2_postfire.png", f"After  {s['post_dates'][0]} to {s['post_dates'][-1]}")
        map_figure(r, r.dnbr.values, OUT / f"{name}_3_dnbr.png", "Burn severity index (dNBR)",
                   cmap=BURN, vmin=-0.1, vmax=0.5)
        map_figure(r, post, OUT / f"{name}_4_perimeter.png", "Mapped perimeter", ref=ref, perimeter=True)
        hero(r, OUT / f"{name}_hero.jpg")
    histograms(results, fires, OUT / "thresholds_histogram.png")
    validation_chart(metrics["pine_gulch_2020"], results, fires, OUT / "validation.png")
    workflow_diagram(OUT / "workflow_diagram.png")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()

