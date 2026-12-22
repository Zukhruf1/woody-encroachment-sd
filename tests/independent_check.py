"""Independent recalculation of the main findings. It imports none of the project's code and does the tree-cover step from the
raw files the other way round: the project moves satellite pixels onto the land-cover grid, this script keeps the
satellite grid (every second row and column, exact pixel areas) and moves the land-cover map onto it.
The budget bound reads its parameters from the result tables.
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
TB = ROOT / "results" / "tables"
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
    v = pd.read_csv(TB / "partA_validation_state.csv").set_index("mask").loc["main"]
    a1 = pd.read_csv(TB / "partA_tests.csv").set_index("hypothesis").loc["H-A1"]
    print("1. Tree cover, recalculated from the raw rasters (published value in brackets)")
    print(f"   1990: {trees[1990].sum():,.0f} acres [{v.tree_ac_1990:,.0f}];  2022: {trees[2022].sum():,.0f} [{v.tree_ac_2022:,.0f}];  "
          f"mean county change {x.mean():+.2f} pp [{a1.effect:+.2f}];  {(x > 0).sum()} of {len(x)} counties up")
    print(f"   95% CI of the mean, counties independent [{a1.ci_low:.2f} to {a1.ci_high:.2f}]; if nearby counties are correlated:")
    for km in (100, 200, 300):
        print("     within {} km: {:.2f} to {:.2f}".format(km, *spatial_ci(x, c, km)))

    w = pd.read_csv(RAW / "wlfw/wlfw_sd_data.csv").set_index("year").treeArea / 1000
    print(f"2. Timing in the WLFW annual series: {w.iloc[0]:.0f} thousand acres in {w.index[0]}, peak {w.max():.0f} in {w.idxmax()}, "
          f"{w.iloc[-1]:.0f} in {w.index[-1]}")

    p = pd.read_csv(TB / "partB_parameters_global.csv").set_index("param").central
    beta = pd.read_csv(TB / "partB_parameters_region.csv").beta_lb_per_canopy_ac
    annuity = sum((1 + p.discount_rate) ** -t for t in range(1, int(p.horizon_yr) + 1))
    bound = beta * p.harvest_efficiency / p.lb_per_aum * p.aum_price_usd_2025 * annuity
    print("3. Can grazing value ever cover the cost? Upper bound: full canopy, all forage back in year 1, no retreatment")
    print(f"   benefit at central prices ${bound.min():,.0f} to ${bound.max():,.0f} per acre across regions; "
          f"cost ${p.mechanical_cost_medium_usd_per_ac:,.2f} (medium), ${p.mechanical_cost_heavy_usd_per_ac:,.2f} (heavy)")


if __name__ == "__main__":
    main()
