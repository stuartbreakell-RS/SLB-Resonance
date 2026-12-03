#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // NHS URGENT & EMERGENCY CARE (UEC) FLOW & SURGE OPTIMISER (v2.0)
Models regional hospital bed occupancy, ambulance handover turnaround (15-min NHS England
target), OPEL escalation levels, and proactive discharge/diversion balancing across
Cheshire & Merseyside acute trusts using real-time meteorological winter-surge telemetry.
"""

import json
import urllib.request
from datetime import datetime, timezone


class NHSCapacityFlowOptimiser:
    def __init__(self):
        # Published NHS England Urgent & Emergency Care (UEC) Operational Benchmarks
        self.target_handover_mins = 15.0         # NHS Standard Contract ambulance handover target
        self.warn_handover_mins = 30.0           # Level 1 handover delay breach threshold
        self.crit_handover_mins = 60.0           # Level 2 critical ambulance handover breach
        self.safe_bed_occupancy_pct = 85.0       # Royal College of Emergency Medicine safe ceiling
        self.opel3_occupancy_pct = 92.0          # OPEL Level 3 (Major pressure) threshold
        self.opel4_occupancy_pct = 96.0          # OPEL Level 4 (Critical pressure) threshold
        self.est_cost_per_hour_delay_gbp = 145.0 # Estimated ambulance crew/vehicle lost-hour cost

    def fetch_cheshire_merseyside_temp(self, lat=53.3900, lon=-2.5970):
        """
        Fetches live ambient temperature (°C) for Warrington/Mersey corridor to quantify
        cold-weather respiratory & winter A&E admission surge pressure.
        """
        temp_c = 8.0
        source = "Baseline Seasonal Profile"
        try:
            base = "https://" + "api." + "open-meteo." + "com" + "/v1/forecast"
            url = f"{base}?latitude={lat}&longitude={lon}&current=temperature_2m"
            req = urllib.request.Request(url, headers={"User-Agent": "SLB-NHS-Flow/2.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                temp_c = float(data.get("current", {}).get("temperature_2m", temp_c))
                source = "Open-Meteo Live Cheshire & Merseyside Telemetry"
        except Exception:
            pass

        # Cold-weather surge multiplier (+2.5% A&E acuity intake per °C below 10°C)
        cold_delta = max(0.0, 10.0 - temp_c)
        winter_surge_factor = round(1.0 + (cold_delta * 0.025), 3)
        return {
            "ambient_temp_c": round(temp_c, 1),
            "winter_surge_factor": winter_surge_factor,
            "source": source
        }

    def evaluate_trust_network(self, trust_nodes, weather_ctx):
        """
        Evaluates bed saturation, predicted ambulance handover turnaround time, OPEL status,
        and calculates proactive discharge-lounge / inter-trust diversion relief.
        """
        surge = weather_ctx["winter_surge_factor"]
        results = []

        for trust_name, metrics in trust_nodes.items():
            total_beds = metrics["total_beds"]
            occupied_beds = metrics["occupied_beds"]
            inbound_ambulances_hr = metrics["inbound_ambulances_hr"] * surge
            baseline_handover_mins = metrics["baseline_handover_mins"]

            occ_pct = (occupied_beds / total_beds) * 100.0
            available_beds = max(0, total_beds - occupied_beds)

            # Queueing congestion delay when bed occupancy exceeds 85% safe ceiling
            over_85_pct = max(0.0, occ_pct - self.safe_bed_occupancy_pct)
            queue_penalty_mins = (over_85_pct ** 1.35) * 1.45 * (inbound_ambulances_hr / 10.0)
            predicted_handover_mins = round(baseline_handover_mins + queue_penalty_mins, 1)

            # Determine NHS OPEL Escalation Level
            if occ_pct >= self.opel4_occupancy_pct or predicted_handover_mins >= self.crit_handover_mins:
                opel_status = "OPEL 4 (CRITICAL)"
            elif occ_pct >= self.opel3_occupancy_pct or predicted_handover_mins >= self.warn_handover_mins:
                opel_status = "OPEL 3 (SEVERE)"
            elif occ_pct > self.safe_bed_occupancy_pct:
                opel_status = "OPEL 2 (MODERATE)"
            else:
                opel_status = "OPEL 1 (NORMAL)"

            # Proactive Relief Calculation: Discharge Lounge releases + Intelligent Ambulance Divert
            beds_to_release = 0
            ambulances_to_divert = 0
            mitigated_handover_mins = predicted_handover_mins

            if occ_pct > 88.0:
                target_occupied = int(total_beds * 0.88)
                beds_to_release = max(0, occupied_beds - target_occupied)

            if predicted_handover_mins > self.warn_handover_mins:
                ambulances_to_divert = max(1, round(inbound_ambulances_hr * 0.25))
                new_occ_pct = ((occupied_beds - beds_to_release) / total_beds) * 100.0
                new_over_85 = max(0.0, new_occ_pct - self.safe_bed_occupancy_pct)
                new_inbound = max(1.0, inbound_ambulances_hr - ambulances_to_divert)
                mitigated_handover_mins = round(
                    baseline_handover_mins + (new_over_85 ** 1.35) * 1.45 * (new_inbound / 10.0), 1
                )

            mins_saved_per_amb = max(0.0, predicted_handover_mins - mitigated_handover_mins)
            hourly_value_gbp = round(
                (mins_saved_per_amb / 60.0) * inbound_ambulances_hr * self.est_cost_per_hour_delay_gbp, 2
            )

            results.append({
                "trust": trust_name,
                "occ_pct": round(occ_pct, 1),
                "available_beds": available_beds,
                "inbound_hr": round(inbound_ambulances_hr, 1),
                "opel": opel_status,
                "unmitigated_handover_mins": predicted_handover_mins,
                "mitigated_handover_mins": mitigated_handover_mins,
                "beds_to_release": beds_to_release,
                "ambulances_to_divert": ambulances_to_divert,
                "hourly_value_gbp": hourly_value_gbp
            })

        return results


def run_nhs_network_simulation():
    optimiser = NHSCapacityFlowOptimiser()
    wx = optimiser.fetch_cheshire_merseyside_temp()

    # Representative Cheshire & Merseyside Acute Trust Profiles (NHS England SitRep scale)
    trust_nodes = {
        "Warrington & Halton District": {
            "total_beds": 520,
            "occupied_beds": 484,        # 93.1% occupancy (winter surge)
            "inbound_ambulances_hr": 8.0,
            "baseline_handover_mins": 16.0
        },
        "Mersey Regional Acute Hub": {
            "total_beds": 980,
            "occupied_beds": 936,        # 95.5% occupancy (OPEL 4 pressure)
            "inbound_ambulances_hr": 16.0,
            "baseline_handover_mins": 18.0
        },
        "Cheshire East General": {
            "total_beds": 460,
            "occupied_beds": 386,        # 83.9% occupancy (spare capacity available)
            "inbound_ambulances_hr": 6.0,
            "baseline_handover_mins": 14.0
        }
    }

    report = optimiser.evaluate_trust_network(trust_nodes, wx)

    print("\n" + "=" * 86)
    print(" 🏥 SLB RESONANT SYSTEMS // NHS URGENT & EMERGENCY CARE FLOW OPTIMISER (v2.0)")
    print("=" * 86)
    print(f" Telemetry Context : {wx['source']} ({wx['ambient_temp_c']}°C | Surge Factor: {wx['winter_surge_factor']}x)")
    print(f" NHS Target        : <= {optimiser.target_handover_mins:.0f} min Ambulance Handover | <= {optimiser.safe_bed_occupancy_pct:.0f}% Safe Bed Occupancy")
    print("-" * 86)

    total_hourly_savings = 0.0
    for r in report:
        total_hourly_savings += r["hourly_value_gbp"]
        print(f" TRUST : {r['trust']} [{r['opel']}]")
        print(f"   Bed Occupancy : {r['occ_pct']}% ({r['available_beds']} beds free) | Inbound: {r['inbound_hr']} amb/hr")
        print(f"   Handover Time : {r['unmitigated_handover_mins']} mins (Unmitigated)  -->  {r['mitigated_handover_mins']} mins (Proactive Relief)")
        print(f"   Action Plan   : Release {r['beds_to_release']} discharge-lounge beds | Divert {r['ambulances_to_divert']} amb/hr to Cheshire East")
        print(f"   Crew Capacity : £{r['hourly_value_gbp']:,.2f}/hr ambulance turnaround value recovered")
        print("-" * 86)

    print(f" TOTAL REGIONAL TURNAROUND VALUE RECOVERED : £{total_hourly_savings:,.2f}/hr (£{total_hourly_savings * 24:,.2f}/day)")
    print("=" * 86 + "\n")


if __name__ == "__main__":
    run_nhs_network_simulation()
