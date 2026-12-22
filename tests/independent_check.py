"""Independent recalculation of the main findings. It imports none of the project's code, reads the raw files, and does the
tree-cover step the other way round: the project moves satellite pixels onto the land-cover grid, this script keeps the
satellite grid (every second row and column, exact pixel areas) and moves the land-cover map onto it.
Run:  .venv/Scripts/python.exe tests/independent_check.py   (under a minute; prints results, writes nothing)"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
ACRE = 4046.8564224


def tree_acres(years=(1990, 2022), step=2):
    c = gpd.read_file(f"zip://{RAW / 'tiger/tl_2023_us_county.zip'}")
    c = c[c.STATEFP == "46"].sort_values("GEOID").to_crs(4326).reset_index(drop=True)
    nlcd, nlcd_tr = merge([str(p) for p in sorted((RAW / "nlcd").glob("*.tif"))])
    src = {y: rasterio.open(RAW / f"rap/rap_cover_v3_tree_{y}_sd.tif") for y in years}
    first = src[years[0]]
    area, trees = np.zeros(67), {y: np.zeros(67) for y in years}
    for row in range(0, first.height, 2048):
        win = Window(0, row, first.width, min(2048, first.height - row))
        cover = {y: s.read(1, window=win)[::step, ::step] for y, s in src.items()}
        shape = cover[years[0]].shape
        tr = first.window_transform(win) * rasterio.Affine.translation(-0.5, -0.5) * rasterio.Affine.scale(step)
        county = rasterize(zip(c.geometry, range(1, 67)), out_shape=shape, transform=tr, dtype="uint8")
        land = np.zeros(shape, "uint8")
        reproject(nlcd[0], land, src_transform=nlcd_tr, src_crs="EPSG:5070", dst_transform=tr, dst_crs="EPSG:4326",
                  resampling=Resampling.nearest)
        keep = (county > 0) & ~np.isin(land, [0, 11, 21, 22, 23, 24, 82, 250, 255])
        keep &= np.all([b <= 100 for b in cover.values()], axis=0)
        lat = np.radians(tr.f + tr.e * (np.arange(shape[0]) + 0.5))  # area of a pixel on the WGS84 ellipsoid
        a, e2, w = 6378137.0, 0.00669438, 1 - 0.00669438 * np.sin(lat) ** 2
        px = np.radians(-tr.e) * a * (1 - e2) / w ** 1.5 * np.radians(tr.a) * a * np.cos(lat) / np.sqrt(w) / ACRE
        px = np.repeat(px[:, None], shape[1], axis=1)
        area += np.bincount(county[keep], px[keep], 67)
        for y, b in cover.items():
            trees[y] += np.bincount(county[keep], px[keep] * b[keep] / 100, 67)
    return c, area[1:], {y: v[1:] for y, v in trees.items()}


def spatial_ci(x, c, km):
    """95% interval for the mean of x when counties closer than km are correlated (Conley, Bartlett weights)."""
    xy = c.to_crs(5070).centroid
    dist = np.hypot(xy.x.values[:, None] - xy.x.values, xy.y.values[:, None] - xy.y.values) / 1000
    e = x - x.mean()
    se = np.sqrt((np.clip(1 - dist / km, 0, 1) * np.outer(e, e)).sum()) / len(x)
    return x.mean() - 1.96 * se, x.mean() + 1.96 * se


def main():
    c, area, trees = tree_acres()
    x = 100 * (trees[2022] - trees[1990]) / area
    print("1. Tree cover, recalculated from the raw rasters (paper: 722,452 and 901,996 acres; +0.96 pp; 49 counties)")
    print(f"   {trees[1990].sum():,.0f} acres in 1990, {trees[2022].sum():,.0f} in 2022; mean change {x.mean():+.2f} pp; "
          f"{(x > 0).sum()} of 66 counties up")
    print("   95% CI of the mean if nearby counties are correlated (the paper's 0.57 to 1.38 treats them as independent):")
    for km in (100, 200, 300):
        print("     within {} km: {:.2f} to {:.2f}".format(km, *spatial_ci(x, c, km)))

    w = pd.read_csv(RAW / "wlfw/wlfw_sd_data.csv").set_index("year").treeArea
    print("2. Timing, from the WLFW annual series (thousand acres):",
          ", ".join(f"{y} {w[y] / 1000:.0f}" for y in (1990, 1995, 2000, w.idxmax(), 2010, 2015, 2022)),
          f"(peak {w.idxmax()})")

    print("3. Can grazing value ever cover the cost? Upper bound: full canopy, all forage back in year 1, no retreatment")
    b = pd.read_csv(ROOT / "results/tables/partB_parameters_region.csv").set_index("sdsu_region").beta_lb_per_canopy_ac
    bound = b * 0.25 / 780 * 36.50 * sum(1.05 ** -t for t in range(1, 21))
    print(f"   20-year benefit at central prices: ${bound.min():,.0f} to ${bound.max():,.0f} per acre across regions, against a "
          "cost of $458.61 (medium) or $587.87 (heavy)")


if __name__ == "__main__":
    main()
