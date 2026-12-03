#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // WCML 25kV CATENARY HISTORICAL HEATWAVE BENCHMARK
Replays actual Open-Meteo hourly meteorological records from the July 2022 UK
record heatwave (18–20 July 2022) at Warrington Bank Quay through
UKCatenaryTelemetryEngine (BS EN 50119).
"""

import json
import urllib.request
from datetime import datetime, timezone
from chronos_catenary_telemetry import UKCatenaryTelemetryEngine

REPORT_MD = "WCML_CATENARY_HEATWAVE_BENCHMARK.md"


def fetch_july_2022_wcml_archive(lat=53.3900, lon=-2.5970):
    base = "https://" + "archive-api." + "open-meteo." + "com" + "/v1/archive"
    url = (
        f"{base}?latitude={lat}&longitude={lon}"
        "&start_date=2022-07-18&end_date=2022-07-20"
        "&hourly=temperature_2m,wind_gusts_10m,shortwave_radiation&wind_speed_unit=ms"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "SLB-Catenary-Archive/2.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        hourly = data.get("hourly", {})
        times = hourly.get("time", [])
        temps = hourly.get("temperature_2m", [])
        gusts = hourly.get("wind_gusts_10m", [])
        solars = hourly.get("shortwave_radiation", [])
        records = []
        for t, c, g, s in zip(times, temps, gusts, solars):
            if c is not None and g is not None and s is not None:
                records.append({
                    "time": t,
                    "ambient_temp_c": float(c),
                    "wind_gust_ms": float(g),
                    "solar_radiation_wm2": float(s)
                })
        return records


def run_heatwave_replay():
    print("Fetching actual Open-Meteo hourly archive for July 2022 UK Heatwave (Warrington Bank Quay)...")
    records = fetch_july_2022_wcml_archive()
    if not records:
        print("[WARN] No historical weather records returned.")
        return

    engine = UKCatenaryTelemetryEngine()
    peak_ambient = 0.0
    peak_wire_temp = 0.0
    min_tension_n = 20000.0
    max_sag_mm = 0.0
    max_cv_ratio = 0.0
    esr_90_hours = 0
    esr_60_hours = 0

    for r in records:
        # Higher traction load (620 A) during peak daytime timetable hours (07:00-20:00)
        hour = int(r["time"][-5:-3])
        amps = 620.0 if 7 <= hour <= 20 else 280.0
        res = engine.evaluate_corridor_state(r, traction_load_amps=amps)

        peak_ambient = max(peak_ambient, r["ambient_temp_c"])
        peak_wire_temp = max(peak_wire_temp, res["wire_temp_c"])
        min_tension_n = min(min_tension_n, res["effective_tension_n"])
        max_sag_mm = max(max_sag_mm, res["additional_sag_mm"])
        max_cv_ratio = max(max_cv_ratio, res["critical_velocity_ratio"])

        if res["recommended_speed_mph"] == 60:
            esr_60_hours += 1
        elif res["recommended_speed_mph"] == 90:
            esr_90_hours += 1

    print("\n" + "=" * 78)
    print(" 🚆 SLB RESONANT SYSTEMS // WCML 25kV CATENARY HEATWAVE BENCHMARK (JULY 2022)")
    print("=" * 78)
    print(f" Replay Window          : 2022-07-18 to 2022-07-20 ({len(records)} hourly intervals)")
    print(f" Peak Ambient Temp      : {peak_ambient:.1f} °C (Warrington Bank Quay Archive)")
    print(f" Peak Conductor Temp    : {peak_wire_temp:.1f} °C (Solar + Joule I²R Heating)")
    print(f" Min Contact Tension    : {min_tension_n:,.1f} N ({min_tension_n/1000.0:.2f} kN vs 20.0 kN nominal)")
    print(f" Peak Mid-Span Sag      : +{max_sag_mm:.1f} mm thermal elongation")
    print(f" Peak Critical Vel Ratio: {max_cv_ratio:.4f} (BS EN 50119 Limit: <= 0.7000)")
    print("-" * 78)
    print(f" Proactive 90 mph ESR   : {esr_90_hours} hours flagged ahead of thermal redline")
    print(f" Critical 60 mph ESR    : {esr_60_hours} hours flagged during peak heatwave window")
    print("=" * 78 + "\n")

    md = f"""# WCML 25kV Catenary Historical Heatwave Benchmark (July 2022)

* **Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}
* **Meteorological Source:** Open-Meteo Historical Archive (`53.3900° N, 2.5970° W` — Warrington Bank Quay, West Coast Main Line)
* **Window:** `2022-07-18` to `2022-07-20` (**{len(records)} hourly intervals**)

## Empirical Results (`BS EN 50119` 25kV OLE Model)
* **Peak Ambient Air Temp:** `{peak_ambient:.1f} °C`
* **Peak Conductor Wire Temp:** `{peak_wire_temp:.1f} °C`
* **Minimum Contact Wire Tension:** `{min_tension_n:,.1f} N` (`{min_tension_n/1000.0:.2f} kN` vs. `20.00 kN` nominal)
* **Maximum Mid-Span Thermal Sag:** `+{max_sag_mm:.1f} mm`
* **Emergency Speed Restrictions Triggered:** `{esr_90_hours} hrs` at **90 mph** + `{esr_60_hours} hrs` at **60 mph** (preventing dewirement during peak thermal sag)
"""
    with open(REPORT_MD, "w", encoding="utf-8") as mf:
        mf.write(md)
    print(f"[SAVED] WCML heatwave report written to: {REPORT_MD}\n")


if __name__ == "__main__":
    run_heatwave_replay()
