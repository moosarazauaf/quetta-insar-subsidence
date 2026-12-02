"""Publication-style figures from outputs/ (run analyse.py short, analyse.py all and grace_trend.py first)."""
import csv
import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import LightSource, TwoSlopeNorm  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

import analyse  # noqa: E402
import common  # noqa: E402
import insar_lib as L  # noqa: E402

OUT = os.path.join(common.ROOT, "outputs")
FIG = os.path.join(common.ROOT, "figures")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.linewidth": 0.6,
                     "savefig.dpi": 300, "savefig.bbox": "tight"})
NETS = {"short": "pairs of at most 24 days", "all": "short plus near-annual pairs"}
# label offset (deg lon, deg lat) and alignment per station: QTIT/QTAG and SBKW/JHAK sit close together
LABEL = {"QTIT": (-0.007, -0.010, "right"), "QTAG": (0.007, 0.003, "left"), "JHAK": (0.007, 0.003, "left"),
         "SBKW": (-0.007, 0.004, "right"), "KHAL": (0.007, 0.0, "left")}
HALO = [patheffects.withStroke(linewidth=2, foreground="white")]


def stations(ax):
    for name, lat, lon, *_ in L.GPS:
        dx, dy, ha = LABEL[name]
        ax.plot(lon, lat, "^", ms=6, mfc="yellow", mec="k", mew=0.6, zorder=5)
        ax.text(lon + dx, lat + dy, name, fontsize=6.5, weight="bold", ha=ha, va="center", path_effects=HALO, zorder=6)


ROAD_STYLE = {"motorway": 1.4, "trunk": 1.2, "primary": 0.9, "secondary": 0.6}


def map_axes(ax, g, title):
    lat0 = float(np.mean(g["lat"]))
    ax.set_aspect(1.0 / np.cos(np.radians(lat0)))
    ax.set_xlim(g["lon"][0], g["lon"][-1])
    ax.set_ylim(g["lat"][-1], g["lat"][0])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}°E"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.2f}°N"))
    ax.set_xticks(np.arange(66.85, 67.30, 0.1))
    ax.set_yticks(np.arange(30.10, 30.35, 0.05))
    ax.grid(color="0.35", lw=0.3, ls=":")  # graticule
    ax.tick_params(labelsize=7)
    ax.set_title(title, fontsize=9, loc="left")
    # scale bar, 5 km
    km = 5.0
    dlon = km / (111.32 * np.cos(np.radians(lat0)))
    x0 = g["lon"][0] + 0.02
    y0 = g["lat"][-1] + 0.015
    ax.plot([x0, x0 + dlon], [y0, y0], color="k", lw=2.5, solid_capstyle="butt")
    ax.plot([x0, x0 + dlon / 2], [y0, y0], color="w", lw=1.2, solid_capstyle="butt")
    ax.text(x0 + dlon / 2, y0 + 0.007, f"{km:.0f} km", ha="center", fontsize=7)
    # north arrow
    xa, ya = g["lon"][-1] - 0.03, g["lat"][0] - 0.06
    ax.annotate("", xy=(xa, ya + 0.035), xytext=(xa, ya),
                arrowprops=dict(arrowstyle="-|>", color="k", lw=1.0))
    ax.text(xa, ya + 0.04, "N", ha="center", va="bottom", fontsize=9, weight="bold")


def hillshade(ax, g):
    hgt = np.where(np.isfinite(g["hgt"]), g["hgt"], np.nanmin(g["hgt"]))
    hs = LightSource(azdeg=315, altdeg=40).hillshade(hgt, vert_exag=0.05, dx=100, dy=100)
    ext = [g["lon"][0], g["lon"][-1], g["lat"][-1], g["lat"][0]]
    ax.imshow(hs, cmap="gray", extent=ext, vmin=0, vmax=1.2, interpolation="bilinear")
    return ext


def draw_roads(ax, ways):
    for hw, xy in ways:
        if hw in ROAD_STYLE:
            ax.plot(xy[:, 0], xy[:, 1], color="k", lw=ROAD_STYLE[hw] * 0.6, alpha=0.7)


def fig_vertical(gs, rs, ways):
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.2), layout="constrained")
    norm = TwoSlopeNorm(vmin=-200, vcenter=0, vmax=20)
    for ax, net in zip(axs, NETS):
        g, res = gs[net], rs[net]
        ext = hillshade(ax, g)
        im = ax.imshow(g["vu"], cmap="RdBu", norm=norm, extent=ext, alpha=0.85, interpolation="nearest")
        ax.contour(g["lon"], g["lat"], g["ref"].astype(float), levels=[0.5], colors="#1b7837", linewidths=0.4)
        draw_roads(ax, ways)
        stations(ax)
        c = g["centre"]
        ax.plot(c[1], c[0], "o", ms=13, mfc="none", mec="k", mew=1.4, zorder=4)
        p = res["common_period"]
        map_axes(ax, g, f"Vertical velocity, {NETS[net]}\n{p[0]} to {p[1]}")
    cb = fig.colorbar(im, ax=axs, shrink=0.85, ticks=[-200, -150, -100, -50, 0, 20])
    cb.set_label("vertical velocity (mm/yr, negative = sinking)")
    fig.supxlabel("Same data, two interferogram networks. Triangles: GPS stations (Kakar et al. 2020). Ring: fastest point. Grey: no "
                "valid data. Green outline: reference pixels (bedrock foothills, 1900 to 2300 m). Lines: OSM main roads.",
                  fontsize=6.5)
    fig.savefig(os.path.join(FIG, "fig1_vertical_velocity_map.png"))
    plt.close(fig)


def fig_los(g, res, ways):
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.9), layout="constrained")
    norm = TwoSlopeNorm(vmin=-130, vcenter=0, vmax=20)
    for ax, key, name in [(axs[0], "va", f"LOS {common.FRAMES[0]} (ascending)"),
                          (axs[1], "vd_on_a", f"LOS {common.FRAMES[1]} (descending)")]:
        ext = hillshade(ax, g)
        im = ax.imshow(g[key], cmap="RdBu", norm=norm, extent=ext, alpha=0.85, interpolation="nearest")
        draw_roads(ax, ways)
        map_axes(ax, g, name)
    cb = fig.colorbar(im, ax=axs, shrink=0.85)
    cb.set_label("LOS velocity (mm/yr, negative = away from satellite)")
    fig.suptitle(f"Line-of-sight velocity, {NETS['short']}", fontsize=9)
    fig.savefig(os.path.join(FIG, "fig2_los_velocity_asc_desc.png"))
    plt.close(fig)


def fig_ts(rs):
    fig, axs = plt.subplots(1, 2, figsize=(11, 3.2), sharey=True)
    for ax, net in zip(axs, NETS):
        rows = list(csv.DictReader(open(os.path.join(OUT, f"centre_timeseries_{net}.csv"))))
        for fr, col in zip(common.FRAMES, ["#2166ac", "#b2182b"]):
            r = [x for x in rows if x["frame"] == fr]
            t = [datetime.strptime(x["date"], "%Y-%m-%d") for x in r]
            ax.plot(t, [float(x["vertical_equiv_mm"]) / 10 for x in r], ".", ms=3, color=col, label=f"{fr} (LOS / up component)")
        c = rs[net]["vertical"]["peak_location"]
        ax.set_title(f"{NETS[net]}: fastest point ({c[0]:.3f} N, {c[1]:.3f} E), 3 x 3 mean", fontsize=8, loc="left")
        ax.grid(lw=0.3)
    axs[0].set_ylabel("vertical displacement (cm)")
    axs[0].legend(fontsize=7, frameon=False)
    fig.savefig(os.path.join(FIG, "fig3_centre_timeseries.png"))
    plt.close(fig)


def fig_grace():
    rows = list(csv.DictReader(open(os.path.join(OUT, "grace_gws_monthly.csv"))))
    tr = json.load(open(os.path.join(OUT, "grace_trends.json")))
    t = [datetime.strptime(r["date"], "%Y-%m-%d") for r in rows]
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.plot(t, [float(r["tws_anom_cm"]) for r in rows], color="0.6", lw=0.8, label="TWS anomaly (JPL mascon CRI)")
    ax.plot(t, [float(r["gws_anom_cm"]) for r in rows], color="#2166ac", lw=1.0,
            label="groundwater = TWS minus GLDAS soil, snow, canopy")
    g1, g2 = tr["gws_anom_cm"]["2002_2024"], tr["gws_anom_cm"]["2019_2024"]
    ax.set_title(f"GRACE/GRACE-FO, 1° box around Quetta. GWS trend {g1['trend_cm_yr']} ± {g1['se_cm_yr']} cm/yr "
                 f"(2002-2024), {g2['trend_cm_yr']} ± {g2['se_cm_yr']} (2019-2024)", fontsize=7.5, loc="left")
    ax.set_ylabel("equivalent water height (cm)")
    ax.axvspan(datetime(2019, 1, 1), datetime(2025, 12, 31), color="#fdb863", alpha=0.25, lw=0,
               label="InSAR period")
    ax.grid(lw=0.3)
    ax.legend(fontsize=7, frameon=False, loc="lower left")
    fig.savefig(os.path.join(FIG, "fig4_grace_groundwater.png"))
    plt.close(fig)


def fig_gps(rs):
    rows = {n: rs[n]["gps"] for n in NETS}
    names = [r["station"] for r in rows["short"]]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(6.6, 3.3))
    ax.bar(x - 0.27, [r["gps_rate_mm_yr"] for r in rows["short"]], 0.27, color="0.6", label="GPS, to Jan 2016 (Kakar et al. 2020)")
    for k, (net, col) in enumerate(zip(NETS, ["#2166ac", "#92c5de"])):
        p = rs[net]["common_period"]
        ax.bar(x + k * 0.27, [r["insar_vertical_mm_yr"] for r in rows[net]], 0.27, color=col,
               label=f"InSAR, {NETS[net]}, {p[0][:4]} to {p[1][:4]}")
    ax.plot([0], [-166], "kD", ms=5, label="QTIT continuous GNSS, 2016 to 2022 (Kakar et al. 2024)")
    ax.set_xticks(x, names)
    ax.set_ylabel("vertical velocity (mm/yr)")
    ax.axhline(0, color="k", lw=0.5)
    ax.grid(axis="y", lw=0.3)
    ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
    fig.savefig(os.path.join(FIG, "fig5_gps_comparison.png"))
    plt.close(fig)


def fig_exposure(rs):
    fig, axs = plt.subplots(1, 2, figsize=(9.0, 3.0), layout="constrained")
    cls = ["> 5 cm/yr", "> 10 cm/yr"]
    for k, (net, col) in enumerate(zip(NETS, ["#2166ac", "#92c5de"])):
        e = rs[net]["exposure"]
        axs[0].bar(np.arange(2) + (k - 0.5) * 0.4, [e["buildings_lt50"], e["buildings_lt100"]], 0.4, color=col, label=NETS[net])
        main_roads = ["trunk", "primary", "secondary", "tertiary"]
        axs[1].bar(np.arange(4) + (k - 0.5) * 0.4, [e["roads"][r]["lt50_km"] for r in main_roads], 0.4, color=col)
    axs[0].set_xticks(range(2), cls)
    axs[0].set_title("Buildings sinking faster than (Open Buildings v3)", fontsize=8, loc="left")
    axs[0].legend(fontsize=6.5, frameon=False)
    axs[1].set_xticks(range(4), main_roads)
    axs[1].set_title("OSM roads sinking > 5 cm/yr (km)", fontsize=8, loc="left")
    for ax in axs:
        ax.grid(axis="y", lw=0.3)
    fig.savefig(os.path.join(FIG, "fig6_exposure.png"))
    plt.close(fig)


def fig_height(gs):
    """Velocity against elevation: stable bedrock should sit at zero whatever its height."""
    fig, ax = plt.subplots(figsize=(5.6, 3.3))
    bins = np.arange(1500, 3300, 100)
    for net, col in zip(NETS, ["#2166ac", "#92c5de"]):
        g = gs[net]
        ok = np.isfinite(g["vu"]) & np.isfinite(g["hgt"])
        k = np.digitize(g["hgt"][ok], bins)
        med = [np.median(g["vu"][ok][k == i]) if (k == i).sum() > 200 else np.nan for i in range(1, len(bins))]
        ax.plot(bins[:-1] + 50, med, "o-", color=col, ms=3, label=NETS[net])
    ax.axvspan(*L.REF_HGT, color="#1b7837", alpha=0.12, lw=0, label="reference band")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("elevation (m)")
    ax.set_ylabel("median vertical velocity (mm/yr)")
    ax.legend(fontsize=7, frameon=False)
    ax.grid(lw=0.3)
    fig.savefig(os.path.join(FIG, "fig7_velocity_vs_elevation.png"))
    plt.close(fig)


def main():
    gs = {n: dict(np.load(os.path.join(OUT, f"velocity_grids_{n}.npz"))) for n in NETS}
    rs = {n: json.load(open(os.path.join(OUT, f"results_{n}.json"))) for n in NETS}
    ways = analyse.roads()
    fig_vertical(gs, rs, ways)
    fig_los(gs["short"], rs["short"], ways)
    fig_ts(rs)
    fig_grace()
    fig_gps(rs)
    fig_exposure(rs)
    fig_height(gs)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
