"""Publication figures from outputs/ (run analyse.py short, analyse.py all and grace_trend.py first).

Style: figstyle.py (journal widths, one font, colour-blind-safe colours, panel letters).
"""
import csv
import json
import os
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.colors import LightSource, TwoSlopeNorm  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

import analyse  # noqa: E402
import common  # noqa: E402
import figstyle  # noqa: E402
import insar_lib as L  # noqa: E402
from figstyle import C, DOUBLE, SINGLE  # noqa: E402

figstyle.apply()
OUT = os.path.join(common.ROOT, "outputs")
FIG = os.path.join(common.ROOT, "figures")
NETS = {"short": "pairs of at most 24 days", "all": "short plus near-annual pairs"}
NET_COL = {"short": C["blue"], "all": C["sky"]}
FRAME_COL = dict(zip(common.FRAMES, [C["blue"], C["vermilion"]]))
REF_COL = "#1B7837"
# label offset (deg lon, deg lat) and alignment per station: QTIT/QTAG and SBKW/JHAK sit close together
LABEL = {"QTIT": (-0.008, -0.011, "right"), "QTAG": (0.008, -0.006, "left"), "JHAK": (0.008, 0.0, "left"),
         "SBKW": (-0.008, 0.005, "right"), "KHAL": (0.008, 0.0, "left")}
HALO = [patheffects.withStroke(linewidth=1.6, foreground="white")]
ROAD_STYLE = {"motorway": 1.0, "trunk": 0.8, "primary": 0.6, "secondary": 0.4}


def stations(ax):
    for name, lat, lon, *_ in L.GPS:
        dx, dy, ha = LABEL[name]
        ax.plot(lon, lat, "^", ms=4.5, mfc=C["yellow"], mec="k", mew=0.5, zorder=5)
        ax.text(lon + dx, lat + dy, name, fontsize=5.5, weight="bold", ha=ha, va="center", path_effects=HALO, zorder=6)


def map_axes(ax, g, title):
    lat0 = float(np.mean(g["lat"]))
    ax.set_aspect(1.0 / np.cos(np.radians(lat0)))
    ax.set_xlim(g["lon"][0], g["lon"][-1])
    ax.set_ylim(g["lat"][-1], g["lat"][0])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}°E"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}°N"))
    ax.set_xticks([66.9, 67.0, 67.1, 67.2])
    ax.set_yticks([30.1, 30.2, 30.3])
    ax.tick_params(labelsize=6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(True)
    ax.set_title(title)
    km = 5.0  # scale bar
    dlon = km / (111.32 * np.cos(np.radians(lat0)))
    x0, y0 = g["lon"][0] + 0.02, g["lat"][-1] + 0.018
    ax.plot([x0, x0 + dlon], [y0, y0], color="k", lw=2.2, solid_capstyle="butt")
    ax.plot([x0, x0 + dlon / 2], [y0, y0], color="w", lw=1.0, solid_capstyle="butt")
    ax.text(x0 + dlon / 2, y0 + 0.008, "5 km", ha="center", fontsize=6, path_effects=HALO)
    xa, ya = g["lon"][-1] - 0.03, g["lat"][0] - 0.065  # north arrow
    ax.annotate("", xy=(xa, ya + 0.035), xytext=(xa, ya), arrowprops=dict(arrowstyle="-|>", color="k", lw=0.8))
    ax.text(xa, ya + 0.04, "N", ha="center", va="bottom", fontsize=7, weight="bold", path_effects=HALO)


def hillshade(ax, g):
    hgt = np.where(np.isfinite(g["hgt"]), g["hgt"], np.nanmin(g["hgt"]))
    hs = LightSource(azdeg=315, altdeg=40).hillshade(hgt, vert_exag=0.05, dx=100, dy=100)
    ext = [g["lon"][0], g["lon"][-1], g["lat"][-1], g["lat"][0]]
    ax.imshow(hs, cmap="gray", extent=ext, vmin=0, vmax=1.2, interpolation="bilinear")
    return ext


def draw_roads(ax, ways):
    for hw, xy in ways:
        if hw in ROAD_STYLE:
            ax.plot(xy[:, 0], xy[:, 1], color="k", lw=ROAD_STYLE[hw], alpha=0.7)


def map_key(fig, ref=True):
    h = [Line2D([], [], ls="none", marker="^", ms=5, mfc=C["yellow"], mec="k", mew=0.5, label="GPS station (Kakar et al. 2020)"),
         Line2D([], [], color="k", lw=0.6, label="OSM main road"), Patch(fc="0.55", label="no valid data")]
    if ref:
        h[1:1] = [Line2D([], [], ls="none", marker="o", ms=7, mfc="none", mec="k", mew=1.1, label="fastest point"),
                  Line2D([], [], color=REF_COL, lw=0.8, label="reference pixels (bedrock, 1900 to 2300 m)")]
    fig.legend(handles=h, loc="outside lower center", ncol=3)


def fig_vertical(gs, rs, ways):
    fig, axs = plt.subplots(1, 2, figsize=(DOUBLE, 2.8), layout="constrained")
    norm = TwoSlopeNorm(vmin=-200, vcenter=0, vmax=20)
    for ax, net in zip(axs, NETS):
        g, res = gs[net], rs[net]
        ext = hillshade(ax, g)
        im = ax.imshow(g["vu"], cmap="RdBu", norm=norm, extent=ext, alpha=0.85, interpolation="nearest")
        ax.contour(g["lon"], g["lat"], g["ref"].astype(float), levels=[0.5], colors=REF_COL, linewidths=0.35)
        draw_roads(ax, ways)
        stations(ax)
        c = g["centre"]
        ax.plot(c[1], c[0], "o", ms=9, mfc="none", mec="k", mew=1.1, zorder=4)
        p = res["common_period"]
        map_axes(ax, g, f"{NETS[net].capitalize()}\n{p[0]} to {p[1]}")
    figstyle.panel_labels(axs)
    cb = fig.colorbar(im, ax=axs, shrink=0.8, ticks=[-200, -150, -100, -50, 0, 20], pad=0.02)
    cb.set_label("Vertical velocity (mm/yr), negative = sinking")
    cb.ax.tick_params(labelsize=6.5)
    map_key(fig)
    fig.savefig(os.path.join(FIG, "fig1_vertical_velocity_map.png"))
    plt.close(fig)


def fig_los(g, ways):
    fig, axs = plt.subplots(1, 2, figsize=(DOUBLE, 2.45), layout="constrained")
    norm = TwoSlopeNorm(vmin=-130, vcenter=0, vmax=20)
    for ax, key, name in [(axs[0], "va", f"Ascending, {common.FRAMES[0]}"), (axs[1], "vd_on_a", f"Descending, {common.FRAMES[1]}")]:
        ext = hillshade(ax, g)
        im = ax.imshow(g[key], cmap="RdBu", norm=norm, extent=ext, alpha=0.85, interpolation="nearest")
        draw_roads(ax, ways)
        map_axes(ax, g, name)
    figstyle.panel_labels(axs)
    cb = fig.colorbar(im, ax=axs, shrink=0.8, pad=0.02)
    cb.set_label("Line-of-sight velocity (mm/yr),\nnegative = away from satellite")
    cb.ax.tick_params(labelsize=6.5)
    fig.savefig(os.path.join(FIG, "fig2_los_velocity_asc_desc.png"))
    plt.close(fig)


def fig_ts(rs):
    fig, axs = plt.subplots(1, 2, figsize=(DOUBLE, 2.6), sharey=True, layout="constrained")
    for ax, net in zip(axs, NETS):
        rows = list(csv.DictReader(open(os.path.join(OUT, f"centre_timeseries_{net}.csv"))))
        for fr in common.FRAMES:
            r = [x for x in rows if x["frame"] == fr]
            t = [datetime.strptime(x["date"], "%Y-%m-%d") for x in r]
            kind = "ascending" if "A_" in fr else "descending"
            ax.plot(t, [float(x["vertical_equiv_mm"]) / 10 for x in r], ".", ms=2.5, color=FRAME_COL[fr], label=f"{kind} track")
        c = rs[net]["vertical"]["peak_location"]
        ax.set_title(f"{NETS[net].capitalize()}\nfastest point, {c[0]:.3f}°N {c[1]:.3f}°E")
        ax.grid(lw=0.4)
    figstyle.panel_labels(axs)
    axs[0].set_ylabel("Vertical displacement (cm)")
    axs[0].legend(loc="lower left", markerscale=2.5)
    fig.savefig(os.path.join(FIG, "fig3_centre_timeseries.png"))
    plt.close(fig)


def fig_grace():
    rows = list(csv.DictReader(open(os.path.join(OUT, "grace_gws_monthly.csv"))))
    tr = json.load(open(os.path.join(OUT, "grace_trends.json")))
    t = [datetime.strptime(r["date"], "%Y-%m-%d") for r in rows]
    fig, ax = plt.subplots(figsize=(DOUBLE, 2.6), layout="constrained")
    ax.axvspan(datetime(2019, 1, 1), datetime(2025, 12, 31), color=C["orange"], alpha=0.15, lw=0, label="InSAR period")
    ax.plot(t, [float(r["tws_anom_cm"]) for r in rows], color=C["grey"], lw=0.7, label="Total water storage (JPL mascon CRI)")
    ax.plot(t, [float(r["gws_anom_cm"]) for r in rows], color=C["blue"], lw=0.9, label="Groundwater = total minus GLDAS soil, snow, canopy")
    g1, g2 = tr["gws_anom_cm"]["2002_2024"], tr["gws_anom_cm"]["2019_2024"]
    ax.set_title(f"GRACE/GRACE-FO, 1° box around Quetta. Groundwater trend {g1['trend_cm_yr']} ± {g1['se_cm_yr']} cm/yr "
                 f"(2002 to 2024), {g2['trend_cm_yr']} ± {g2['se_cm_yr']} cm/yr (2019 to 2024)")
    ax.set_ylabel("Equivalent water height (cm)")
    ax.grid(lw=0.4)
    fig.legend(loc="outside lower center", ncol=3)
    fig.savefig(os.path.join(FIG, "fig4_grace_groundwater.png"))
    plt.close(fig)


def fig_gps(rs):
    rows = {n: rs[n]["gps"] for n in NETS}
    names = [r["station"] for r in rows["short"]]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(5.0, 3.0), layout="constrained")
    ax.bar(x - 0.27, [r["gps_rate_mm_yr"] for r in rows["short"]], 0.27, color=C["light"], ec="0.4", lw=0.4,
           label="GPS, to Jan 2016 (Kakar et al. 2020)")
    for k, net in enumerate(NETS):
        p = rs[net]["common_period"]
        ax.bar(x + k * 0.27, [r["insar_vertical_mm_yr"] for r in rows[net]], 0.27, color=NET_COL[net],
               label=f"InSAR, {NETS[net]}, {p[0][:4]} to {p[1][:4]}")
    ax.plot([0], [-166], "D", color="k", ms=4, label="QTIT continuous GNSS, 2016 to 2022 (Kakar et al. 2024)")
    ax.set_xticks(x, names)
    ax.set_ylabel("Vertical velocity (mm/yr)")
    ax.axhline(0, color="k", lw=0.5)
    ax.grid(axis="y", lw=0.4)
    ax.set_axisbelow(True)
    fig.legend(loc="outside lower center", ncol=1)
    fig.savefig(os.path.join(FIG, "fig5_gps_comparison.png"))
    plt.close(fig)


def fig_exposure(rs):
    fig, axs = plt.subplots(1, 2, figsize=(DOUBLE, 2.5), layout="constrained")
    main_roads = ["trunk", "primary", "secondary", "tertiary"]
    for k, net in enumerate(NETS):
        e = rs[net]["exposure"]
        axs[0].bar(np.arange(2) + (k - 0.5) * 0.4, [e["buildings_lt50"] / 1000, e["buildings_lt100"] / 1000], 0.4,
                   color=NET_COL[net], label=NETS[net])
        axs[1].bar(np.arange(4) + (k - 0.5) * 0.4, [e["roads"][r]["lt50_km"] for r in main_roads], 0.4, color=NET_COL[net])
    axs[0].set_xticks(range(2), ["sinking > 5 cm/yr", "sinking > 10 cm/yr"])
    axs[0].set_ylabel("Buildings (thousands)")
    axs[0].set_title("Open Buildings v3")
    axs[1].set_xticks(range(4), main_roads)
    axs[1].set_ylabel("Road length sinking > 5 cm/yr (km)")
    axs[1].set_title("OSM roads")
    for ax in axs:
        ax.grid(axis="y", lw=0.4)
        ax.set_axisbelow(True)
    figstyle.panel_labels(axs)
    fig.legend(*axs[0].get_legend_handles_labels(), loc="outside lower center", ncol=2)
    fig.savefig(os.path.join(FIG, "fig6_exposure.png"))
    plt.close(fig)


def fig_height(gs):
    """Velocity against elevation: stable bedrock should sit at zero whatever its height."""
    fig, ax = plt.subplots(figsize=(SINGLE, 2.8), layout="constrained")
    bins = np.arange(1500, 3300, 100)
    ax.axvspan(*L.REF_HGT, color=REF_COL, alpha=0.12, lw=0, label="reference band")
    for net in NETS:
        g = gs[net]
        ok = np.isfinite(g["vu"]) & np.isfinite(g["hgt"])
        k = np.digitize(g["hgt"][ok], bins)
        med = [np.median(g["vu"][ok][k == i]) if (k == i).sum() > 200 else np.nan for i in range(1, len(bins))]
        ax.plot(bins[:-1] + 50, med, "o-", color=NET_COL[net], ms=3, label=NETS[net])
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("Elevation (m)")
    ax.set_ylabel("Median vertical velocity (mm/yr)")
    ax.grid(lw=0.4)
    fig.legend(loc="outside lower center", ncol=1)
    fig.savefig(os.path.join(FIG, "fig7_velocity_vs_elevation.png"))
    plt.close(fig)


def main():
    gs = {n: dict(np.load(os.path.join(OUT, f"velocity_grids_{n}.npz"))) for n in NETS}
    rs = {n: json.load(open(os.path.join(OUT, f"results_{n}.json"))) for n in NETS}
    ways = analyse.roads()
    fig_vertical(gs, rs, ways)
    fig_los(gs["short"], ways)
    fig_ts(rs)
    fig_grace()
    fig_gps(rs)
    fig_exposure(rs)
    fig_height(gs)
    print("figures written to", FIG)


if __name__ == "__main__":
    main()
