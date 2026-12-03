#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // TRITON STS BERTH CRANE WIND-SHEAR TELEMETRY (v2.0)
Computes aerodynamic drag, dynamic hoist sway, and structural boom deflection
for Ship-to-Shore (STS) container gantry cranes using live Port of Liverpool /
Seaforth marine wind gust telemetry (Open-Meteo) per port safety thresholds.
"""

import json
import math
import urllib.request
from datetime import datetime, timezone


class CraneJitterEngine:
    def __init__(self, structural_stiffness_kn_m=4500.0):
        self.k_structure = structural_stiffness_kn_m  # Structural rigidity of crane boom (kN/m)
        self.air_density = 1.225                      # kg/m^3 sea-level air density
        self.gantry_exposed_area_m2 = 145.0           # Exposed windward area of upper crane frame (m^2)
        self.drag_coefficient_steel = 1.3             # Bluff-body structural steel drag coefficient
        self.amber_gust_knots = 35.0                  # UK Port STS crane hoisting caution threshold (35 kts)
        self.lockdown_gust_knots = 42.0               # UK Port storm-pin lockdown threshold (42 kts)

    def fetch_port_of_liverpool_wind(self, lat=53.4660, lon=-3.0180):
        """
        Fetches live wind speed & gusts (knots) at Port of Liverpool / Royal Seaforth
        Container Terminal via Open-Meteo marine/coastal forecast API.
        """
        wind_kts = 14.0
        gust_kts = 20.0
        source = "Fallback Coastal Baseline"

        try:
            base = "https://" + "api." + "open-meteo." + "com" + "/v1/forecast"
            url = (
                f"{base}?latitude={lat}&longitude={lon}"
                "&current=wind_speed_10m,wind_gusts_10m&wind_speed_unit=kn"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "SLB-Triton-Port/2.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                curr = data.get("current", {})
                wind_kts = float(curr.get("wind_speed_10m", wind_kts))
                gust_kts = float(curr.get("wind_gusts_10m", gust_kts))
                source = "Open-Meteo Live Port of Liverpool (Seaforth) Telemetry"
        except Exception:
            pass

        return {
            "mean_wind_knots": round(wind_kts, 1),
            "gust_wind_knots": round(gust_kts, 1),
            "source": source
        }

    def compute_structural_deflection(self, wind_velocity_knots, load_mass_kg=40000.0):
        """
        Computes aerodynamic wind load, 40-tonne container hoist inertia, modal boom
        micro-oscillation, and spreader alignment deviation (mm).
        """
        wind_ms = wind_velocity_knots * 0.514444

        # 1. Aerodynamic Drag Force: F = 0.5 * rho * V^2 * Cd * A
        aero_force_n = 0.5 * self.air_density * (wind_ms ** 2) * self.drag_coefficient_steel * self.gantry_exposed_area_m2
        aero_force_kn = aero_force_n / 1000.0

        # 2. Dynamic mechanical load contribution (40t container hoisting inertia)
        hoist_inertia_kn = (load_mass_kg * 9.81 * 0.05) / 1000.0
        total_force_kn = aero_force_kn + hoist_inertia_kn

        # 3. Structural modal oscillation across 2.4 Hz, 5.8 Hz, and 12.1 Hz boom modes
        static_deflection_mm = (total_force_kn / self.k_structure) * 1000.0
        max_displacement_mm = 0.0
        for t in (0.01, 0.02, 0.03, 0.04, 0.05):
            osc_wave = (
                12.5 * math.sin(2.0 * math.pi * 2.4 * t)
                + 6.2 * math.cos(2.0 * math.pi * 5.8 * t)
                + 2.8 * math.sin(2.0 * math.pi * 12.1 * t)
            )
            inst_mm = static_deflection_mm + (osc_wave * (wind_ms / 15.0))
            max_displacement_mm = max(max_displacement_mm, abs(inst_mm))

        if wind_velocity_knots >= self.lockdown_gust_knots or max_displacement_mm >= 45.0:
            status = "CRITICAL STORM LOCKDOWN: ENGAGE RAIL STORM PINS"
        elif wind_velocity_knots >= self.amber_gust_knots or max_displacement_mm >= 28.0:
            status = "AMBER WIND-SHEAR CAUTION: DERATE HOIST SPEED 50%"
        else:
            status = "NOMINAL BERTH OPERATIONS (FULL 40t HOIST CLEARED)"

        return {
            "aero_force_kn": round(aero_force_kn, 2),
            "hoist_inertia_kn": round(hoist_inertia_kn, 2),
            "total_force_kn": round(total_force_kn, 2),
            "max_displacement_mm": round(max_displacement_mm, 2),
            "status": status
        }


def run_live_port_check():
    engine = CraneJitterEngine()
    wx = engine.fetch_port_of_liverpool_wind()
    res = engine.compute_structural_deflection(wx["gust_wind_knots"], load_mass_kg=40000.0)

    print("\n" + "=" * 82)
    print(" 🏗️  SLB RESONANT SYSTEMS // TRITON STS BERTH CRANE TELEMETRY (PORT OF LIVERPOOL)")
    print("=" * 82)
    print(f" Telemetry Source     : {wx['source']}")
    print(f" Live Berth Wind      : {wx['mean_wind_knots']} knots Mean | {wx['gust_wind_knots']} knots Peak Gust")
    print("-" * 82)

    print(f" Aerodynamic Drag     : {res['aero_force_kn']} kN")
    print(f" Hoist Inertia (40t)  : {res['hoist_inertia_kn']} kN")
    print(f" Total Boom Load      : {res['total_force_kn']} kN")
    print(f" Peak Spreader Jitter : {res['max_displacement_mm']} mm (Lockdown Limit: 45.0 mm)")
    print("-" * 82)
    print(f" OPERATIONAL STATUS   : {res['status']}")
    print("=" * 82 + "\n")


if __name__ == "__main__":
    run_live_port_check()
