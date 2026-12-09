import urllib.request, json, csv, io

print("=== SLB RESONANT SYSTEMS — v3.0 EMPIRICAL B6 & NESO CONSTRAINT COST VALIDATOR ===")

# 1. Fetch ALL rows from NESO Network Congestion Actual (B6_Actual & B6_Forecast)
base_api = "https://" + "api.neso." + "energy/api/3/action/"
all_cong = []
offset = 0
while True:
    url = f"{base_api}datastore_search?limit=5000&offset={offset}&resource_id=aa9d4303-b7ec-4881-be07-16bad8824ab6"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "SLB-Resonance/3.0"}), timeout=25) as r:
        res = json.loads(r.read().decode())["result"]
        recs = res["records"]
        all_cong.extend(recs)
        if len(all_cong) >= res["total"] or not recs:
            break
        offset += 5000

# Deduplicate by Data Date (keeping latest Publication Date)
by_date = {}
for row in all_cong:
    d = row.get("Data Date")
    if d and row.get("B6_Actual") is not None:
        if d not in by_date or str(row.get("Publication Date", "")) > str(by_date[d].get("Publication Date", "")):
            by_date[d] = row

# 2. Fetch Official NESO Constraint Breakdown Costs and Volume (2025-26 & 2026-27)
cb_by_date = {}
with urllib.request.urlopen(urllib.request.Request(base_api + "package_show?id=constraint-breakdown", headers={"User-Agent": "SLB-Resonance/3.0"}), timeout=20) as r:
    resources = json.loads(r.read().decode())["result"]["resources"][-2:]
    for res in resources:
        with urllib.request.urlopen(urllib.request.Request(res["url"], headers={"User-Agent": "SLB-Resonance/3.0"}), timeout=25) as r2:
            reader = csv.DictReader(io.StringIO(r2.read().decode("utf-8", errors="replace")))
            for row in reader:
                d = row["Date"].strip()
                cb_by_date[d] = {
                    "thermal_cost": float(row["Thermal constraints cost"] or 0),
                    "total_cost": sum(float(row[k] or 0) for k in [
                        "Reducing largest loss cost", "Increasing system inertia cost",
                        "Voltage constraints cost", "Thermal constraints cost"
                    ]),
                    "thermal_vol": abs(float(row.get("Thermal constraints volume", 0) or 0))
                }

# 3. Simulate Scottish-Side Existing BESS Fleet (450 MW / 900 MWh, 2-hour, North of B6)
BESS_POWER_MW = 450.0
BESS_ENERGY_MWH = 900.0
SOC_MIN_MWH = 0.10 * BESS_ENERGY_MWH   # 90 MWh reserve floor
SOC_MAX_MWH = 0.90 * BESS_ENERGY_MWH   # 810 MWh ceiling (720 MWh usable swing)
RTE = 0.88                             # 88% AC-AC round-trip efficiency
DEG_COST_PER_MWH = 18.0                # £18/MWh throughput degradation
B6_LIMIT_MW = 6700.0                   # Official B6 thermal capability (Harker-Moffat)
B6_PROACTIVE_CHARGE_MW = 5000.0        # Proactive Scottish-side absorption threshold
B6_RELEASE_DISCHARGE_MW = 4500.0       # Safe cross-border discharge headroom threshold

soc_mwh = SOC_MIN_MWH
matched_days = 0
congested_days = 0
discharge_days = 0
total_neso_thermal_cost = 0.0
congested_neso_thermal_cost = 0.0
total_curtailed_vol_mwh = 0.0
total_absorbed_mwh = 0.0
total_discharged_mwh = 0.0
gross_avoided_cost = 0.0
total_deg_cost = 0.0
output_rows = []

for d in sorted(by_date.keys()):
    if d not in cb_by_date:
        continue
    matched_days += 1
    row = by_date[d]
    cb = cb_by_date[d]
    b6_act = float(row["B6_Actual"])
    b6_fc = float(row.get("B6_Forecast") or b6_act)
    peak_signal = max(b6_act, b6_fc)
    thermal_cost = cb["thermal_cost"]
    thermal_vol = cb["thermal_vol"]

    total_neso_thermal_cost += thermal_cost
    total_curtailed_vol_mwh += thermal_vol

    action = "STANDBY"
    charge_mwh = 0.0
    discharge_mwh = 0.0
    day_gross_saved = 0.0

    # Derive empirical NESO marginal thermal constraint price (£/MWh) when volume > 0, else conservative £65/MWh
    neso_marginal_price = (thermal_cost / thermal_vol) if (thermal_vol > 100 and thermal_cost > 0) else 65.0
    neso_marginal_price = min(max(neso_marginal_price, 40.0), 180.0)

    # Phase A: High B6 transfer -> Scottish-side BESS charges ahead of bottleneck
    if peak_signal >= B6_PROACTIVE_CHARGE_MW and soc_mwh < SOC_MAX_MWH:
        congested_days += 1
        congested_neso_thermal_cost += thermal_cost
        headroom_mwh = SOC_MAX_MWH - soc_mwh
        # Up to 1.6 hours effective peak absorption window per congested day
        desired_charge = min(BESS_POWER_MW * 1.6, headroom_mwh / (RTE ** 0.5))
        stored_gain = desired_charge * (RTE ** 0.5)
        soc_mwh += stored_gain
        charge_mwh = desired_charge
        total_absorbed_mwh += charge_mwh
        day_gross_saved = charge_mwh * neso_marginal_price
        gross_avoided_cost += day_gross_saved
        action = "CHARGE_SCOTTISH_BESS"

    # Phase B: Low B6 transfer (< 4,500 MW) -> Discharge stored energy south across B6
    elif b6_act <= B6_RELEASE_DISCHARGE_MW and soc_mwh > SOC_MIN_MWH:
        discharge_days += 1
        available_stored = soc_mwh - SOC_MIN_MWH
        released = min(BESS_POWER_MW * 1.6, available_stored * (RTE ** 0.5))
        soc_mwh -= released / (RTE ** 0.5)
        discharge_mwh = released
        total_discharged_mwh += discharge_mwh
        action = "DISCHARGE_TO_GB_GRID"

    day_deg = (charge_mwh + discharge_mwh) * DEG_COST_PER_MWH
    total_deg_cost += day_deg

    output_rows.append({
        "date": d,
        "b6_actual_mw": round(b6_act, 1),
        "b6_forecast_mw": round(b6_fc, 1),
        "b6_capability_mw": B6_LIMIT_MW,
        "neso_thermal_cost_gbp": round(thermal_cost, 2),
        "neso_thermal_vol_mwh": round(thermal_vol, 1),
        "action": action,
        "bess_charge_mwh": round(charge_mwh, 1),
        "bess_discharge_mwh": round(discharge_mwh, 1),
        "soc_end_mwh": round(soc_mwh, 1),
        "soc_pct": round((soc_mwh / BESS_ENERGY_MWH) * 100, 1),
        "gross_avoided_cost_gbp": round(day_gross_saved, 2),
        "degradation_cost_gbp": round(day_deg, 2),
        "net_saving_gbp": round(day_gross_saved - day_deg, 2)
    })

net_savings = gross_avoided_cost - total_deg_cost
full_cycles = (total_absorbed_mwh + total_discharged_mwh) / (2.0 * BESS_ENERGY_MWH)

with open("b6_empirical_v3_log.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=list(output_rows[0].keys()))
    writer.writeheader()
    writer.writerows(output_rows)

print(f"Matched Empirical Days:         {matched_days} ({output_rows[0]['date']} to {output_rows[-1]['date']})")
print(f"Total NESO Thermal Cost:        £{total_neso_thermal_cost:,.2f}")
print(f"Congested B6 Days (>=5000 MW):  {congested_days} days (NESO Thermal Cost: £{congested_neso_thermal_cost:,.2f})")
print(f"Grid Discharge Days (<=4500 MW):{discharge_days} days")
print(f"Scottish BESS Absorbed:         {total_absorbed_mwh:,.1f} MWh")
print(f"Scottish BESS Discharged:       {total_discharged_mwh:,.1f} MWh (Final SoC: {soc_mwh:.1f}/{BESS_ENERGY_MWH:.0f} MWh)")
print(f"Equivalent Full Cycles:         {full_cycles:.1f} cycles (88% RTE, £18/MWh wear)")
print(f"Gross Avoided NESO Cost:        £{gross_avoided_cost:,.2f}")
print(f"Cycling Degradation Cost:       £{total_deg_cost:,.2f}")
print(f"NET EMPIRICAL SAVING (450MW):   £{net_savings:,.2f} (£0 new-build CapEx — existing Scottish BESS)")
print("[SAVED] b6_empirical_v3_log.csv")
