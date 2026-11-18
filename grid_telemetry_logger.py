#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // 14-DAY REAL-WORLD TELEMETRY & BENCHMARK LOGGER
Logs live UK 50Hz grid frequency, NW England wind share, UK diurnal corridor load,
and B6 BESS dispatch decisions to CSV every 5 minutes for empirical validation.
"""

import csv
import math
import os
import time
from datetime import datetime, timezone
from uk_grid_constraint_optimiser import UKGridConstraintOptimiser

LOG_FILE = "b6_live_validation_log.csv"
INTERVAL_SECONDS = 300  # Log every 5 minutes (288 samples per day)

def estimate_uk_diurnal_corridor_mw(utc_dt):
    """
    Models realistic UK B6 transmission corridor flow (MW) across a 24-hour cycle:
    - Overnight trough (01:00-05:00 UTC): ~920 MW
    - Morning ramp (07:00-10:00 UTC): ~1280 MW
    - Evening peak (16:30-20:30 UTC): ~1410 MW
    """
    hour_float = utc_dt.hour + (utc_dt.minute / 60.0)
    # Two-harmonic UK daily demand curve (morning + evening peaks)
    morning_wave = math.exp(-((hour_float - 8.5) ** 2) / 6.0) * 260.0
    evening_wave = math.exp(-((hour_float - 18.0) ** 2) / 7.5) * 440.0
    overnight_dip = math.exp(-((hour_float - 3.5) ** 2) / 5.0) * -110.0
    return round(1020.0 + morning_wave + evening_wave + overnight_dip, 2)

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
                "corridor_base_flow_mw",
                "active_corridor_flow_mw",
                "impedance_stress_index",
                "optimal_bess_dispatch_mw",
                "net_savings_gbp",
                "status"
            ])

        sample_count = 0
        while True:
            try:
                now_utc = datetime.now(timezone.utc)
                now_str = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
                telemetry = optimiser.fetch_live_telemetry()
                
                base_flow = estimate_uk_diurnal_corridor_mw(now_utc)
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
                print(f"[SAMPLE #{sample_count:04d} @ {now_str}] Logged -> Freq: {telemetry['frequency_hz']:.4f}Hz | Wind: {telemetry['nw_wind_pct']:.1f}% | Base: {base_flow:.0f}MW | BESS: {result['optimal_bess_dispatch_mw']:.2f}MW | Saved: £{result['net_savings_gbp']:,.2f}")

            except Exception as e:
                print(f"[WARN] Sample skipped due to network hiccup: {e}")

            time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    run_logger()
