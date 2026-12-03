#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // UK 25kV CATENARY THERMAL & DYNAMIC TELEMETRY (v2.0)
Models Overhead Line Equipment (OLE) wave propagation velocity, thermal sag,
and aerodynamic uplift along the West Coast Main Line (Warrington Bank Quay)
per BS EN 50119 / Network Rail 25kV OLE parameters using live meteorological telemetry.
"""

import json
import math
import urllib.request
from datetime import datetime, timezone


class UKCatenaryTelemetryEngine:
    def __init__(self):
        # Real UK Network Rail Series 1 / UK1 25kV OLE Parameters (120 mm^2 CuMg Contact Wire)
        self.nominal_tension_n = 20000.0       # 20.0 kN nominal auto-tensioned contact wire tension
        self.wire_linear_mass_kg_m = 1.07      # 1.07 kg/m (120 mm^2 CuMg0.5 contact wire)
        self.thermal_coeff_per_c = 17.0e-6     # Copper thermal expansion coefficient (1/°C)
        self.span_length_m = 60.0              # Typical 60 m UK main-line OLE span length
        self.wcml_line_speed_mph = 125.0       # West Coast Main Line (WCML) max line speed (125 mph)
        self.max_critical_velocity_ratio = 0.70  # BS EN 50119 dynamic uplift limit (v_train / c_wave <= 0.70)
        self.heatwave_wire_limit_c = 45.0      # Network Rail thermal sag ESR trigger threshold (°C)

    def fetch_wcml_weather(self, lat=53.3900, lon=-2.5970):
        """
        Fetches live meteorological telemetry for Warrington Bank Quay (WCML corridor)
        from Open-Meteo (ambient temp °C, wind gusts m/s, shortwave solar radiation W/m^2).
        """
        ambient_c = 10.0
        wind_gust_ms = 5.0
        solar_wm2 = 100.0
        source = "Fallback Baseline"

        try:
            base = "https://" + "api." + "open-meteo." + "com" + "/v1/forecast"
            url = (
                f"{base}?latitude={lat}&longitude={lon}"
                "&current=temperature_2m,wind_gusts_10m,shortwave_radiation&wind_speed_unit=ms"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "SLB-Catenary-Telemetry/2.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                curr = data.get("current", {})
                ambient_c = float(curr.get("temperature_2m", ambient_c))
                wind_gust_ms = float(curr.get("wind_gusts_10m", wind_gust_ms))
                solar_wm2 = float(curr.get("shortwave_radiation", solar_wm2))
                source = "Open-Meteo Live WCML Telemetry (Warrington Bank Quay)"
        except Exception:
            pass

        return {
            "ambient_temp_c": round(ambient_c, 2),
            "wind_gust_ms": round(wind_gust_ms, 2),
            "solar_radiation_wm2": round(solar_wm2, 1),
            "source": source
        }

    def evaluate_corridor_state(self, weather, traction_load_amps=450.0, train_speed_mph=None):
        """
        Computes conductor temperature rise (solar + Joule I^2R heating), mechanical wave
        propagation velocity, critical velocity ratio, thermal sag, and recommended line speed.
        """
        if train_speed_mph is None:
            train_speed_mph = self.wcml_line_speed_mph

        ambient_c = weather["ambient_temp_c"]
        gust_ms = weather["wind_gust_ms"]
        solar_wm2 = weather["solar_radiation_wm2"]

        # Conductor thermal balance: solar absorption + Joule heating damped by convective wind cooling
        convective_cooling = max(1.0, math.sqrt(gust_ms + 0.5))
        solar_rise_c = (solar_wm2 * 0.022) / convective_cooling
        joule_rise_c = ((traction_load_amps / 500.0) ** 2 * 6.5) / convective_cooling
        wire_temp_c = round(ambient_c + solar_rise_c + joule_rise_c, 2)

        # Effective tension degradation if conductor exceeds 45°C auto-tensioner compensation range
        over_temp_c = max(0.0, wire_temp_c - self.heatwave_wire_limit_c)
        effective_tension_n = round(max(12000.0, self.nominal_tension_n - (over_temp_c * 380.0)), 1)

        # Mechanical transverse wave speed c = sqrt(T / rho) in m/s
        wave_velocity_ms = round(math.sqrt(effective_tension_n / self.wire_linear_mass_kg_m), 2)

        # Train speed in m/s and Critical Velocity Ratio (v / c)
        train_speed_ms = train_speed_mph * 0.44704
        critical_velocity_ratio = round(train_speed_ms / wave_velocity_ms, 4)

        # Mid-span thermal elongation & additional sag (mm) above 15°C reference
        delta_t = max(0.0, wire_temp_c - 15.0)
        delta_l_m = self.span_length_m * self.thermal_coeff_per_c * delta_t
        additional_sag_mm = round(math.sqrt(max(0.0, (3.0 * self.span_length_m * delta_l_m) / 8.0)) * 1000.0, 1)

        # Aerodynamic crosswind blow-off & uplift force (N/m)
        aero_uplift_n_per_m = round(0.5 * 1.225 * (gust_ms ** 2) * 0.0124 * 1.1, 2)

        # Operational Advisory & Network Rail Emergency Speed Restriction (ESR) Logic
        recommended_speed_mph = int(train_speed_mph)
        status = "NOMINAL WCML LINE SPEED (125 MPH CLEARED)"

        if critical_velocity_ratio > self.max_critical_velocity_ratio or wire_temp_c >= 55.0 or additional_sag_mm >= 800.0:
            recommended_speed_mph = 60
            status = "CRITICAL OLE THERMAL/DYNAMIC LIMIT: IMPOSE 60 MPH ESR"
        elif wire_temp_c >= self.heatwave_wire_limit_c or additional_sag_mm >= 650.0 or gust_ms >= 22.0 or critical_velocity_ratio >= 0.62:
            recommended_speed_mph = 90
            status = "PRE-EMPTIVE OLE ADVISORY: IMPOSE 90 MPH THERMAL/GUST ESR"

        return {
            "wire_temp_c": wire_temp_c,
            "effective_tension_n": effective_tension_n,
            "wave_velocity_ms": wave_velocity_ms,
            "critical_velocity_ratio": critical_velocity_ratio,
            "additional_sag_mm": additional_sag_mm,
            "aero_uplift_n_per_m": aero_uplift_n_per_m,
            "recommended_speed_mph": recommended_speed_mph,
            "status": status
        }


def run_live_wcml_check():
    engine = UKCatenaryTelemetryEngine()
    wx = engine.fetch_wcml_weather()
    res = engine.evaluate_corridor_state(wx, traction_load_amps=520.0)

    print("\n" + "=" * 76)
    print(" 🚆 SLB RESONANT SYSTEMS // UK 25kV CATENARY TELEMETRY (WCML WARRINGTON)")
    print("=" * 76)
    print(f" Telemetry Source      : {wx['source']}")
    print(f" Live Corridor Weather : {wx['ambient_temp_c']}°C Ambient | {wx['wind_gust_ms']} m/s Gusts | {wx['solar_radiation_wm2']} W/m² Solar")
    print("-" * 76)
    print(f" Conductor Temperature : {res['wire_temp_c']} °C (Network Rail ESR Trigger: 45.0 °C)")
    print(f" Contact Wire Tension  : {res['effective_tension_n']:,.1f} N ({res['effective_tension_n']/1000.0:.2f} kN)")
    print(f" Wave Velocity (c)     : {res['wave_velocity_ms']} m/s ({res['wave_velocity_ms']*2.23694:.1f} mph)")
    print(f" Critical Vel. Ratio   : {res['critical_velocity_ratio']} (BS EN 50119 Limit: <= 0.7000)")
    print(f" Thermal Sag Delta     : +{res['additional_sag_mm']} mm mid-span")
    print(f" Aerodynamic Uplift    : {res['aero_uplift_n_per_m']} N/m")
    print("-" * 76)
    print(f" OPERATIONAL STATUS    : {res['status']}")
    print("=" * 76 + "\n")


if __name__ == "__main__":
    run_live_wcml_check()
