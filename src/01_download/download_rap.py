"""Data dictionary D1 (+D2): windowed /vsicurl/ reads of RAP v3 rasters clipped to the South Dakota bbox.

D1 cover v3, band 6 = tree (README), native ~30 m, years 1990, 2012, 2017, 2022 (+2025 descriptive).
D2 biomass v3 (context/consistency check only) is read at overview level 8 (~240 m) to keep the
download small; that choice is logged in docs/decisions.md.
The bbox is the TIGER 2023 SD county union bounds buffered by 0.02 deg.
"""
import sys
import time

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.windows import Window, from_bounds

from dl import RAW, record

BASE = "https://rangeland.ntsg.umt.edu/data/rap"
ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="10", GDAL_HTTP_RETRY_DELAY="5",
           GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
           CPL_VSIL_CURL_CHUNK_SIZE="4194304", VSI_CACHE="TRUE", VSI_CACHE_SIZE="268435456",
           GDAL_HTTP_TIMEOUT="300")
COVER_YEARS = [1990, 2012, 2017, 2022, 2025]
TERMS = "RAP v3, CC0 1.0 (README); attribute Allred et al. 2021"


def sd_bounds():
    c = gpd.read_file(f"zip://{RAW / 'tiger' / 'tl_2023_us_county.zip'}")
    sd = c[c.STATEFP == "46"].to_crs(4326)
    assert len(sd) == 66, len(sd)
    x0, y0, x1, y1 = sd.total_bounds
    b = 0.02
    return x0 - b, y0 - b, x1 + b, y1 + b


def grab(url, out, band, bounds, overview=None, chunk_rows=1024):
    src_path = "/vsicurl/" + url
    with rasterio.Env(**ENV):
        kw = {"overview_level": overview} if overview is not None else {}
        with rasterio.open(src_path, **kw) as s:
            win = from_bounds(*bounds, transform=s.transform).round_offsets().round_lengths()
            prof = dict(driver="GTiff", dtype=s.dtypes[band - 1], count=1, crs=s.crs,
                        transform=s.window_transform(win), width=int(win.width), height=int(win.height),
                        nodata=s.nodata, compress="lzw", tiled=True, blockxsize=256, blockysize=256,
                        BIGTIFF="IF_SAFER")
            tmp = out.with_suffix(".part.tif")
            with rasterio.open(tmp, "w", **prof) as d:
                for r0 in range(0, int(win.height), chunk_rows):
                    h = min(chunk_rows, int(win.height) - r0)
                    w = Window(win.col_off, win.row_off + r0, win.width, h)
                    arr = s.read(band, window=w)
                    d.write(arr, 1, window=Window(0, r0, win.width, h))
                    print(f"  {out.name}: rows {r0 + h}/{int(win.height)}", flush=True)
                d.update_tags(source_url=url, band=str(band), window=str(win),
                              overview=str(overview), bbox=str(bounds))
    tmp.replace(out)


def main():
    bounds = sd_bounds()
    print("SD bbox", bounds)
    out_dir = RAW / "rap"
    out_dir.mkdir(parents=True, exist_ok=True)
    years = [int(a) for a in sys.argv[1:]] or COVER_YEARS
    for y in years:
        out = out_dir / f"rap_cover_v3_tree_{y}_sd.tif"
        if out.exists():
            print("exists", out.name)
            continue
        url = f"{BASE}/rap-vegetation-cover/v3/vegetation-cover-v3-{y}.tif"
        t = time.time()
        grab(url, out, band=6, bounds=bounds)
        record("rap", url, out, TERMS, method=f"rasterio windowed /vsicurl/ read, band 6 (tree), bbox {bounds}")
        print(f"OK {out.name} {out.stat().st_size:,} bytes in {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
