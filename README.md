# SLB Resonant Systems // UK Grid Constraint Optimiser (v2.0)

* **Developer / Principal:** Stuart Breakell | Location: Warrington, North West England, UK
* **Core Focus:** Real-Time Transmission Boundary Constraint Modelling & BESS Dispatch Optimisation
* **Status:** Active v2.0 Prototype (Live Elexon BMRS & NESO Telemetry Integrated)

---

## Overview: Proactive Boundary Management

Modern electrical grids face growing transmission bottlenecks as variable renewable generation (such as Scottish and North West wind) scales faster than physical overhead line upgrades. On critical corridors like the **NESO B6 Boundary** (Scotland to North West England), phase-angle drift and thermal line limits force costly wind curtailment and balancing actions.

**SLB Resonant Systems** provides a lightweight, real-time software engine that ingests live UK grid telemetry, models 400 kV per-unit (p.u.) transmission impedance stress, and computes the optimal Battery Energy Storage System (BESS) absorption dispatch required to keep corridor flows inside safe stability limits.

---

## Core Production Modules (v2.0)

* **`uk_grid_constraint_optimiser.py`** — Main 400 kV per-unit (p.u.) transmission solver (`Z_base = 160 Ohms`) targeting the B6 boundary and North West substations (Stockport / Golborne). Ingests live Elexon BMRS system frequency (`50.0000 Hz` target) and NESO Carbon Intensity regional wind share to calculate phase-angle drift, impedance stress index, optimal BESS MW dispatch, and avoided constraint surcharge savings (£).
* **`grid_dashboard_server.py`** — Zero-dependency interactive browser dashboard (`http://localhost:8080`) for live telemetry monitoring and corridor load stress-testing.
* **`uk_grid_constraint_optimiser_test.py`** — Automated Python `unittest` verification suite validating 400 kV per-unit constants, nominal stability thresholds, and redline breach savings logic.
* **`grid_telemetry_logger.py`** — Continuous 5-minute empirical validation logger recording live UK grid frequency, North West wind share, and BESS dispatch decisions to CSV.

---

## Quick Start & Verification

### 1. Run Automated Engineering Unit Tests
Verify core per-unit constants and boundary dispatch calculations:
```bash
python3 uk_grid_constraint_optimiser_test.py
```

### 2. Run Live Telemetry CLI Scorecard
Pull live Elexon 50 Hz frequency and North West England generation mix into the solver:
```bash
python3 uk_grid_constraint_optimiser.py
```

### 3. Launch Interactive Browser Dashboard
Start the local web server and open **`http://localhost:8080`** in any browser:
```bash
python3 grid_dashboard_server.py
```

---

## Experimental R&D Archive (`v1.x` Prototypes)

Alongside the v2.0 UK Grid Constraint Optimiser, this repository retains early-stage conceptual research scripts across auxiliary domains:
* **Thermal & Conductor Modelling (`trisolaris_*`, `salford_validation_solver.py`):** Early parametric scripts exploring ACSR conductor reactance and thermal sag profiles.
* **Hydraulic & Acoustic Simulations (`neptune_*`, `echo_*`, `helios_*`):** Conceptual wave-damping and signal-processing sandbox scripts.
* **Resource Allocation Prototypes (`vulcan_*`):** Experimental queue-balancing and capacity-routing models.

---

## Commercial & Technical Enquiries

For technical evaluation, testbed collaboration, or commercial licensing enquiries:
* **Contact:** `stuart@slbresonantsystems.com`
* **Location:** Warrington, North West England, UK

*Proprietary software and mathematical models © Stuart Breakell / SLB Resonant Systems. See `LICENSE.md` and `COMMERCIAL_ENGAGEMENT.md` for evaluation and licensing terms.*
