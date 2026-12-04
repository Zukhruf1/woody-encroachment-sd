"""clean_landfire_bps: LANDFIRE LF2016 Remap BPS (SD tiles) → data/clean/bps_class_nlcdgrid.tif on the NLCD 2021 grid.
Classes (uint8): 0 = not historically forested, 1 = historically forested (GROUPVEG Conifer, Hardwood,
Hardwood-Conifer), 2 = Riparian (floodplain / depressional wetland systems; sensitivity only), 255 = outside/nodata.
Definition fixed before comparing any result with WLFW (decision log D-018). BPS grid is offset 15 m from the NLCD
grid, so it is resampled with nearest neighbour onto the NLCD grid."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.merge import merge
from rasterio.warp import Resampling, reproject

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

FOREST = {"Conifer", "Hardwood", "Hardwood-Conifer"}


def main():
    attr = pd.read_csv(RAW / "landfire" / "LF16_BPS_200.csv")
    assert {"VALUE", "GROUPVEG", "BPS_NAME"} <= set(attr.columns)
    lut = np.full(65536, 0, dtype=np.uint8)
    for v, g in zip(attr.VALUE, attr.GROUPVEG):
        if v >= 0:
            lut[v] = 1 if g in FOREST else (2 if g == "Riparian" else 0)
    bt = sorted((RAW / "landfire").glob("lf2016_bps_sd_tile_*.tif"))
    assert len(bt) == 16
    bps, btr = merge([str(t) for t in bt])
    bps = bps[0]
    nodata = bps < 0
    cls = lut[np.where(nodata, 0, bps).astype(np.int64)]
    cls[nodata] = 255
    del bps
    nt = sorted((RAW / "nlcd").glob("nlcd2021_lc_sd_tile_*.tif"))
    nlcd, ntr = merge([str(t) for t in nt])
    with rasterio.open(nt[0]) as s:
        crs = s.crs
    dst = np.full(nlcd.shape[1:], 255, dtype=np.uint8)
    reproject(cls, dst, src_transform=btr, src_crs=crs, dst_transform=ntr, dst_crs=crs,
              resampling=Resampling.nearest, src_nodata=255, dst_nodata=255)
    prof = dict(driver="GTiff", dtype="uint8", count=1, crs=crs, transform=ntr, width=dst.shape[1], height=dst.shape[0],
                nodata=255, compress="lzw", tiled=True)
    with rasterio.open(CLEAN / "bps_class_nlcdgrid.tif", "w", **prof) as d:
        d.write(dst, 1)
    vals, cnt = np.unique(dst, return_counts=True)
    log_cleaning("LANDFIRE_bps", rows_in=int(cls.size), rows_out=int(dst.size), recoded=int(cls.size), flagged=int((dst == 255).sum()),
                 reason="BPS VALUE→class via GROUPVEG (forest: Conifer, Hardwood, Hardwood-Conifer; riparian separate); "
                        "nearest-resampled to NLCD grid (15 m offset)")
    print("OK clean_landfire_bps:", dict(zip(vals.tolist(), cnt.tolist())))


if __name__ == "__main__":
    main()
