#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // 14-DAY REAL-WORLD TELEMETRY & BENCHMARK LOGGER
Logs live UK 50Hz grid frequency, NW England wind share, and B6 BESS dispatch
decisions to CSV every 5 minutes for empirical validation.
"""

import csv
import os
import time
from datetime import datetime, timezone
from uk_grid_constraint_optimiser import UKGridConstraintOptimiser

LOG_FILE = "b6_live_validation_log.csv"
INTERVAL_SECONDS = 300  # Log every 5 minutes (288 samples per day)

def run_logger():
    optimiser = UKGridConstraintOptimiser()
    file_exists = os.path.isfile(LOG_FILE)

    print("==================================================================")
    print("📈 SLB RESONANT SYSTEMS // 14-DAY LIVE GRID VALIDATION LOGGER")
    print(f"📁 Output File : {LOG_FILE} (Sampling every {INTERVAL_SECONDS // 60} mins)")
    print("🛑 Press Ctrl+C in this terminal anytime to stop cleanly.")
    print("==================================================================\n")

    with open(LOG_FILE, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "utc_timestamp",
                "uk_frequency_hz",
                "freq_deviation_hz",
                "nw_wind_pct",
                "nw_carbon_gco2",
                "simulated_base_flow_mw",
                "active_corridor_flow_mw",
                "impedance_stress_index",
                "optimal_bess_dispatch_mw",
                "net_savings_gbp",
                "status"
            ])

        sample_count = 0
        while True:
            try:
                now_str = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                telemetry = optimiser.fetch_live_telemetry()
                
                # Model a realistic peak-hour B6 corridor baseline (1380 MW)
                base_flow = 1380.0
                result = optimiser.optimise_boundary_flow(base_flow, telemetry)

                writer.writerow([
                    now_str,
                    telemetry["frequency_hz"],
                    round(telemetry["freq_deviation_hz"], 5),
                    telemetry["nw_wind_pct"],
                    telemetry["nw_carbon_gco2"],
                    base_flow,
                    result["active_flow_mw"],
                    result["impedance_stress_index"],
                    result["optimal_bess_dispatch_mw"],
                    result["net_savings_gbp"],
                    result["status"]
                ])
                f.flush()
                sample_count += 1
                print(f"[SAMPLE #{sample_count:04d} @ {now_str}] Logged -> Freq: {telemetry['frequency_hz']:.4f}Hz | Wind: {telemetry['nw_wind_pct']:.1f}% | BESS: {result['optimal_bess_dispatch_mw']:.2f}MW | Saved: £{result['net_savings_gbp']:,.2f}")

            except Exception as e:
                print(f"[WARN] Sample skipped due to network hiccup: {e}")

            time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    run_logger()
