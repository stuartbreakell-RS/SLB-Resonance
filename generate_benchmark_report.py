#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // EMPIRICAL BENCHMARK REPORT GENERATOR
Reads b6_live_validation_log.csv in read-only mode to produce real-world
statistical summaries and an executive Markdown report without interrupting logging.
"""

import csv
import os
from datetime import datetime, timezone

LOG_FILE = "b6_live_validation_log.csv"
REPORT_FILE = "B6_EMPIRICAL_BENCHMARK_REPORT.md"
INTERVAL_HOURS = 5.0 / 60.0  # 5-minute sampling resolution


def generate_report():
    if not os.path.isfile(LOG_FILE):
        print(f"[ERROR] {LOG_FILE} not found. Ensure grid_telemetry_logger.py has logged samples.")
        return

    timestamps = []
    freqs = []
    deviations = []
    winds = []
    carbons = []
    active_flows = []
    stress_indices = []
    bess_mw_list = []
    savings_list = []
    statuses = []

    with open(LOG_FILE, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                timestamps.append(row["utc_timestamp"])
                freqs.append(float(row["uk_frequency_hz"]))
                deviations.append(float(row["freq_deviation_hz"]))
                winds.append(float(row["nw_wind_pct"]))
                carbons.append(float(row["nw_carbon_gco2"]))
                active_flows.append(float(row["active_corridor_flow_mw"]))
                stress_indices.append(float(row["impedance_stress_index"]))
                bess_mw_list.append(float(row["optimal_bess_dispatch_mw"]))
                savings_list.append(float(row["net_savings_gbp"]))
                statuses.append(row["status"])
            except (ValueError, KeyError):
                continue

    total_samples = len(timestamps)
    if total_samples == 0:
        print("[WARN] No valid telemetry rows parsed yet.")
        return

    # Duration calculation
    start_ts = timestamps[0]
    end_ts = timestamps[-1]
    total_hours = total_samples * INTERVAL_HOURS

    # Telemetry statistics
    min_freq, max_freq = min(freqs), max(freqs)
    avg_freq = sum(freqs) / total_samples
    max_abs_dev = max(abs(d) for d in deviations)

    min_wind, max_wind = min(winds), max(winds)
    avg_wind = sum(winds) / total_samples
    avg_carbon = sum(carbons) / total_samples

    # Corridor & BESS dispatch statistics
    peak_flow_mw = max(active_flows)
    peak_stress = max(stress_indices)
    peak_bess_mw = max(bess_mw_list)
    total_bess_mwh = sum(mw * INTERVAL_HOURS for mw in bess_mw_list)
    total_savings_gbp = sum(savings_list)

    # Status regime counts
    nominal_count = sum(1 for s in statuses if "NOMINAL" in s)
    warning_count = sum(1 for s in statuses if "WARNING" in s)
    critical_count = sum(1 for s in statuses if "CRITICAL" in s)

    # Print Terminal Scorecard
    print("\n" + "=" * 78)
    print(" 📊 SLB RESONANT SYSTEMS // B6 BOUNDARY EMPIRICAL BENCHMARK SCORECARD")
    print("=" * 78)
    print(f" Sample Window     : {start_ts}  -->  {end_ts}")
    print(f" Total Telemetry   : {total_samples} samples ({total_hours:.2f} hours @ 5-min intervals)")
    print("-" * 78)
    print(" [1] LIVE UK GRID TELEMETRY OBSERVED (ELEXON BMRS + NESO)")
    print(f"     • System Frequency   : Min {min_freq:.4f} Hz | Avg {avg_freq:.4f} Hz | Max {max_freq:.4f} Hz")
    print(f"     • Max Frequency Swing: ±{max_abs_dev:.4f} Hz from 50.0000 Hz target")
    print(f"     • NW England Wind    : Min {min_wind:.1f}% | Avg {avg_wind:.1f}% | Max {max_wind:.1f}%")
    print(f"     • Avg Carbon Intensity: {avg_carbon:.1f} gCO2/kWh")
    print("-" * 78)
    print(" [2] B6 CORRIDOR STABILITY & REGIME BREAKDOWN")
    print(f"     • Peak Corridor Flow : {peak_flow_mw:.2f} MW (Limit: 1500.0 MW)")
    print(f"     • Peak Stress Index  : {peak_stress:.4f} p.u.")
    print(f"     • Nominal Intervals  : {nominal_count:>4d} ({(nominal_count / total_samples) * 100:5.1f}%)")
    print(f"     • Warning Intervals  : {warning_count:>4d} ({(warning_count / total_samples) * 100:5.1f}%)")
    print(f"     • Critical Intervals : {critical_count:>4d} ({(critical_count / total_samples) * 100:5.1f}%)")
    print("-" * 78)
    print(" [3] OPTIMISED BESS DISPATCH & BALANCING ECONOMICS")
    print(f"     • Peak BESS Dispatch : {peak_bess_mw:.2f} MW")
    print(f"     • Total Energy Shifted: {total_bess_mwh:.2f} MWh absorbed at Stockport/Golborne")
    print(f"     • Cumulative Savings : £{total_savings_gbp:,.2f} (Avoided NESO curtailment cost)")
    print("=" * 78 + "\n")

    # Write clean Markdown report for technical meetings
    md_content = f"""# SLB Resonant Systems — B6 Boundary Empirical Benchmark Report

* **Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
* **Observation Window:** `{start_ts}` to `{end_ts}`
* **Dataset Size:** **{total_samples} live telemetry intervals** ({total_hours:.2f} continuous hours at 5-minute resolution)
* **Telemetry Sources:** Elexon BMRS (UK System Frequency) & NESO Carbon Intensity API (North West England)

---

## 1. Observed UK Grid Telemetry Summary

| Metric | Minimum | Mean | Maximum |
| :--- | :---: | :---: | :---: |
| **UK System Frequency (Hz)** | {min_freq:.4f} Hz | {avg_freq:.4f} Hz | {max_freq:.4f} Hz |
| **North West England Wind Share (%)** | {min_wind:.1f}% | {avg_wind:.1f}% | {max_wind:.1f}% |
| **Regional Carbon Intensity (gCO2/kWh)** | {min(carbons):.0f} | {avg_carbon:.1f} | {max(carbons):.0f} |

* **Maximum Frequency Excursion:** `±{max_abs_dev:.4f} Hz` around the `50.0000 Hz` statutory target.

---

## 2. B6 Corridor Stability & Congestion Regimes

Evaluated against a `1,500.0 MW` thermal corridor limit and `400 kV` per-unit (`Z_base = 160 Ohms`) Stockport/Golborne impedance parameters:

* **Nominal Stability (`< 0.95 p.u.`):** {nominal_count} intervals ({(nominal_count / total_samples) * 100:.1f}%)
* **Pre-Emptive Warning (`0.95 – 1.15 p.u.`):** {warning_count} intervals ({(warning_count / total_samples) * 100:.1f}%)
* **Critical Boundary Breach (`>= 1.15 p.u.` or `> 1500 MW`):** {critical_count} intervals ({(critical_count / total_samples) * 100:.1f}%)
* **Peak Unmitigated Corridor Flow:** `{peak_flow_mw:.2f} MW` (Peak Impedance Stress Index: `{peak_stress:.4f}`)

---

## 3. Optimised BESS Dispatch & Financial Impact

Using UK Balancing Mechanism benchmark rates (`£115/MWh` avoided B6 wind curtailment vs. `£18/MWh` BESS throughput cost):

* **Peak BESS Absorption Required:** `{peak_bess_mw:.2f} MW`
* **Total Energy Shifted / Absorbed:** `{total_bess_mwh:.2f} MWh`
* **Net Avoided Constraint Cost:** **`£{total_savings_gbp:,.2f}`** across the {total_hours:.2f}-hour sample window

---

*Report generated automatically by `generate_benchmark_report.py` from live empirical telemetry.*
"""
    with open(REPORT_FILE, mode="w", encoding="utf-8") as mf:
        mf.write(md_content)
    print(f"[SAVED] Executive Markdown report written to: {REPORT_FILE}\n")


if __name__ == "__main__":
    generate_report()
