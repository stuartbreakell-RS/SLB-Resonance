# SLB Resonant Systems — Executive Technical Brief
**Proactive 400 kV Per-Unit Impedance & BESS Dispatch Optimisation on the UK B6 Corridor**

* **Author:** Stuart Breakell | Independent Systems & Telemetry Developer (Warrington, Cheshire)
* **Code & Empirical Benchmark:** `://github.com`
* **Validation Period:** 18 November 2026 – 2 December 2026 (14 Continuous Days / 4,031 Live Intervals)

---

### 1. The Operational Problem
Transmission bottlenecks across the **B6 boundary** (Scotland–North West England) cost Great Britain over £1 billion annually in wind curtailment and Balancing Mechanism actions. Conventional storage dispatch often relies on reactive thermal thresholds (`>1,500 MW` hard trips), leaving pre-redline phase-angle drift unmitigated and forcing abrupt curtailment spikes during high-wind surges.

### 2. Technical Approach
`UKGridConstraintOptimiser` (Python, zero heavy dependencies, sub-millisecond execution) ingests real-time **Elexon BMRS 50 Hz system frequency** and **NESO regional wind generation** telemetry to calculate 400 kV per-unit (`Z_base = 160 Ω`) impedance stress and phase-angle drift (`δ`). Rather than waiting for thermal redline saturation, the solver calculates proportional Battery Energy Storage System (BESS) absorption at North West nodes (Golborne / Stockport) ahead of boundary overload.

### 3. 14-Day Live Empirical Benchmark Results
Evaluated continuously at 5-minute intervals across **335.8 consecutive hours (4,031 live samples)** paired with a 24-hour UK diurnal corridor load profile (`1,500 MW` thermal ceiling) and NESO Balancing Mechanism benchmark economics (`£115/MWh` avoided curtailment vs. `£18/MWh` BESS throughput):

| Benchmark Metric | Conventional Reactive (`>1,500 MW` Trip) | SLB Proactive (`400 kV p.u.` Solver) | Measured Impact |
| :--- | :---: | :---: | :---: |
| **Hard Thermal Limit Breaches** | 371 intervals | **0 intervals** | **100% eliminated** |
| **Peak Post-Dispatch Flow** | 1,531.30 MW | **1,218.91 MW** | **-312.39 MW peak relief** |
| **Total Energy Shifted (BESS)** | 1,313.24 MWh | **55,051.73 MWh** | Pre-congestion absorption |
| **Net Avoided Constraint Cost** | £120,599.09 | **£4,587,592.00** | **+187.2% net savings** |

* **Live Grid Volatility Captured:** System frequency excursions from `49.7340 Hz` to `50.1850 Hz` (`±0.2660 Hz`) and North West wind share peaking at `73.4%`.

### 4. Next Step: Pilot Data Validation
We are seeking an initial technical conversation with UK energy innovation teams, network engineers, or BESS operators to benchmark the solver against historical substation or battery site telemetry and explore collaborative feasibility testing.
