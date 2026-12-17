"""Part B: partial budget of woody-plant control per treated acre, by SDSU region × infestation level × control method.

Control methods (cost sets; decision log D-014, D-033):
  mechanical  : NRCS SD practice 314 — Low = Manual Control, Hand Application; Medium/Heavy = Mechanical Control for Large
                Shrubs, Medium/Heavy; maintenance retreatment = Manual Control, Hand Application every K years.
  fire        : NRCS SD practice 338 — "Level Terrain, Volatile or Woody Fuel" at every infestation level; maintenance =
                the same burn every K years (prescribed-fire arm of the original spec "mechanical removal ± fire").
  fire_steep  : sensitivity — 338 "Steep Terrain, Volatile or Woody Fuel".
Partial budget per year t (real 2025 USD per acre):
  added returns   = Δforage_t × HE / 780 × p_AUM      (forage recovered relative to the no-control counterfactual)
  reduced costs   = 0
  added costs     = C at t = 0 (minus the EQIP payment in the 'with EQIP' case) + maintenance every K years (t < H)
  reduced returns = 0 (no deferment modelled; limitation)
Δforage_t = β × c_cf,t × ramp_t, c_cf,t = min(1, c_L (1+g)^t) (treated canopy held at 0 by maintenance),
ramp_t = min(1, t / R) for t ≥ 1, 0 at t = 0. NPV = Σ_{t=0..H} net_t / (1+r)^t. Break-even = first t with cumulative ≥ 0.
Parameter sources: decision log D-025 … D-033. Outputs: results/tables/partB_*.csv, results/figures/tornado_npv.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, FIGS, SEED, TABLES  # noqa: E402

AC_PER_PX = 900 / 4046.8564224
# Fixed parameters with their sources and page references: data/raw/params/parameters.csv
_PAR = pd.read_csv(Path(__file__).resolve().parents[2] / "data" / "raw" / "params" / "parameters.csv").set_index("parameter")


def _p(name, cast=float):
    r = _PAR.loc[name]
    return cast(r.central), (cast(r.low), cast(r.high))


LB_PER_AUM = _p("lb_per_aum")[0]                              # SDSU S-0013-51
HE_CENTRAL, HE_RANGE = _p("harvest_efficiency")               # NRCS ND R1810
R_CENTRAL, R_RANGE = _p("discount_rate")                      # OMB A-4
K_CENTRAL, K_RANGE = _p("retreatment_interval_yr", int)       # sensitivity range (no cited value)
RAMP_CENTRAL, RAMP_RANGE = _p("recovery_ramp_yr", int)        # sensitivity range (no cited value)
H_MAIN, H_ALT = _p("horizon_yr", int)[0], _p("horizon_yr", int)[1][0]
ENCROACH_T = _p("encroached_threshold_pct", int)[0]           # % tree cover (D-027)
N_DRAWS = _p("n_draws", int)[0]
LEVELS = ("low", "medium", "heavy")
FIRE = "Level Terrain, Volatile or Woody Fuel"
FIRE_STEEP = "Steep Terrain, Volatile or Woody Fuel"
MAN = (314, "Manual Control, Hand Application")
MECH_HEAVY = (314, "Mechanical Control for Large Shrubs, Heavy Infestations")
# Each level: (initial practice, scenario) and (maintenance practice, scenario).
# Fire is not applicable to heavy infestation (mature redcedar > 6 ft is not effectively controlled by prescribed fire:
# Weir & Engle NREM-5053; Crockford et al. 2017 NREM-2902); the fire strategy uses mechanical control there
# (decision log D-042 — assumption corrected after seeing results).
COST_SETS = {
    "mechanical": {"low": (MAN, MAN), "medium": ((314, "Mechanical Control for Large Shrubs, Medium Infestation"), MAN),
                   "heavy": (MECH_HEAVY, MAN)},
    "fire": {"low": ((338, FIRE), (338, FIRE)), "medium": ((338, FIRE), (338, FIRE)), "heavy": (MECH_HEAVY, MAN)},
    "fire_steep": {"low": ((338, FIRE_STEEP), (338, FIRE_STEEP)), "medium": ((338, FIRE_STEEP), (338, FIRE_STEEP)),
                   "heavy": (MECH_HEAVY, MAN)},
    "mechanical_small_shrub": {"low": ((314, "Chemical Control, Individual Plant Treatment"), MAN),
                               "medium": ((314, "Mechanical Control for Small Shrubs, Medium Infestation"), MAN),
                               "heavy": ((314, "Mechanical Control for Small Shrubs, Heavy Infestation"), MAN)},
}
MAIN_SETS = ("mechanical", "fire")
GREGORY = "46053"


# ------------------------------------------------------------------ core budget (vectorised over draws)
def npv_path(beta, c0, g, he, p, r, cost0, maint, K=K_CENTRAL, R=RAMP_CENTRAL, H=H_MAIN):
    """Net present value of controlling one acre, relative to leaving it untreated.

    Inputs (scalars, or arrays of Monte Carlo draws that broadcast together):
      beta   lb of herbaceous production lost per acre of tree canopy per year (WLFW yield gap ÷ tree-area gain)
      c0     canopy fraction of the acre at treatment (0–1), by infestation level
      g      annual growth rate of canopy without control (compound; canopy capped at 1)
      he     harvest efficiency: share of production that is grazed
      p      value of one animal unit month, real 2025 USD
      r      real discount rate
      cost0  treatment cost at t = 0, USD per acre (net of the EQIP payment in the 'with EQIP' case)
      maint  retreatment cost, USD per acre, paid at t = K, 2K, … while t < H
      K, R, H  retreatment interval, years for forage to recover fully, horizon (years)
    Year t:  benefit_t = beta · min(1, c0 (1+g)^t) · min(1, t/R) · he / 780 lb per AUM · p     (0 at t = 0)
             cost_t    = cost0 at t = 0; maint at retreatment years
             NPV       = Σ_{t=0..H} (benefit_t − cost_t) / (1 + r)^t
    Returns (npv, net_by_year); net_by_year is undiscounted and has shape (..., H+1)."""
    beta, c0, g, he, p, r, cost0 = map(np.asarray, (beta, c0, g, he, p, r, cost0))
    shape = np.broadcast(beta, c0, g, he, p, r, cost0).shape
    tt = np.arange(H + 1).reshape((1,) * len(shape) + (-1,))
    ex = lambda a: np.asarray(a).reshape(np.asarray(a).shape + (1,))  # noqa: E731
    c_cf = np.minimum(1.0, ex(c0) * (1 + ex(g)) ** tt)
    ramp = np.where(tt == 0, 0.0, np.minimum(1.0, tt / R))
    forage_lb = ex(beta) * c_cf * ramp
    returns = forage_lb * ex(he) / LB_PER_AUM * ex(p)
    # maintenance at K, 2K, … strictly inside the horizon (none in the terminal year, which has no later benefit)
    costs = np.where(tt == 0, ex(cost0), 0.0) + np.where((tt > 0) & (tt % K == 0) & (tt < H), maint, 0.0)
    net = returns - costs
    return (net / (1 + ex(r)) ** tt).sum(-1), net


def break_even_year(net, r):
    """First year in which cumulative discounted net benefit is ≥ 0; NaN if that never happens within the horizon."""
    cum = np.cumsum(net / (1 + r) ** np.arange(len(net)))
    idx = np.where(cum >= 0)[0]
    return int(idx[0]) if len(idx) else np.nan


# ------------------------------------------------------------------ parameters from data
def parameters():
    """Build every data-derived input of the budget. Returns (P, w, panel, price, sets):
      P      one row per SDSU land-market region: beta (lb lost per canopy acre), g (1990→2022 compound growth of tree
             acres), canopy fraction of a low / medium / heavy acre (mean cover within the lower / middle / upper third
             of encroached pixels, RAP 2022, for thresholds 5, 10, 20% cover), and encroached acres
      w      county-level beta (resampled within region in the Monte Carlo); panel = county panel with county growth
      price  NASS South Dakota grazing fee per AUM in real 2025 USD: 2025 value, and the 2016–2025 minimum and maximum
      sets   treatment cost, EQIP payment and maintenance cost per infestation level for each cost set (NRCS SD
             practice scenarios 314 and 338)"""
    panel = pd.read_csv(CLEAN / "county_panel.csv", dtype={"fips": str})
    reg = panel[["fips", "sdsu_region"]]
    w = panel[["fips", "sdsu_region", "wlfw_loss_tons_2022", "wlfw_tree_ac_2022", "wlfw_tree_ac_1990"]].copy()
    w["gain"] = w.wlfw_tree_ac_2022 - w.wlfw_tree_ac_1990
    w["beta_cty"] = np.where(w.gain > 0, w.wlfw_loss_tons_2022 * 2000 / w.gain, np.nan)
    panel["g_cty"] = (panel.tree_ac_2022 / panel.tree_ac_1990) ** (1 / 32) - 1
    h = pd.read_csv(CLEAN / "rap_tree_hist.csv", dtype={"fips": str})
    h = h[(h["mask"] == "main") & (h.year == 2022)].merge(reg, on="fips")
    rows = []
    for rg, g in panel.groupby("sdsu_region"):
        pos = w[(w.sdsu_region == rg) & (w.gain > 0)]
        out = {"sdsu_region": rg, "beta_lb_per_canopy_ac": pos.wlfw_loss_tons_2022.sum() * 2000 / pos.gain.sum(),
               "g_cagr": (g.tree_ac_2022.sum() / g.tree_ac_1990.sum()) ** (1 / 32) - 1,
               "n_counties": len(g), "n_counties_pos_gain": len(pos)}
        hh = h[h.sdsu_region == rg].groupby("tree_cover_pct").n_pixels.sum()
        for T in (5, 10, 20):
            e = hh[hh.index >= T]
            cum = (e.cumsum() / e.sum()).values
            q1, q2 = np.searchsorted(cum, 1 / 3), np.searchsorted(cum, 2 / 3)
            for name, b in zip(LEVELS, (e.iloc[: q1 + 1], e.iloc[q1 + 1: q2 + 1], e.iloc[q2 + 1:])):
                out[f"c_{name}_T{T}"] = float((b.index.values * b.values).sum() / b.values.sum() / 100) if b.sum() else np.nan
            out[f"encroached_ac_T{T}"] = float(e.sum() * AC_PER_PX)
        rows.append(out)
    P = pd.DataFrame(rows)
    fee = pd.read_csv(CLEAN / "nass_grazing_fee_state.csv").merge(pd.read_csv(CLEAN / "deflator.csv"), on="year")
    fee["aum_usd_2025"] = fee.graze_usd_per_aum_nominal * fee.to_usd_2025
    f10 = fee[fee.year.between(2016, 2025)]
    price = dict(central=float(fee.loc[fee.year == 2025, "aum_usd_2025"].iloc[0]), lo=float(f10.aum_usd_2025.min()),
                 hi=float(f10.aum_usd_2025.max()))
    sc = pd.read_csv(CLEAN / "nrcs_scenarios_314_338.csv").set_index(["practice", "scenario_name"])
    sets = {}
    for name, s in COST_SETS.items():
        lv = {k: dict(cost=float(sc.loc[init, "cost_usd_per_unit"]), pay=float(sc.loc[init, "payment_usd_per_ac_regular"]),
                      practice=init[0], scenario=init[1], maint=float(sc.loc[mnt, "cost_usd_per_unit"]), maint_scenario=mnt[1])
              for k, (init, mnt) in s.items()}
        sets[name] = dict(levels=lv)
    return P, w, panel, price, sets


def main():
    P, w, panel, price, sets = parameters()
    P.to_csv(TABLES / "partB_parameters_region.csv", index=False)
    glob = [dict(param="aum_price_usd_2025", **price),
            dict(param="harvest_efficiency", central=HE_CENTRAL, lo=HE_RANGE[0], hi=HE_RANGE[1]),
            dict(param="discount_rate", central=R_CENTRAL, lo=R_RANGE[0], hi=R_RANGE[1]),
            dict(param="retreatment_interval_yr", central=K_CENTRAL, lo=K_RANGE[0], hi=K_RANGE[1]),
            dict(param="recovery_ramp_yr", central=RAMP_CENTRAL, lo=RAMP_RANGE[0], hi=RAMP_RANGE[1]),
            dict(param="lb_per_aum", central=LB_PER_AUM, lo=LB_PER_AUM, hi=LB_PER_AUM),
            dict(param="horizon_yr", central=H_MAIN, lo=H_ALT, hi=H_MAIN),
            dict(param="encroached_threshold_pct", central=ENCROACH_T, lo=5, hi=20)]
    for sn, s in sets.items():
        for k, v in s["levels"].items():
            glob.append(dict(param=f"{sn}_cost_{k}_usd_per_ac", central=v["cost"], lo=v["cost"], hi=v["cost"]))
            glob.append(dict(param=f"{sn}_eqip_payment_{k}_usd_per_ac", central=v["pay"], lo=v["pay"], hi=v["pay"]))
            glob.append(dict(param=f"{sn}_maintenance_cost_{k}_usd_per_ac", central=v["maint"], lo=v["maint"], hi=v["maint"]))
    pd.DataFrame(glob).to_csv(TABLES / "partB_parameters_global.csv", index=False)

    # ---------------- deterministic central NPVs
    det = []
    for sn, s in sets.items():
        for _, rg in P.iterrows():
            for lev in LEVELS:
                for eq in (False, True):
                    for H in (H_MAIN, H_ALT):
                        c0 = s["levels"][lev]["cost"] - (s["levels"][lev]["pay"] if eq else 0)
                        npv, net = npv_path(rg.beta_lb_per_canopy_ac, rg[f"c_{lev}_T{ENCROACH_T}"], rg.g_cagr, HE_CENTRAL,
                                            price["central"], R_CENTRAL, c0, s["levels"][lev]["maint"], H=H)
                        det.append(dict(cost_set=sn, sdsu_region=rg.sdsu_region, infestation=lev, eqip=eq, horizon=H,
                                        npv_usd_per_ac=float(npv), break_even_year=break_even_year(net[0] if net.ndim > 1 else net, R_CENTRAL),
                                        upfront_cost=c0, canopy=rg[f"c_{lev}_T{ENCROACH_T}"]))
    D = pd.DataFrame(det)
    D.to_csv(TABLES / "partB_npv_central.csv", index=False)

    # ---------------- Monte Carlo (only cited / data-derived parameters vary; same draws for every cost set)
    # Per region, 10,000 draws: beta and g each resampled independently from that region's counties (empirical distribution),
    # harvest efficiency, AUM value and discount rate uniform on their documented ranges. Treatment costs, K and R are
    # held at central values (they are varied in the tornado chart instead), so the distributions are conditional on cost.
    # Decision rules (decision log D-032): H-B1 rejects NPV ≤ 0 when P(NPV ≤ 0) < 0.05; H-B2 rejects when
    # P(NPV_low − NPV_heavy ≤ 0) < 0.05; the H-B3 "flip" is NPV < 0 without EQIP and > 0 with it in the same draw.
    rng = np.random.default_rng(SEED)
    draws = {}
    for _, rg in P.iterrows():
        cb = w[(w.sdsu_region == rg.sdsu_region) & w.beta_cty.notna()].beta_cty.values
        cg = panel.loc[panel.sdsu_region == rg.sdsu_region, "g_cty"].replace([np.inf, -np.inf], np.nan).dropna().values
        draws[rg.sdsu_region] = dict(beta=rng.choice(cb, N_DRAWS), g=rng.choice(cg, N_DRAWS), he=rng.uniform(*HE_RANGE, N_DRAWS),
                                     p=rng.uniform(price["lo"], price["hi"], N_DRAWS), r=rng.uniform(*R_RANGE, N_DRAWS))
    mc_rows, diff_rows, flip_rows, q_rows = [], [], [], []
    for sn, s in sets.items():
        for _, rg in P.iterrows():
            d = draws[rg.sdsu_region]
            res = {}
            for lev in LEVELS:
                for eq in (False, True):
                    c0 = s["levels"][lev]["cost"] - (s["levels"][lev]["pay"] if eq else 0)
                    npv, _ = npv_path(d["beta"], rg[f"c_{lev}_T{ENCROACH_T}"], d["g"], d["he"], d["p"], d["r"],
                                      np.full(N_DRAWS, c0), s["levels"][lev]["maint"])
                    res[(lev, eq)] = npv
                    if sn in MAIN_SETS:  # distribution summary for the Monte Carlo figure (no extra random draws)
                        qt = np.percentile(npv, np.arange(1, 100))
                        q_rows += [dict(cost_set=sn, sdsu_region=rg.sdsu_region, infestation=lev, eqip=eq, pct=k + 1,
                                        npv_usd_per_ac=float(v)) for k, v in enumerate(qt)]
                    mc_rows.append(dict(cost_set=sn, sdsu_region=rg.sdsu_region, infestation=lev, eqip=eq, mean_npv=npv.mean(),
                                        p05=np.percentile(npv, 5), p50=np.median(npv), p95=np.percentile(npv, 95),
                                        p_npv_gt0=(npv > 0).mean(), reject_HB1=(npv <= 0).mean() < 0.05))
                flip_rows.append(dict(cost_set=sn, sdsu_region=rg.sdsu_region, infestation=lev,
                                      p_flip=((res[(lev, False)] < 0) & (res[(lev, True)] > 0)).mean()))
            for eq in (False, True):
                dd = res[("low", eq)] - res[("heavy", eq)]
                diff_rows.append(dict(cost_set=sn, sdsu_region=rg.sdsu_region, eqip=eq, mean_diff_low_minus_heavy=dd.mean(),
                                      p05=np.percentile(dd, 5), p95=np.percentile(dd, 95), p_diff_gt0=(dd > 0).mean(),
                                      reject_HB2=(dd <= 0).mean() < 0.05))
    MC, DF, FL = pd.DataFrame(mc_rows), pd.DataFrame(diff_rows), pd.DataFrame(flip_rows)
    MC.to_csv(TABLES / "partB_mc_npv.csv", index=False)
    DF.to_csv(TABLES / "partB_mc_lowvsheavy.csv", index=False)
    FL.to_csv(TABLES / "partB_mc_flip.csv", index=False)
    pd.DataFrame(q_rows).to_csv(TABLES / "partB_mc_quantiles.csv", index=False)

    # ---------------- sensitivity: encroachment threshold × cost set
    sens = []
    for sn, s in sets.items():
        for _, rg in P.iterrows():
            for T in (5, 10, 20):
                for lev in LEVELS:
                    npv, _ = npv_path(rg.beta_lb_per_canopy_ac, rg[f"c_{lev}_T{T}"], rg.g_cagr, HE_CENTRAL, price["central"],
                                      R_CENTRAL, s["levels"][lev]["cost"], s["levels"][lev]["maint"])
                    sens.append(dict(cost_set=sn, sdsu_region=rg.sdsu_region, threshold_pct=T, infestation=lev, npv_usd_per_ac=float(npv)))
    pd.DataFrame(sens).to_csv(TABLES / "partB_sensitivity.csv", index=False)

    # ---------------- Gregory County value for the independent R check (scorecard check V3)
    gp = panel.set_index("fips").loc[GREGORY]
    rg = P.set_index("sdsu_region").loc[gp.sdsu_region]
    beta_g = gp.wlfw_loss_tons_2022 * 2000 / (gp.wlfw_tree_ac_2022 - gp.wlfw_tree_ac_1990)
    g_g = (gp.tree_ac_2022 / gp.tree_ac_1990) ** (1 / 32) - 1
    mech = sets["mechanical"]
    npv_g, _ = npv_path(beta_g, rg.c_medium_T10, g_g, HE_CENTRAL, price["central"], R_CENTRAL,
                        mech["levels"]["medium"]["cost"], mech["levels"]["medium"]["maint"])
    pd.DataFrame([dict(county="Gregory", fips=GREGORY, cost_set="mechanical", infestation="medium", eqip=False,
                       npv_script=float(npv_g))]).to_csv(TABLES / "partB_gregory_script.csv", index=False)

    # ---------------- tornado: acre-weighted medium-infestation mechanical NPV, no EQIP
    # One-at-a-time sensitivity: each parameter is moved to its low and high value with all others at central values;
    # regions are weighted by encroached acres. Swing = |NPV(high) − NPV(low)|.
    wts = P.set_index("sdsu_region")[f"encroached_ac_T{ENCROACH_T}"]
    wts = wts / wts.sum()

    def state_npv(**kw):
        tot = 0.0
        for _, r_ in P.iterrows():
            args = dict(beta=r_.beta_lb_per_canopy_ac, c0=r_[f"c_medium_T{ENCROACH_T}"], g=r_.g_cagr, he=HE_CENTRAL,
                        p=price["central"], r=R_CENTRAL, cost0=mech["levels"]["medium"]["cost"], maint=mech["levels"]["medium"]["maint"],
                        K=K_CENTRAL, R=RAMP_CENTRAL, H=H_MAIN)
            args.update(kw)
            tot += wts[r_.sdsu_region] * float(npv_path(**args)[0])
        return tot
    base = state_npv()
    bq = w.beta_cty.quantile([0.1, 0.9]).values
    gq = panel.g_cty.replace([np.inf, -np.inf], np.nan).quantile([0.1, 0.9]).values
    cm = mech["levels"]["medium"]["cost"]
    tor = [("Value per AUM (NASS 2016–2025, real)", dict(p=price["lo"]), dict(p=price["hi"])),
           ("Harvest efficiency 25–30%", dict(he=HE_RANGE[0]), dict(he=HE_RANGE[1])),
           ("Discount rate 7% vs 3%", dict(r=R_RANGE[1]), dict(r=R_RANGE[0])),
           ("Lost production per canopy acre (county P10–P90)", dict(beta=bq[0]), dict(beta=bq[1])),
           ("Tree-cover growth rate (county P10–P90)", dict(g=gq[0]), dict(g=gq[1])),
           ("Retreatment interval 5 vs 15 yr", dict(K=K_RANGE[0]), dict(K=K_RANGE[1])),
           ("Recovery ramp 5 vs 1 yr", dict(R=RAMP_RANGE[1]), dict(R=RAMP_RANGE[0])),
           ("Treatment cost +25% / −25%", dict(cost0=cm * 1.25), dict(cost0=cm * 0.75)),
           ("Horizon 10 vs 20 yr", dict(H=H_ALT), dict(H=H_MAIN))]
    TR = pd.DataFrame([dict(parameter=n, npv_low=state_npv(**lo), npv_high=state_npv(**hi), base=base) for n, lo, hi in tor])
    TR["swing"] = (TR.npv_high - TR.npv_low).abs()
    TR = TR.sort_values("swing")
    TR.to_csv(TABLES / "partB_tornado.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    y = np.arange(len(TR))
    ax.barh(y, TR.npv_low - base, left=base, color="#0072B2", label="first value listed")
    ax.barh(y, TR.npv_high - base, left=base, color="#E69F00", label="second value listed")
    ax.axvline(base, color="k", lw=0.8)
    ax.axvline(0, color="grey", lw=0.6, ls="--")
    ax.set_yticks(y, TR.parameter, fontsize=8)
    ax.set_xlabel("20-yr NPV per treated acre, mechanical, medium infestation, no EQIP (real 2025 $)")
    ax.set_title("Sensitivity of NPV (acre-weighted across SD regions)", fontsize=10)
    ax.legend(fontsize=8, loc="lower right")
    fig.text(0.01, 0.01, "Sources: NRCS SD 314 scenarios; WLFW/RAP; NASS grazing fee; data/raw/params/parameters.csv.", fontsize=6)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIGS / "tornado_npv.png", dpi=200)
    plt.close(fig)

    # ---------------- hypothesis rows (mechanical and fire cost sets)
    hyp = []
    nreg = P.sdsu_region.nunique()
    for sn in MAIN_SETS:
        tag = "mechanical (314)" if sn == "mechanical" else "exploratory: prescribed fire (338; heavy uses 314)"
        for eq in (False, True):
            mm = MC[(MC.cost_set == sn) & (MC.infestation == "medium") & (MC.eqip == eq)]
            hyp.append(dict(hypothesis="H-B1", variant=f"{tag}, medium infestation, {'with' if eq else 'without'} EQIP",
                            test="Monte Carlo: reject H0 (NPV ≤ 0) if P(NPV ≤ 0) < 0.05; medium infestation, per region",
                            n=N_DRAWS, statistic=f"P(NPV>0) {mm.p_npv_gt0.min():.3f}–{mm.p_npv_gt0.max():.3f} across {nreg} regions",
                            p_value=np.nan, effect=f"median NPV ${mm.p50.min():,.0f} to ${mm.p50.max():,.0f} per acre",
                            ci_95=f"5th–95th pct ${mm.p05.min():,.0f} to ${mm.p95.max():,.0f}",
                            decision=(f"Reject H0 in {int(mm.reject_HB1.sum())} of {nreg} regions" if mm.reject_HB1.sum() else ("Fail to reject H0 in every region (all draws NPV ≤ 0)" if mm.p_npv_gt0.max() == 0 else "Fail to reject H0 in every region (not evidence of no effect)")), reason=""))
        for eq in (False, True):
            dd = DF[(DF.cost_set == sn) & (DF.eqip == eq)]
            hyp.append(dict(hypothesis="H-B2", variant=f"{tag}, {'with' if eq else 'without'} EQIP",
                            test="Monte Carlo: per-acre NPV at low minus at heavy infestation (two different acres, not a timing model); reject H0 if P(diff ≤ 0) < 0.05, per region",
                            n=N_DRAWS, statistic=f"P(diff>0) {dd.p_diff_gt0.min():.3f}–{dd.p_diff_gt0.max():.3f}",
                            p_value=np.nan, effect=f"mean diff ${dd.mean_diff_low_minus_heavy.min():,.0f} to ${dd.mean_diff_low_minus_heavy.max():,.0f} per acre",
                            ci_95=f"5th–95th pct ${dd.p05.min():,.0f} to ${dd.p95.max():,.0f}",
                            decision=(f"Reject H0 in {int(dd.reject_HB2.sum())} of {nreg} regions" if dd.reject_HB2.sum() else "Fail to reject H0 in every region (not evidence of no effect)"), reason=""))
        c20 = D[(D.cost_set == sn) & (D.horizon == H_MAIN)].pivot_table(index=["sdsu_region", "infestation"], columns="eqip",
                                                                         values="npv_usd_per_ac")
        flips = c20[(c20[False] < 0) & (c20[True] > 0)]
        fl = FL[FL.cost_set == sn].set_index(["sdsu_region", "infestation"]).p_flip
        notes = []
        for (rgn, lev), row in flips.iterrows():
            be = D[(D.cost_set == sn) & (D.horizon == H_MAIN) & (D.sdsu_region == rgn) & (D.infestation == lev) & D.eqip].break_even_year.iloc[0]
            notes.append(f"{rgn}/{lev}: NPV ${row[False]:,.2f} → ${row[True]:,.2f} per acre with EQIP, break-even year {be:.0f}, "
                         f"Monte Carlo flip probability {fl[(rgn, lev)]:.3f}")
        knife = len(flips) > 0 and flips[True].max() < 5
        if len(flips):
            pmax = max(fl[i] for i in flips.index)
            dec = "Reject H0 at central values"
            if knife:
                dec += " — knife-edge (flip within rounding)"
            if pmax < 0.95:
                dec += f"; not robust (Monte Carlo flip probability ≤ {pmax:.2f})"
        else:
            dec = "Fail to reject H0 (not evidence of no effect)"
        hyp.append(dict(hypothesis="H-B3", variant=tag, test="central values: NPV < 0 without EQIP and > 0 with EQIP",
                        n=len(c20), statistic=f"{len(flips)} of {len(c20)} region × infestation scenarios flip", p_value=np.nan,
                        effect=f"Monte Carlo flip probability {fl.min():.3f}–{fl.max():.3f} across scenarios", ci_95="",
                        decision=dec, reason="; ".join(notes)))
    pd.DataFrame(hyp).to_csv(TABLES / "hyp_partB.csv", index=False)
    print(D[(D.horizon == H_MAIN) & D.cost_set.isin(MAIN_SETS)].pivot_table(index="sdsu_region", columns=["cost_set", "infestation", "eqip"],
                                                                             values="npv_usd_per_ac").round(0).T.to_string())
    print(pd.DataFrame(hyp)[["hypothesis", "variant", "statistic", "decision"]].to_string(index=False))
    print(f"Gregory mechanical medium no-EQIP NPV (script) = {float(npv_g):.4f}")
    print("OK partB_budget")


if __name__ == "__main__":
    main()
