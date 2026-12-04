"""Data dictionary D6: NLCD 2021 Land Cover (L48) for South Dakota via the MRLC WCS 2.0.1 service,
requested as a grid of GeoTIFF tiles in the coverage's native Albers CRS (EPSG:5070 axes, 30 m).
Tiles are frozen as raw files and read directly by src/02_clean/clean_rap_nlcd_zonal.py and clean_landfire_bps.py."""
import math

import geopandas as gpd
import rasterio

from dl import RAW, fetch

COV = "mrlc_download__NLCD_2021_Land_Cover_L48"
WCS = "https://www.mrlc.gov/geoserver/mrlc_download/wcs"
TERMS = "MRLC NLCD 2021; USGS public domain"
NT = 4  # 4 x 4 tiles


def main():
    c = gpd.read_file(f"zip://{RAW / 'tiger' / 'tl_2023_us_county.zip'}")
    sd = c[c.STATEFP == "46"].to_crs(5070)
    x0, y0, x1, y1 = sd.total_bounds
    # snap outward to the NLCD 30 m grid (origin at multiples of 30 m offset 15? NLCD grid edges are multiples of 30)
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
            tx1, ty1 = tx0 + dx, ty0 + dy
            params = [("service", "WCS"), ("version", "2.0.1"), ("request", "GetCoverage"),
                      ("coverageid", COV), ("format", "image/geotiff"),
                      ("subset", f"X({tx0},{tx1})"), ("subset", f"Y({ty0},{ty1})")]
            url = WCS + "?" + "&".join(f"{k}={v}" for k, v in params)
            fn = f"nlcd2021_lc_sd_tile_{i}{j}.tif"
            p = fetch("nlcd", url, fn, TERMS, timeout=900)
            with rasterio.open(p) as s:
                assert s.count == 1 and abs(s.res[0] - 30) < 1e-6, (s.count, s.res)
                print(f"OK {fn} {s.width}x{s.height} crs={s.crs.to_epsg()} res={s.res}")


if __name__ == "__main__":
    main()
