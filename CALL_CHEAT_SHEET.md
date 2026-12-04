# SLB Resonant Systems — Intro Call & Meeting Cheat Sheet

## 1. The 60-Second Opener (Plain English)
> "I'm an independent developer based in Warrington. I noticed that Scotland-to-North-West power lines (the B6 boundary) constantly hit bottlenecks during windy weather, costing the grid millions in wind curtailment because batteries often react too late. So I built a lightweight Python tool that watches live Elexon 50 Hz frequency, live UK market prices, and NESO North West wind data, and calculates when batteries should start absorbing power early before the line hits its thermal limit."

## 2. The 3 Verified Numbers (If Asked How It Was Tested)
* **14-Day Live Telemetry Run (`4,031` intervals):** Ingested live Elexon 50 Hz frequency + NESO North West wind + **711 actual half-hourly Elexon settlement prices (`£46.84–£379.00/MWh`)** -> eliminated **100% of thermal redline breaches (`371 -> 0`)** and modelled **£3.49M** in avoided constraint costs.
* **Official NESO `SCOTEX` (B6) Data (`5,000` periods / 2,500 hrs):** Tested against real NESO boundary flow records -> reduced thermal breaches by **97.9% (`385 -> 8`)** and avoided **£3.22M**.
* **Nationwide GB Scalability (`19` Boundaries / `15,000` periods):** Proved the same 400 kV solver scales across all 19 Great Britain transmission gates (`-83.8%` breaches nationwide).

## 3. Questions for Dr Ioannis Paraskevas (Salford Energy House Labs — Grid Focus Only)
1. *"Right now my baseline corridor flow uses public NESO boundary datasets—do you have historical substation, smart-grid, or battery testbed telemetry we could run my solver against in shadow mode to see how it performs on real site data?"*
2. *"What are the biggest operational blind spots you see right now in how UK battery storage or local flexibility assets respond to grid frequency and constraint signals?"*
3. *"Are there any upcoming Salford / Innovate UK collaborative feasibility grants or SME knowledge-transfer schemes that would fit a stage-two validation pilot?"*

## 4. Questions for Stephen Slater & Paul Treloar (Sci-Tech Daresbury — Lead Grid, Mention Pipeline)
1. *"As a solo Warrington CleanTech founder with a working UK grid BESS prototype and empirical benchmark, what Innovate UK Business Growth or STFC Hartree Centre introductions would you recommend as my next step?"*
2. *(Optional mention at the end)*: *"While UK grid battery dispatch is my primary flagship product, the same lightweight telemetry architecture also powers early working prototypes I've built for Network Rail 25 kV catenary sag, NHS urgent care bed-flow forecasting, and River Mersey surge monitoring."*

## 5. Golden Rule for Technical Questions
* Never bluff—if asked about a layer you haven't built yet (e.g., live inverter State-of-Charge SCADA or AC power-flow harmonics), say: *"I haven't modelled that layer yet because I wanted to validate the core frequency and price dispatch first—how would you recommend approaching that?"*
