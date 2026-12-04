"""Benchmark support (scorecard check V1): LANDFIRE LF2016 Remap Biophysical Settings (BPS; LF2020 BPS has no new
data vs LF2016 Remap per LANDFIRE) for South Dakota via LANDFIRE WCS 1.0.0, tiled like NLCD, plus the BPS
attribute table. Used only to build a WLFW-replication mask that removes 'historically forested' land, which is
how WLFW defines its analysis area (wlfw.org/yieldgap SD page, 'Areas analyzed')."""
import math

import geopandas as gpd
import rasterio

from dl import RAW, fetch

WCS = "https://edcintl.cr.usgs.gov/geoserver/landfire_wcs/conus_2016/wcs"
COV = "landfire_wcs:LF2016_BPS_CONUS"
TERMS = "LANDFIRE (USGS/USFS); public domain"
NT = 4


def main():
    c = gpd.read_file(f"zip://{RAW / 'tiger' / 'tl_2023_us_county.zip'}")
    sd = c[c.STATEFP == "46"].to_crs(5070)
    x0, y0, x1, y1 = sd.total_bounds
    pad = 600
    x0 = math.floor((x0 - pad) / 30) * 30
    y0 = math.floor((y0 - pad) / 30) * 30
    x1 = math.ceil((x1 + pad) / 30) * 30
    y1 = math.ceil((y1 + pad) / 30) * 30
    dx = math.ceil((x1 - x0) / NT / 30) * 30
    dy = math.ceil((y1 - y0) / NT / 30) * 30
    for i in range(NT):
        for j in range(NT):
            tx0, ty0 = x0 + i * dx, y0 + j * dy
            w, h = dx // 30, dy // 30
            url = (f"{WCS}?service=WCS&version=1.0.0&request=GetCoverage&coverage={COV}&crs=EPSG:5070"
                   f"&bbox={tx0},{ty0},{tx0 + dx},{ty0 + dy}&width={w}&height={h}&format=GeoTIFF")
            p = fetch("landfire", url, f"lf2016_bps_sd_tile_{i}{j}.tif", TERMS, timeout=900)
            with rasterio.open(p) as s:
                print(f"OK {p.name} {s.width}x{s.height} crs={s.crs} res={s.res} dtype={s.dtypes[0]}")
    # attribute table: VALUE -> BPS_NAME, GROUPVEG
    p = fetch("landfire", "https://landfire.gov/sites/default/files/CSV/LF2016/LF16_BPS_200.csv", "LF16_BPS_200.csv", TERMS)
    print("OK", p.name)


if __name__ == "__main__":
    main()
