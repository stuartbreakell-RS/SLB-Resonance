# SLB Resonant Systems — v3.0 Empirical B6 & NESO Constraint Cost Benchmark

## Overview & Methodology Updates
Following technical peer-review feedback, **v3.0 (`b6_empirical_v3_validator.py`)** validates SLB Resonant Systems' proactive dispatch logic strictly against **official NESO measured boundary flows and published constraint management costs**:

1. **Official NESO Measured B6 Flows (`B6_Actual` & `B6_Forecast`):** Sourced directly from NESO's *Operational Transparency Forum – Network Congestion Actual & Forecast* dataset (`aa9d4303-b7ec-4881-be07-16bad8824ab6`), evaluated against B6's **`6,700 MW`** thermal capability.
2. **Official NESO Published Constraint Costs (`constraint-breakdown`):** Sourced directly from NESO's *Constraint Breakdown Costs and Volume* (`2025-2026` & `2026-2027`), measuring avoided **Thermal Constraints Cost (£)** rather than national imbalance prices.
3. **Scottish-Side BESS Placement & Finite State-of-Charge (`SoC`) Cycling:** Models an existing **`450 MW / 900 MWh` (2-hour) Scottish BESS fleet** located **north of the B6 boundary**, enforcing strict `10%–90%` SoC bounds (`90 MWh` to `810 MWh`), active grid discharge when B6 flows drop (`<= 4,500 MW`), `88%` AC-AC round-trip efficiency, `£18/MWh` cycling degradation, and **£0 new-build CapEx** (pure software dispatch optimization of existing BESS assets).

## Empirical Results (`50` Matched NESO Days: `2025-12-26` to `2026-12-05`)

| Metric | Empirical Value | Notes |
| :--- | :--- | :--- |
| **Matched Official NESO Days** | `50 days` | `2025-12-26` to `2026-12-05` |
| **NESO Published Thermal Constraint Cost** | `£414,376,649.00` | Total across sample (`£70.85M` on peak B6 days `>= 5,000 MW`) |
| **Scottish BESS Wind Absorption (North of B6)** | `3,790.1 MWh` | Charged during high B6 transfer windows (`>= 5,000 MW`) |
| **Scottish BESS Controlled Grid Discharge** | `2,659.9 MWh` | Released when B6 headroom opened (`<= 4,500 MW`) |
| **Equivalent Full Cycles & Efficiency** | `3.6 cycles` | `88%` AC-AC round-trip efficiency; `SoC` bounded `10%–90%` |
| **Gross Avoided NESO Constraint Cost** | `£515,270.96` | Benchmarked against NESO empirical thermal constraint rates |
| **Battery Cycling Degradation (`£18/MWh`)** | `-£116,099.10` | Deducted across total charge + discharge throughput |
| **Net Empirical Saving (`450 MW` Existing BESS)** | **`£399,171.86`** | **`£0` new-build CapEx** (~`£2.91M/yr` annualized for 450 MW) |

## Reproducibility
* **Validator Script:** `b6_empirical_v3_validator.py` (Python 3.8+ standard library only)
* **Full Output Ledger:** `b6_empirical_v3_log.csv`
