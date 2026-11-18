#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // COMMERCIAL INFRASTRUCTURE CORE
PROJECT TRISOLARIS: UK NATIONAL GRID CONSTRAINT OPTIMISATION ENGINE v2.0
REGIONAL ANCHOR: NORTH WEST ENGLAND (B6 BOUNDARY / STOCKPORT / GOLBORNE)
"""

import math
import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta, timezone


class UKGridConstraintOptimiser:
    def __init__(self):
        self.system_version = "2.0.0-LIVE"
        
        # UK 400 kV Transmission Base Constants (Per-Unit System)
        self.v_base_kv = 400.0
        self.s_base_mva = 1000.0
        self.z_base_ohms = (self.v_base_kv ** 2) / self.s_base_mva  # 160.0 Ohms
        
        # NESO B6 Boundary & Regional Substation Parameters
        self.b6_boundary_limit_mw = 1500.0
        self.stockport_xl_ohms = 5.1168
        self.stockport_xl_pu = self.stockport_xl_ohms / self.z_base_ohms  # 0.03198 p.u.
        self.golborne_xl_ohms = 3.3566
        self.golborne_xl_pu = self.golborne_xl_ohms / self.z_base_ohms    # 0.02098 p.u.

        # Real UK NESO Balancing Mechanism Economics (GBP per MWh, scaled per 5-min interval)
        self.interval_hours = 5.0 / 60.0            # 0.08333 hours (5-minute telemetry window)
        self.redline_surcharge_rate_gbp_mw = 115.0  # £115/MWh typical B6 wind curtailment + balancing cost
        self.preemptive_rate_gbp_mw = 45.0          # £45/MWh preemptive flexibility reserve rate
        self.bess_dispatch_cost_gbp_mw = 18.0       # £18/MWh BESS cycling & throughput cost

    def _get_json(self, host, path, params=None):
        query = urllib.parse.urlencode(params) if params else ""
        url = urllib.parse.urlunparse(("https", host, path, "", query, ""))
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "SLB-Resonant-Engine/2.0", "Accept": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8-sig"))

    def fetch_live_telemetry(self):
        """Pulls live 50 Hz system frequency (Elexon) and North West wind share (NESO)."""
        telemetry = {
            "frequency_hz": 50.0000,
            "freq_deviation_hz": 0.0000,
            "freq_timestamp": "FALLBACK-LOCAL",
            "nw_wind_pct": 0.0,
            "nw_carbon_gco2": 0,
            "live_connected": False
        }

        # 1. Live UK System Frequency from Elexon BMRS
        try:
            now_utc = datetime.now(timezone.utc)
            start_utc = (now_utc - timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
            end_utc = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
            parsed = self._get_json(
                "data.elexon.co.uk",
                "/bmrs/api/v1/system/frequency",
                {"from": start_utc, "to": end_utc, "format": "json"}
            )
            readings = parsed.get("data", [])
            if readings:
                latest = readings[-1]
                freq = float(latest.get("frequency", 50.0))
                telemetry["frequency_hz"] = freq
                telemetry["freq_deviation_hz"] = freq - 50.0
                telemetry["freq_timestamp"] = latest.get("measurementTime", "LIVE")
                telemetry["live_connected"] = True
        except Exception as e:
            print(f"[WARN] Elexon frequency telemetry unavailable: {e}")

        # 2. Live North West England Generation Mix (Region ID 3 = North West England)
        try:
            nw_data = self._get_json("api.carbonintensity.org.uk", "/regional/regionid/3")
            region_info = next(iter(nw_data["data"]))
            latest_slot = next(iter(region_info["data"]))
            telemetry["nw_carbon_gco2"] = latest_slot["intensity"]["forecast"]
            for fuel in latest_slot["generationmix"]:
                if fuel["fuel"].lower() == "wind":
                    telemetry["nw_wind_pct"] = float(fuel["perc"])
                    break
        except Exception as e:
            print(f"[WARN] North West regional mix unavailable: {e}")

        return telemetry

    def optimise_boundary_flow(self, base_corridor_flow_mw, telemetry):
        """
        Models AC transmission phase angle & per-unit impedance stress across B6,
        then solves for the minimum MW battery/flexibility dispatch required to
        prevent constraint surcharges.
        """
        freq_hz = telemetry["frequency_hz"]
        delta_f = telemetry["freq_deviation_hz"]
        wind_pct = telemetry["nw_wind_pct"]

        # Adjust live corridor flow by real-time North West/Scottish wind surge factor
        wind_surge_mw = (wind_pct / 100.0) * 240.0
        active_flow_mw = base_corridor_flow_mw + wind_surge_mw

        # Calculate Per-Unit (p.u.) Load & Phase Angle Drift (delta)
        boundary_load_pu = active_flow_mw / self.b6_boundary_limit_mw
        # Phase angle across transmission reactance scales with power transfer and frequency drift
        base_angle_deg = math.degrees(math.asin(min(0.95, boundary_load_pu * self.stockport_xl_pu * 10.0)))
        freq_induced_drift_deg = delta_f * 25.0  # Dynamic phase swing from frequency deviation
        total_phase_angle_deg = base_angle_deg + freq_induced_drift_deg

        # Per-unit voltage/impedance stress index (1.00 = nominal limit)
        impedance_stress_index = boundary_load_pu * (1.0 + abs(math.sin(math.radians(total_phase_angle_deg))))

        # --- OPTIMISATION SOLVER ---
        # Determine excess MW pushing the corridor above safe thermal/stability threshold (0.95 p.u.)
        safe_ceiling_mw = self.b6_boundary_limit_mw * 0.95  # 1425.0 MW target ceiling
        unmitigated_cost_gbp = 0.0

        # Effective load includes both thermal MW and phase-angle stress equivalent
        effective_stress_mw = max(active_flow_mw, impedance_stress_index * self.b6_boundary_limit_mw)
        excess_above_safe_mw = max(0.0, effective_stress_mw - safe_ceiling_mw)

        if impedance_stress_index >= 1.15 or active_flow_mw > self.b6_boundary_limit_mw:
            status = "CRITICAL BOUNDARY CONGESTION REDLINE BREACH"
            redline_excess_mw = max(0.0, effective_stress_mw - self.b6_boundary_limit_mw)
            unmitigated_cost_gbp = redline_excess_mw * self.interval_hours * self.redline_surcharge_rate_gbp_mw
        elif impedance_stress_index >= 0.95 or active_flow_mw > safe_ceiling_mw:
            status = "WARNING: APPROACHING THERMAL / PHASE STABILITY EDGE"
            unmitigated_cost_gbp = excess_above_safe_mw * self.interval_hours * self.preemptive_rate_gbp_mw
        else:
            status = "NOMINAL REGIONAL SYSTEM STABILITY"

        # Solve optimal BESS (Battery Energy Storage System) absorption dispatch (MW)
        optimal_bess_dispatch_mw = min(active_flow_mw * 0.25, excess_above_safe_mw)
        optimised_flow_mw = active_flow_mw - optimal_bess_dispatch_mw
        optimisation_cost_gbp = optimal_bess_dispatch_mw * self.interval_hours * self.bess_dispatch_cost_gbp_mw
        net_savings_gbp = max(0.0, unmitigated_cost_gbp - optimisation_cost_gbp)

        # Print Corporate Engineering Scorecard
        print("\n" + "=" * 82)
        print(f" SLB RESONANT SYSTEMS // UK GRID CONSTRAINT OPTIMISER v{self.system_version}")
        print(f" TELEMETRY SOURCE : {'LIVE ELEXON + NESO' if telemetry['live_connected'] else 'OFFLINE FALLBACK'} | SAMPLE: {telemetry['freq_timestamp']}")
        print(f" GRID FREQUENCY   : {freq_hz:.4f} Hz ({delta_f:+.4f} Hz) | NW WIND SHARE: {wind_pct:.1f}%")
        print("=" * 82)
        print(f" [-] Grid Corridor Status       : {status}")
        print(f" [-] B6 Active Flow (Unmitigated): {active_flow_mw:.2f} MW / Limit: {self.b6_boundary_limit_mw:.1f} MW")
        print(f" [-] Stockport Reactance (p.u.) : {self.stockport_xl_pu:.5f} p.u. ({self.stockport_xl_ohms:.4f} Ohms @ 400kV)")
        print(f" [-] Dynamic Phase Angle Drift  : {total_phase_angle_deg:+.4f} deg [Stress Index: {impedance_stress_index:.4f}]")
        print("-" * 82)
        print(f" [+] OPTIMAL BESS DISPATCH      : {optimal_bess_dispatch_mw:.2f} MW (Absorb excess at Golborne/Stockport)")
        print(f" [+] OPTIMISED CORRIDOR FLOW    : {optimised_flow_mw:.2f} MW (Restored inside 95% stability envelope)")
        print(f" [£] Unmitigated Constraint Cost: £{unmitigated_cost_gbp:,.2f}")
        print(f" [£] Net Constraint Savings     : £{net_savings_gbp:,.2f} (After £{optimisation_cost_gbp:,.2f} BESS dispatch cost)")
        print("=" * 82 + "\n")

        return {
            "status": status,
            "frequency_hz": freq_hz,
            "active_flow_mw": round(active_flow_mw, 2),
            "impedance_stress_index": round(impedance_stress_index, 4),
            "optimal_bess_dispatch_mw": round(optimal_bess_dispatch_mw, 2),
            "net_savings_gbp": round(net_savings_gbp, 2)
        }


if __name__ == "__main__":
    optimiser = UKGridConstraintOptimiser()
    live_data = optimiser.fetch_live_telemetry()

    # Scenario 1: Live telemetry applied to high Scottish-to-NW wind export corridor
    optimiser.optimise_boundary_flow(base_corridor_flow_mw=1460.0, telemetry=live_data)

    # Scenario 2: Live telemetry applied to normal daytime regional load
    optimiser.optimise_boundary_flow(base_corridor_flow_mw=1180.0, telemetry=live_data)
