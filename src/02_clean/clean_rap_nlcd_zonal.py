"""clean_rap_nlcd_zonal: D1 RAP v3 tree cover × D6 NLCD 2021 × D5 counties → county tree-cover histograms.

Grid: the NLCD 2021 30 m grid in EPSG:5070 (equal-area; every pixel = 900 m²).
RAP (EPSG:4326, ~30 m) is resampled onto that grid with nearest neighbour so original cover values (integer %)
are preserved; RAP nodata (255) is excluded.
Masks (decision log D-012, D-018; docs/hypotheses.md, definition (c)):
  main         = WLFW-style NLCD rule: NLCD 2021 not in {11 water, 21–24 developed, 82 cultivated crops}
  main_noforest = main AND NLCD 2021 not forest (41–43) [sensitivity: removes Black Hills pine forest, review finding 1]
  main_bps     = main AND LANDFIRE BPS not historically forested (Conifer, Hardwood, Hardwood-Conifer) [sensitivity]
  main_bps_rip = main_bps, also excluding BPS Riparian [sensitivity]
  nlcd_52_71   = NLCD 2021 class 52 shrub/scrub or 71 grassland/herbaceous (the originally planned mask; comparison only)
  all_land     = every county pixel except NLCD 11 open water
Output: data/clean/rap_tree_hist.csv — one row per county × year × mask × cover value (0–100), pixel counts.
Tree acres = Σ_v (v/100) × n_v × 900 m² / 4046.856 m²·ac⁻¹.
"""
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

YEARS = [1990, 2012, 2017, 2022, 2025]
CHUNK = 1024
MASKS = ("main", "main_noforest", "main_bps", "main_bps_rip", "nlcd_52_71", "all_land")


def main():
    t0 = time.time()
    counties = gpd.read_file(CLEAN / "sd_counties.gpkg").sort_values("fips").reset_index(drop=True)
    assert len(counties) == 66
    tiles = sorted((RAW / "nlcd").glob("nlcd2021_lc_sd_tile_*.tif"))
    assert len(tiles) == 16, len(tiles)
    nlcd, ntr = merge([str(t) for t in tiles])
    nlcd = nlcd[0]
    with rasterio.open(tiles[0]) as s:
        crs = s.crs
    assert crs.to_epsg() == 5070 and abs(ntr.a - 30) < 1e-9 and abs(ntr.e + 30) < 1e-9
    vals = np.unique(nlcd[::50, ::50])
    print("NLCD classes (sampled):", vals.tolist())
    assert set(vals) <= {0, 11, 12, 21, 22, 23, 24, 31, 41, 42, 43, 52, 71, 81, 82, 90, 95, 250, 255}, vals
    H, W = nlcd.shape
    with rasterio.open(CLEAN / "bps_class_nlcdgrid.tif") as b:
        assert b.transform == ntr and b.shape == (H, W), "BPS class raster not on NLCD grid"
        bps = b.read(1)
    # Zonal statistics implemented directly (no zonal-stats library), in row strips of CHUNK lines so the 284-million-pixel state grid never has to be held
    # for all years at once. For each strip: (1) burn county polygons into a raster of county ids on the NLCD grid,
    # (2) build the boolean land-cover masks from the NLCD and BPS classes, (3) warp that year's RAP tree-cover band
    # from EPSG:4326 onto the same strip, (4) count pixels by (county, cover value) with one bincount per mask.
    ids = counties.index.values + 1  # 1..66, 0 = outside
    shapes = list(zip(counties.geometry, ids))
    rap_src = {y: rasterio.open(RAW / "rap" / f"rap_cover_v3_tree_{y}_sd.tif") for y in YEARS}
    hist = np.zeros((len(MASKS), len(YEARS), 67, 101), dtype=np.int64)
    county_px = np.zeros(67, dtype=np.int64)
    nodata_px = np.zeros((len(YEARS), 67), dtype=np.int64)
    for r0 in range(0, H, CHUNK):
        h = min(CHUNK, H - r0)
        tr = ntr * ntr.translation(0, r0)
        cid = rasterize(shapes, out_shape=(h, W), transform=tr, fill=0, dtype="uint8")
        lc = nlcd[r0:r0 + h]
        bp = bps[r0:r0 + h]
        m_main = ~np.isin(lc, [0, 11, 21, 22, 23, 24, 82, 250, 255])
        m_noforest = m_main & ~np.isin(lc, [41, 42, 43])
        m_bps = m_main & (bp != 1)
        m_bps_rip = m_bps & (bp != 2)
        m_5271 = (lc == 52) | (lc == 71)
        m_all = ~np.isin(lc, [0, 11, 250, 255])
        county_px += np.bincount(cid.ravel(), minlength=67)
        for yi, y in enumerate(YEARS):
            dst = np.full((h, W), 255, dtype="uint8")
            reproject(source=rasterio.band(rap_src[y], 1), destination=dst, dst_transform=tr, dst_crs=crs,
                      resampling=Resampling.nearest, src_nodata=255, dst_nodata=255)
            valid = dst != 255
            nodata_px[yi] += np.bincount(cid[(~valid) & m_main], minlength=67)
            v = np.minimum(dst, 100).astype(np.int64)
            for mi, m in enumerate((m_main, m_noforest, m_bps, m_bps_rip, m_5271, m_all)):
                # county id × 101 + cover value is a unique bin for every (county, cover %) pair
                sel = m & valid & (cid > 0)
                hist[mi, yi] += np.bincount(cid[sel].astype(np.int64) * 101 + v[sel], minlength=67 * 101).reshape(67, 101)
        print(f"rows {r0 + h}/{H}  {time.time() - t0:.0f}s", flush=True)
    rows = []
    for mi, mk in enumerate(MASKS):
        for yi, y in enumerate(YEARS):
            for k, fips in zip(ids, counties["fips"]):
                for cv in range(101):
                    n = int(hist[mi, yi, k, cv])
                    if n:
                        rows.append((fips, y, mk, cv, n))
    out = pd.DataFrame(rows, columns=["fips", "year", "mask", "tree_cover_pct", "n_pixels"])
    out.to_csv(CLEAN / "rap_tree_hist.csv", index=False)
    px = pd.DataFrame({"fips": counties["fips"], "county_pixels": county_px[ids]})
    for yi, y in enumerate(YEARS):
        px[f"rap_nodata_px_main_{y}"] = nodata_px[yi, ids]
    px.to_csv(CLEAN / "rap_zonal_pixel_counts.csv", index=False)
    log_cleaning("D1_D6_rap_nlcd_zonal", rows_in=int(H) * int(W), rows_out=len(out), recoded=0,
                 flagged=int(nodata_px[:, ids].sum()),
                 reason="RAP nearest-resampled to NLCD 30 m EPSG:5070 grid; RAP nodata 255 excluded (flagged count = "
                        "main-mask pixels inside the 66 counties with RAP nodata, summed over years); histograms by county×year×mask")
    print(f"OK clean_rap_nlcd_zonal: {len(out)} histogram rows in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
