#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // EMPIRICAL BENCHMARK CHART GENERATOR
Reads b6_live_validation_log.csv in read-only mode and outputs high-resolution
visual charts (B6_EMPIRICAL_BENCHMARK_CHARTS.png) for technical presentations.
"""

import csv
import os
from datetime import datetime
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

LOG_FILE = "b6_live_validation_log.csv"
OUTPUT_PNG = "B6_EMPIRICAL_BENCHMARK_CHARTS.png"


def build_charts():
    if not os.path.isfile(LOG_FILE):
        print(f"[ERROR] {LOG_FILE} not found.")
        return

    times = []
    freqs = []
    winds = []
    bess_mw = []
    cum_savings_k = []
    running_total = 0.0

    with open(LOG_FILE, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                dt = datetime.strptime(row["utc_timestamp"], "%Y-%m-%dT%H:%M:%SZ")
                times.append(dt)
                freqs.append(float(row["uk_frequency_hz"]))
                winds.append(float(row["nw_wind_pct"]))
                bess_mw.append(float(row["optimal_bess_dispatch_mw"]))
                running_total += float(row["net_savings_gbp"])
                cum_savings_k.append(running_total / 1000.0)
            except (ValueError, KeyError):
                continue

    if not times:
        print("[WARN] No valid rows found to plot.")
        return

    plt.style.use("dark_background")
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(13, 10), sharex=True)
    fig.patch.set_facecolor("#0b111e")

    for ax in (ax1, ax2, ax3):
        ax.set_facecolor("#131c31")
        ax.grid(True, linestyle="--", alpha=0.25, color="#94a3b8")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    # Panel 1: Live UK Grid Frequency (50 Hz Target)
    ax1.plot(times, freqs, color="#38bdf8", linewidth=1.1, label="Live Elexon UK Frequency (Hz)")
    ax1.axhline(50.000, color="#34d399", linestyle="--", linewidth=1.0, alpha=0.8, label="50.000 Hz Statutory Target")
    ax1.set_ylabel("Frequency (Hz)", fontsize=10, fontweight="bold", color="#e2e8f0")
    ax1.set_title(
        f"SLB Resonant Systems — B6 Boundary Empirical Benchmark ({len(times)} Live Intervals | {min(times).strftime('%d %b')}–{max(times).strftime('%d %b %Y')})",
        fontsize=13,
        fontweight="bold",
        color="#f8fafc",
        pad=14
    )
    ax1.legend(loc="upper right", frameon=True, facecolor="#0b111e", fontsize=9)

    # Panel 2: NW Wind Share (%) vs Optimised BESS Dispatch (MW)
    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)
    p1 = ax2.fill_between(times, bess_mw, color="#f59e0b", alpha=0.35, label="Optimised BESS Absorption (MW)")
    ax2.plot(times, bess_mw, color="#fbbf24", linewidth=1.0)
    p2, = ax2_twin.plot(times, winds, color="#a78bfa", linewidth=1.1, alpha=0.85, label="NW England Wind Share (%)")

    ax2.set_ylabel("BESS Dispatch (MW)", fontsize=10, fontweight="bold", color="#fbbf24")
    ax2_twin.set_ylabel("NW Wind Share (%)", fontsize=10, fontweight="bold", color="#a78bfa")
    ax2_twin.set_ylim(0, 100)
    ax2.legend(handles=[p1, p2], loc="upper left", frameon=True, facecolor="#0b111e", fontsize=9)

    # Panel 3: Cumulative Avoided NESO Constraint Cost (£k)
    ax3.fill_between(times, cum_savings_k, color="#10b981", alpha=0.25)
    ax3.plot(times, cum_savings_k, color="#34d399", linewidth=1.8, label=f"Cumulative Avoided Constraint Cost (£{running_total:,.0f} Total)")
    ax3.set_ylabel("Net Savings (£k)", fontsize=10, fontweight="bold", color="#34d399")
    ax3.set_xlabel("UTC Timestamp (5-Minute Empirical Telemetry)", fontsize=10, fontweight="bold", color="#e2e8f0")
    ax3.legend(loc="upper left", frameon=True, facecolor="#0b111e", fontsize=9)

    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%d %b\n%H:%M"))
    fig.autofmt_xdate(rotation=0, ha="center")

    plt.tight_layout()
    plt.savefig(OUTPUT_PNG, dpi=220, facecolor=fig.get_facecolor())
    print(f"\n[SAVED] High-resolution 3-panel chart written to: {OUTPUT_PNG}\n")


if __name__ == "__main__":
    build_charts()
