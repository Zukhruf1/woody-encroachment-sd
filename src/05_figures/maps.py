"""County maps: EPSG:5070, scale bar, north arrow, source line, colorblind-safe palettes (ColorBrewer PuOr /
YlOrBr / viridis; Okabe–Ito for LISA categories). Suppressed values are shown hatched grey and labelled.
Outputs results/figures/map_*.png."""
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib_scalebar.scalebar import ScaleBar  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, FIGS, TABLES  # noqa: E402


def base(title, source):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.set_axis_off()
    ax.set_title(title, fontsize=11)
    ax.add_artist(ScaleBar(1, units="m", location="lower left", length_fraction=0.2, box_alpha=0.6))
    ax.annotate("N", xy=(0.96, 0.93), xytext=(0.96, 0.80), xycoords="axes fraction", ha="center", va="center", fontsize=11,
                arrowprops=dict(facecolor="black", width=3, headwidth=9))
    fig.text(0.01, 0.01, source, fontsize=6.5)
    return fig, ax


def choropleth(gdf, col, title, source, cmap, label, out, norm=None, na_label="Suppressed / not published"):
    fig, ax = base(title, source)
    has = gdf[gdf[col].notna()]
    na = gdf[gdf[col].isna()]
    vmax = float(has[col].abs().max())
    nd = 0 if vmax >= 100 else (1 if vmax >= 2 else 2)
    norm = norm or mcolors.Normalize(vmin=float(has[col].min()), vmax=float(has[col].max()))
    has.plot(column=col, ax=ax, cmap=cmap, norm=norm, edgecolor="white", linewidth=0.4)
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=ax, shrink=0.7, label=label)
    cb.formatter = mticker.FuncFormatter(lambda x, _: f"{x:,.{nd}f}")
    cb.update_ticks()
    if len(na):
        na.plot(ax=ax, color="#d9d9d9", hatch="///", edgecolor="white", linewidth=0.4)
        ax.legend(handles=[Patch(facecolor="#d9d9d9", hatch="///", label=f"{na_label} (n = {len(na)})")],
                  loc="upper left", bbox_to_anchor=(0.0, -0.02), fontsize=7, frameon=False)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(FIGS / out, dpi=200)
    plt.close(fig)


def main():
    g = gpd.read_file(CLEAN / "sd_counties.gpkg")
    p = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    g = g.merge(p, on=["fips", "county_name"], validate="1:1")
    assert g.crs.to_epsg() == 5070 and len(g) == 66
    v = g.tree_chg_pp_1990_2022
    lim = float(np.nanmax(np.abs(v)))
    choropleth(g, "tree_chg_pp_1990_2022", "Change in tree-covered share of the analysis mask (non-crop land), 1990–2022",
               "Source: RAP v3 tree cover (Allred et al. 2021) on NLCD 2021 analysis mask (all land except water, developed, cultivated; includes forest); TIGER 2023.",
               "PuOr_r", "percentage points", "map_tree_change.png", norm=mcolors.TwoSlopeNorm(vmin=-lim, vcenter=0, vmax=lim))
    choropleth(g, "wlfw_loss_pct_2022", "Rangeland production lost to tree encroachment, 2022 (WLFW)",
               "Source: Working Lands for Wildlife yield-gap county tables (RAP v3 revision, 2023-11-10); Morford et al. 2022.",
               "YlOrBr", "% of potential herbaceous production", "map_wlfw_loss.png")
    g["eqip_usd_per_1000_rangeland_ac"] = g.eqip_314_338_usd_2025 / g.rangeland_ac * 1000
    choropleth(g, "eqip_usd_per_1000_rangeland_ac", "EQIP brush management (314) + prescribed burning (338), FY2014–2023",
               "Source: NRCS Financial Assistance Program data (2023-08); dollars obligated, real 2025 USD (BEA GDP deflator).",
               "viridis", "$ per 1,000 rangeland acres", "map_eqip_per_1000ac.png",
               na_label="Suppressed (no published county total)")
    lisa = pd.read_csv(TABLES / "partA_lisa.csv", dtype={"fips": str})
    gl = g[["fips", "geometry"]].merge(lisa, on="fips", validate="1:1")
    colors = {"High-High": "#D55E00", "Low-Low": "#0072B2", "High-Low": "#E69F00", "Low-High": "#56B4E9", "Not significant": "#e0e0e0"}
    fig, ax = base("LISA clusters of tree-cover change 1990–2022 (queen contiguity, 999 permutations, p < 0.05)",
                   "Source: RAP v3 / NLCD 2021 (this study); local Moran's I (esda).")
    for k, c in colors.items():
        s = gl[gl.lisa_cluster == k]
        if len(s):
            s.plot(ax=ax, color=c, edgecolor="white", linewidth=0.4)
    ax.legend(handles=[Patch(facecolor=c, label=f"{k} (n = {int((gl.lisa_cluster == k).sum())})") for k, c in colors.items()],
              loc="center left", bbox_to_anchor=(1.0, 0.5), fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(FIGS / "map_lisa.png", dpi=200)
    plt.close(fig)
    choropleth(g, "rotgraze_share_cattle_ops_2022", "Share of cattle operations using rotational or MIG grazing, 2022",
               "Source: USDA NASS Census of Agriculture 2022 (Quick Stats); operations with cattle inventory as denominator.",
               "viridis", "share of cattle operations", "map_rotgraze_share_2022.png")
    print("OK maps: 5 figures")


if __name__ == "__main__":
    main()
