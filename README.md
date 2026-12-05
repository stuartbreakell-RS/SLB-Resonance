# SLB Resonant Systems — UK Grid & Infrastructure Telemetry Suite

**Lightweight, deterministic Python telemetry and proactive dispatch software for Great Britain's power transmission network and critical infrastructure.**

* **Author:** Stuart Breakell | Independent Systems & Telemetry Developer (Warrington, Cheshire)
* **Executive Technical Brief:** [`SLB_B6_Executive_Brief.pdf`](SLB_B6_Executive_Brief.pdf)
* **Visual Telemetry Chart:** [`B6_EMPIRICAL_BENCHMARK_CHARTS.png`](B6_EMPIRICAL_BENCHMARK_CHARTS.png)

---

## 1. Flagship Engine: UK Power Grid & BESS Constraint Optimiser (`v2.1`)

Transmission bottlenecks across Great Britain's **B6 (`SCOTEX`)** Scotland–North West England corridor cost over £1 billion annually in wind curtailment and Balancing Mechanism actions. `uk_grid_constraint_optimiser.py` ingests live **Elexon BMRS 50 Hz system frequency**, **Elexon UK System Imbalance Prices (`£/MWh`)**, and **NESO North West wind generation** to compute 400 kV per-unit (`Z_base = 160 Ω`) impedance stress and coordinate proactive Battery Energy Storage System (BESS) absorption ahead of thermal redline saturation.

### Verified Empirical & Official NESO Benchmarks
1. **14-Day Live Telemetry Run & Real Elexon Market Replay (`replay_14day_real_prices.py`):**
   * **Window:** 4,031 continuous 5-minute intervals (335.8 hours) paired with **711 actual half-hourly Elexon BMRS System Imbalance Prices (`£46.84–£379.00/MWh`, mean `£197.48/MWh`)**.
   * **Result:** Eliminated **100% of hard thermal limit breaches (`371 -> 0`)**, delivered **`-312.39 MW` peak flow relief**, and demonstrated **`£3,494,872.89`** in net avoided constraint costs.
2. **Official NESO `SCOTEX` (B6) Boundary Replay (`benchmark_real_neso_b6_flows.py`):**
   * **Window:** **5,000 half-hourly settlement periods (2,500 hours)** of official NESO `Flow_MW` and `Limit_MW` records (`B6_OFFICIAL_NESO_FLOW_BENCHMARK.md`).
   * **Result:** Reduced unmitigated thermal limit breaches by **97.9% (`385 -> 8`)** and avoided **`£3,215,630.57`** in modelled constraint costs.
3. **Nationwide GB 19-Boundary Scalability (`benchmark_uk_wide_boundaries.py`):**
   * **Window:** **15,000 official NESO settlement periods** across all **19 Great Britain transmission boundaries** (`GB_NATIONWIDE_MULTI_BOUNDARY_BENCHMARK.md`).
   * **Result:** Reduced thermal breaches by **83.8% (`613 -> 99`)** nationwide and modelled **`£9,630,569.32`** in avoided balancing costs.

```bash
python3 uk_grid_constraint_optimiser.py
python3 replay_14day_real_prices.py
python3 benchmark_real_neso_b6_flows.py
python3 benchmark_uk_wide_boundaries.py
```

---

## 2. Grounded UK Infrastructure Telemetry Modules (`v2.0` Pure Python)

Using the same zero-dependency Python telemetry architecture, the repository includes three additional domain-specific infrastructure engines grounded in UK engineering standards and live public APIs:

| Module | Infrastructure Domain | Engineering Standard & Live Telemetry | Benchmark / Verification |
| :--- | :--- | :--- | :--- |
| **`chronos_catenary_telemetry.py`** | **25 kV Rail Overhead Line (OLE)** | **BS EN 50119 / Network Rail** `20.0 kN` contact wire tension, wave velocity (`136.7 m/s`), thermal sag & live **Warrington Bank Quay (WCML)** weather | [`benchmark_wcml_heatwave.py`](benchmark_wcml_heatwave.py) — Replayed July 2022 UK heatwave (`+820.9 mm` sag, automated `90/60 mph` ESR triggers) |
| **`vulcan_nhs_insulator.py`** | **NHS Urgent & Emergency Care** | **NHS England UEC SitRep** queueing model (`15-min` handover target, `85%` safe occupancy, `OPEL 1–4` triggers) + live Cheshire & Merseyside cold-surge telemetry | Models regional discharge-lounge releases & ambulance diverts across acute trusts |
| **`neptune_surge_stabilizer.py`** & **`triton_crane_jitter.py`** | **Water Surge & Port Crane Safety** | Live **UK Environment Agency** River Mersey / Warrington gauge levels & live **Port of Liverpool (Seaforth)** marine wind-shear (`40t` STS gantry crane deflection) | Logs continuous hydraulic gate actions (`neptune_fidelity_ledger.csv`) & storm-pin lockdowns |

---

## Quick Start & Reproducibility
All core modules require **Python 3.8+ standard library only** (`matplotlib` optional for regenerating charts):

```bash
python3 -m unittest uk_grid_constraint_optimiser_test.py
```

## Contact
* **Stuart Breakell** — Warrington, Cheshire, UK
* **LinkedIn:** [Stuart Breakell on LinkedIn](https://www.linkedin.com/in/stuart-breakell)
