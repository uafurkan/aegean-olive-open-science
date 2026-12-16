#!/usr/bin/env python3
"""
Analyze 20-year (2006-2025) ECMWF ERA5-Land hourly climate reanalysis for
five Aegean olive-growing corridors across two peer-reviewed biosecurity axes:

1. Bactrocera oleae (Olive Fruit Fly) Thermal Phenology & Summer Heat Stress
   - Lower developmental threshold (T_b): 8.99 degC (Crovetti et al., 1982)
   - Upper developmental threshold (T_u): 30.0 degC (Crovetti et al., 1982; Gutierrez & Ponti, 2009)
   - Egg-to-adult thermal constant (K): 379.02 Degree-Days (DD)
   - Computes BOTH horizontal-cutoff hourly DD (development plateaus at T_u) and
     strict vertical-cutoff hourly DD sensitivity (development ceases when T > 30 degC),
     plus summer heat-stress exposure (hours > 30 degC and > 35 degC).

2. Xylella fastidiosa Winter Cold-Curing & Bioclimatic Suitability Proxy
   - WorldClim bio06: Mean daily minimum temperature of the coldest month (degC)
   - WorldClim bio11: Mean temperature of the coldest quarter (degC)
   - Compared against published EFSA PLH / Godefroid et al. (2019) lower cold limits:
       * subsp. pauca (olive OQDS strain): bio06 approx +3.0 degC
       * subsp. fastidiosa: bio06 approx -3.1 degC
       * subsp. multiplex: bio06 approx -15.9 degC

Disclaimer: Outputs reflect theoretical climatic potential and require local
field-trap calibration and host phenology validation before agronomic use.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
PROC_DIR = BASE_DIR / "data" / "processed"
PROC_DIR.mkdir(parents=True, exist_ok=True)

# Peer-reviewed biological parameters
TB_BOLEAE = 8.99          # degC, Crovetti et al. (1982)
TU_BOLEAE = 30.00         # degC, Crovetti et al. (1982); Gutierrez & Ponti (2009)
K_GEN_BOLEAE = 379.02     # Degree-days egg-to-adult (Crovetti et al., 1982)

# EFSA / Godefroid et al. (2019) indicative bio06 cold limits (degC)
XYLELLA_BIO06_THRESHOLDS = {
    "pauca": 3.0,
    "fastidiosa": -3.1,
    "multiplex": -15.9,
}


def linear_slope_per_decade(years: np.ndarray, values: np.ndarray) -> tuple[float, float]:
    """Return OLS slope per decade and R^2 (pure numpy)."""
    x = years.astype(float)
    y = values.astype(float)
    mask = ~np.isnan(y)
    x, y = x[mask], y[mask]
    if len(x) < 3:
        return float("nan"), float("nan")
    slope, intercept = np.polyfit(x, y, 1)
    y_hat = slope * x + intercept
    ss_res = np.sum((y - y_hat) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    return float(slope * 10.0), float(r2)


def load_hourly_df(raw_file: Path) -> tuple[pd.DataFrame, dict]:
    payload = json.loads(raw_file.read_text(encoding="utf-8"))
    prov = payload["_provenance"]
    h = payload["hourly"]
    df = pd.DataFrame(
        {
            "time": pd.to_datetime(h["time"], utc=True),
            "temp_c": pd.to_numeric(h["temperature_2m"], errors="coerce"),
            "rh_pct": pd.to_numeric(h["relative_humidity_2m"], errors="coerce"),
            "precip_mm": pd.to_numeric(h["precipitation"], errors="coerce"),
        }
    )
    df = df.set_index("time").sort_index()
    return df, prov


def analyze_corridor(raw_file: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    df, prov = load_hourly_df(raw_file)
    cid = prov["corridor_id"]
    cname = prov["corridor_name"]

    t = df["temp_c"]
    # 1. Horizontal-cutoff hourly DD: plateau at TU_BOLEAE
    dd_horiz = np.where(t > TB_BOLEAE, (np.minimum(t, TU_BOLEAE) - TB_BOLEAE) / 24.0, 0.0)
    # 2. Strict vertical-cutoff hourly DD sensitivity: zero accumulation when T > TU_BOLEAE
    dd_vert = np.where((t > TB_BOLEAE) & (t <= TU_BOLEAE), (t - TB_BOLEAE) / 24.0, 0.0)

    df["dd_horiz"] = np.where(t.isna(), np.nan, dd_horiz)
    df["dd_vert"] = np.where(t.isna(), np.nan, dd_vert)
    df["heat_gt30"] = (t > 30.0).astype(float)
    df["heat_gt35"] = (t > 35.0).astype(float)
    df["frost_le0"] = (t <= 0.0).astype(float)
    df["cold_le3"] = (t <= 3.0).astype(float)

    # Daily aggregation (UTC calendar days)
    daily = df.resample("1D").agg(
        t_min=("temp_c", "min"),
        t_mean=("temp_c", "mean"),
        t_max=("temp_c", "max"),
        rh_mean=("rh_pct", "mean"),
        precip_mm=("precip_mm", "sum"),
        dd_horiz=("dd_horiz", "sum"),
        dd_vert=("dd_vert", "sum"),
        hours_gt30=("heat_gt30", "sum"),
        hours_gt35=("heat_gt35", "sum"),
        hours_le0=("frost_le0", "sum"),
        hours_le3=("cold_le3", "sum"),
        n_obs=("temp_c", "count"),
    )
    daily["year"] = daily.index.year
    daily["month"] = daily.index.month
    daily["doy"] = daily.index.dayofyear

    # Monthly stats (needed for WorldClim bio06 & bio11)
    monthly = daily.groupby(["year", "month"]).agg(
        t_min_mean=("t_min", "mean"),
        t_mean=("t_mean", "mean"),
        t_max_mean=("t_max", "mean"),
        abs_t_min=("t_min", "min"),
        precip_mm=("precip_mm", "sum"),
        dd_horiz=("dd_horiz", "sum"),
        dd_vert=("dd_vert", "sum"),
        hours_gt30=("hours_gt30", "sum"),
        hours_gt35=("hours_gt35", "sum"),
    ).reset_index()
    monthly["corridor_id"] = cid
    monthly["corridor_name"] = cname

    annual_rows = []
    for yr, grp in daily.groupby("year"):
        grp = grp.sort_index()
        cdd_horiz = grp["dd_horiz"].cumsum()
        cdd_vert = grp["dd_vert"].cumsum()

        # First generation completion from Jan 1 biofix
        hit_jan1 = grp.index[cdd_horiz >= K_GEN_BOLEAE]
        gen1_doy_jan1 = int(hit_jan1[0].dayofyear) if len(hit_jan1) else np.nan

        # Spring biofix sensitivity (March 1, typical late-winter emergence onset)
        mar_grp = grp[grp["month"] >= 3]
        cdd_mar = mar_grp["dd_horiz"].cumsum()
        hit_mar1 = mar_grp.index[cdd_mar >= K_GEN_BOLEAE]
        gen1_doy_mar1 = int(hit_mar1[0].dayofyear) if len(hit_mar1) else np.nan

        # WorldClim bio06 for year: min of monthly mean daily Tmin
        m_yr = monthly[monthly["year"] == yr].sort_values("month")
        bio06_yr = float(m_yr["t_min_mean"].min())
        # Coldest 3 consecutive months within calendar year (DJF approximated via cyclic 12-mo mean)
        t_means = m_yr["t_mean"].to_numpy()
        if len(t_means) == 12:
            # 3-month cyclic rolling mean for bio11
            q_means = [np.mean([t_means[i % 12], t_means[(i + 1) % 12], t_means[(i + 2) % 12]]) for i in range(12)]
            bio11_yr = float(np.min(q_means))
        else:
            bio11_yr = float("nan")

        annual_dd_h = float(grp["dd_horiz"].sum())
        annual_dd_v = float(grp["dd_vert"].sum())

        annual_rows.append(
            {
                "corridor_id": cid,
                "corridor_name": cname,
                "year": int(yr),
                "mean_temp_c": round(float(grp["t_mean"].mean()), 3),
                "abs_min_temp_c": round(float(grp["t_min"].min()), 2),
                "abs_max_temp_c": round(float(grp["t_max"].max()), 2),
                "annual_precip_mm": round(float(grp["precip_mm"].sum()), 1),
                "annual_dd_horiz": round(annual_dd_h, 2),
                "annual_dd_vert": round(annual_dd_v, 2),
                "potential_generations_horiz": round(annual_dd_h / K_GEN_BOLEAE, 2),
                "potential_generations_vert": round(annual_dd_v / K_GEN_BOLEAE, 2),
                "gen1_doy_jan1": gen1_doy_jan1,
                "gen1_doy_mar1": gen1_doy_mar1,
                "summer_hours_gt30": int(grp["hours_gt30"].sum()),
                "summer_hours_gt35": int(grp["hours_gt35"].sum()),
                "winter_hours_le0": int(grp["hours_le0"].sum()),
                "winter_hours_le3": int(grp["hours_le3"].sum()),
                "bio06_coldest_month_tmin_c": round(bio06_yr, 2),
                "bio11_coldest_quarter_tmean_c": round(bio11_yr, 2),
                "pauca_bio06_above_3c": bool(bio06_yr >= XYLELLA_BIO06_THRESHOLDS["pauca"]),
            }
        )

    annual_df = pd.DataFrame(annual_rows)

    # Climatological 20-year bio06 & bio11 (WorldClim standard: average by calendar month across 2006-2025)
    clim_month = monthly.groupby("month").agg(
        t_min_mean=("t_min_mean", "mean"),
        t_mean=("t_mean", "mean"),
        t_max_mean=("t_max_mean", "mean"),
        precip_mm=("precip_mm", "mean"),
        dd_horiz=("dd_horiz", "mean"),
        hours_gt30=("hours_gt30", "mean"),
    ).reset_index()
    clim_bio06 = float(clim_month["t_min_mean"].min())
    coldest_month_num = int(clim_month.loc[clim_month["t_min_mean"].idxmin(), "month"])
    cm_tmean = clim_month["t_mean"].to_numpy()
    clim_bio11 = float(min(np.mean([cm_tmean[i % 12], cm_tmean[(i + 1) % 12], cm_tmean[(i + 2) % 12]]) for i in range(12)))

    years_arr = annual_df["year"].to_numpy()
    dd_slope, dd_r2 = linear_slope_per_decade(years_arr, annual_df["annual_dd_horiz"].to_numpy())
    tmean_slope, tmean_r2 = linear_slope_per_decade(years_arr, annual_df["mean_temp_c"].to_numpy())
    heat35_slope, heat35_r2 = linear_slope_per_decade(years_arr, annual_df["summer_hours_gt35"].to_numpy())
    gen1_slope, gen1_r2 = linear_slope_per_decade(years_arr, annual_df["gen1_doy_mar1"].to_numpy())

    # 20-year daily climatology envelope (p10, median, p90 of cumulative DD by day-of-year)
    daily_env = daily.copy()
    daily_env["cdd_horiz_jan1"] = daily_env.groupby("year")["dd_horiz"].cumsum()
    daily_env["cdd_vert_jan1"] = daily_env.groupby("year")["dd_vert"].cumsum()
    env_rows = []
    for doy_val, grp_d in daily_env[daily_env["doy"] <= 365].groupby("doy"):
        env_rows.append(
            {
                "corridor_id": cid,
                "doy": int(doy_val),
                "cdd_horiz_p10": round(float(np.percentile(grp_d["cdd_horiz_jan1"], 10)), 2),
                "cdd_horiz_p50": round(float(np.percentile(grp_d["cdd_horiz_jan1"], 50)), 2),
                "cdd_horiz_p90": round(float(np.percentile(grp_d["cdd_horiz_jan1"], 90)), 2),
                "cdd_vert_p10": round(float(np.percentile(grp_d["cdd_vert_jan1"], 10)), 2),
                "cdd_vert_p50": round(float(np.percentile(grp_d["cdd_vert_jan1"], 50)), 2),
                "cdd_vert_p90": round(float(np.percentile(grp_d["cdd_vert_jan1"], 90)), 2),
            }
        )
    env_df = pd.DataFrame(env_rows)

    # Decadal shift metrics (2006-2015 vs 2016-2025) & bio06 IQR
    d1 = annual_df[annual_df["year"] <= 2015]
    d2 = annual_df[annual_df["year"] >= 2016]
    bio06_p25 = float(np.percentile(annual_df["bio06_coldest_month_tmin_c"], 25))
    bio06_p75 = float(np.percentile(annual_df["bio06_coldest_month_tmin_c"], 75))

    # 2025 daily phenology curve for detailed visualization
    d2025 = daily[daily["year"] == 2025].copy().reset_index()
    d2025["corridor_id"] = cid
    d2025["corridor_name"] = cname
    d2025["cdd_horiz_jan1"] = d2025["dd_horiz"].cumsum()
    d2025["cdd_vert_jan1"] = d2025["dd_vert"].cumsum()
    d2025["date"] = d2025["time"].dt.strftime("%Y-%m-%d")
    d2025 = d2025[
        [
            "corridor_id",
            "corridor_name",
            "date",
            "doy",
            "t_min",
            "t_mean",
            "t_max",
            "dd_horiz",
            "cdd_horiz_jan1",
            "cdd_vert_jan1",
            "hours_gt30",
            "hours_gt35",
        ]
    ]

    summary = {
        "corridor_id": cid,
        "corridor_name": cname,
        "grid_lat": prov["grid_latitude"],
        "grid_lon": prov["grid_longitude"],
        "grid_elev_m": prov["grid_elevation_m"],
        "years_covered": f"{int(annual_df['year'].min())}-{int(annual_df['year'].max())}",
        "mean_annual_temp_c": round(float(annual_df["mean_temp_c"].mean()), 2),
        "temp_trend_c_per_decade": round(tmean_slope, 3),
        "mean_annual_dd_horiz": round(float(annual_df["annual_dd_horiz"].mean()), 1),
        "mean_annual_dd_vert": round(float(annual_df["annual_dd_vert"].mean()), 1),
        "dd_trend_per_decade": round(dd_slope, 1),
        "dd_trend_r2": round(dd_r2, 3),
        "mean_potential_gens_horiz": round(float(annual_df["potential_generations_horiz"].mean()), 2),
        "mean_potential_gens_vert": round(float(annual_df["potential_generations_vert"].mean()), 2),
        "mean_gen1_doy_mar1": round(float(annual_df["gen1_doy_mar1"].mean()), 1),
        "gen1_mar1_trend_days_per_decade": round(gen1_slope, 2),
        "mean_summer_hours_gt30": round(float(annual_df["summer_hours_gt30"].mean()), 1),
        "mean_summer_hours_gt35": round(float(annual_df["summer_hours_gt35"].mean()), 1),
        "heat35_trend_hours_per_decade": round(heat35_slope, 1),
        "clim_bio06_c": round(clim_bio06, 2),
        "bio06_p25_c": round(bio06_p25, 2),
        "bio06_p75_c": round(bio06_p75, 2),
        "bio06_dec1_2006_2015_c": round(float(d1["bio06_coldest_month_tmin_c"].mean()), 2),
        "bio06_dec2_2016_2025_c": round(float(d2["bio06_coldest_month_tmin_c"].mean()), 2),
        "dd_dec1_2006_2015": round(float(d1["annual_dd_horiz"].mean()), 1),
        "dd_dec2_2016_2025": round(float(d2["annual_dd_horiz"].mean()), 1),
        "coldest_month_num": coldest_month_num,
        "clim_bio11_c": round(clim_bio11, 2),
        "pct_years_pauca_bio06_ge_3c": round(100.0 * float(annual_df["pauca_bio06_above_3c"].mean()), 1),
        "mean_winter_frost_hours_le0": round(float(annual_df["winter_hours_le0"].mean()), 1),
        "xylella_pauca_proxy_tier": (
            "HIGH (bio06 >= 3.0°C)"
            if clim_bio06 >= 3.0
            else "BORDERLINE (0–3.0°C)"
            if clim_bio06 >= 0.0
            else "LOWER (<0°C)"
        ),
        "xylella_multiplex_proxy_tier": "SUITABLE (bio06 >> -15.9°C)",
        "xylella_fastidiosa_proxy_tier": "SUITABLE (bio06 >> -3.1°C)",
    }

    return annual_df, monthly, d2025, env_df, summary


def write_sha256_manifest(directory: Path) -> None:
    lines = []
    for p in sorted(directory.glob("*")):
        if p.is_file() and p.name != "SHA256_MANIFEST.txt":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            lines.append(f"{h}  {p.name}")
    (directory / "SHA256_MANIFEST.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    prov_manifest = json.loads((RAW_DIR / "provenance_manifest.json").read_text(encoding="utf-8"))
    all_annual, all_monthly, all_2025, all_env, summaries = [], [], [], [], []

    for item in prov_manifest["corridors"]:
        raw_path = RAW_DIR / item["file"]
        ann, mon, d25, env, summ = analyze_corridor(raw_path)
        all_annual.append(ann)
        all_monthly.append(mon)
        all_2025.append(d25)
        all_env.append(env)
        summaries.append(summ)

    annual_df = pd.concat(all_annual, ignore_index=True)
    monthly_df = pd.concat(all_monthly, ignore_index=True)
    d2025_df = pd.concat(all_2025, ignore_index=True)
    env_df = pd.concat(all_env, ignore_index=True)
    summary_df = pd.DataFrame(summaries)

    annual_df.to_csv(PROC_DIR / "aegean_bactrocera_xylella_annual_2006_2025.csv", index=False)
    monthly_df.to_csv(PROC_DIR / "aegean_monthly_thermal_profile_2006_2025.csv", index=False)
    d2025_df.to_csv(PROC_DIR / "aegean_daily_phenology_2025.csv", index=False)
    env_df.to_csv(PROC_DIR / "aegean_daily_climatology_envelope.csv", index=False)
    summary_df.to_csv(PROC_DIR / "aegean_corridor_climatology_summary.csv", index=False)
    (PROC_DIR / "aegean_corridor_climatology_summary.json").write_text(
        json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    write_sha256_manifest(PROC_DIR)

    print("=== AEGEAN 20-YEAR (2006-2025) CLIMATOLOGY & BIOSECURITY SUMMARY ===")
    cols = [
        "corridor_id",
        "mean_annual_temp_c",
        "temp_trend_c_per_decade",
        "mean_annual_dd_horiz",
        "mean_potential_gens_horiz",
        "mean_potential_gens_vert",
        "mean_summer_hours_gt35",
        "clim_bio06_c",
        "pct_years_pauca_bio06_ge_3c",
        "xylella_pauca_proxy_tier",
    ]
    print(summary_df[cols].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
