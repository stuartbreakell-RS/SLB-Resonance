#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // COMMERCIAL WEB DASHBOARD v2.0
Serves an interactive browser UI powered by live UK grid telemetry & UKGridConstraintOptimiser.
"""

import json
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from uk_grid_constraint_optimiser import UKGridConstraintOptimiser

optimiser = UKGridConstraintOptimiser()

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SLB Resonant Systems // UK Grid Constraint Optimiser</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0b111e; color: #e2e8f0; margin: 0; padding: 24px; }
  .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #1e293b; padding-bottom: 16px; margin-bottom: 24px; }
  .badge { background: #064e3b; color: #34d399; padding: 6px 12px; border-radius: 999px; font-size: 13px; font-weight: 600; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin-bottom: 24px; }
  .card { background: #131c31; border: 1px solid #1e293b; border-radius: 12px; padding: 20px; }
  .label { font-size: 12px; text-transform: uppercase; color: #94a3b8; letter-spacing: 0.05em; }
  .value { font-size: 28px; font-weight: 700; margin-top: 8px; color: #f8fafc; }
  .sub { font-size: 13px; color: #64748b; margin-top: 4px; }
  .controls { background: #131c31; border: 1px solid #1e293b; border-radius: 12px; padding: 20px; margin-bottom: 24px; }
  input[type=range] { width: 100%; margin: 12px 0; accent-color: #38bdf8; }
  .status-banner { padding: 16px 20px; border-radius: 10px; font-weight: 700; font-size: 16px; margin-bottom: 24px; }
  .nominal { background: #064e3b; color: #6ee7b7; border: 1px solid #059669; }
  .warning { background: #78350f; color: #fcd34d; border: 1px solid #d97706; }
  .critical { background: #7f1d1d; color: #fca5a5; border: 1px solid #dc2626; }
  button { background: #0284c7; color: white; border: none; padding: 10px 18px; border-radius: 8px; font-weight: 600; cursor: pointer; }
  button:hover { background: #0369a1; }
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1 style="margin:0; font-size:22px;">SLB RESONANT SYSTEMS // UK GRID CONSTRAINT OPTIMISER</h1>
      <div style="color:#94a3b8; font-size:14px; margin-top:4px;">B6 Boundary (Scotland &rarr; North West England) &bull; 400 kV Per-Unit Solver</div>
    </div>
    <span class="badge" id="liveBadge">LIVE TELEMETRY ACTIVE</span>
  </div>

  <div class="controls">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <label for="flowSlider" style="font-weight:600;">Simulated B6 Base Corridor Load: <span id="flowLabel" style="color:#38bdf8;">1420 MW</span></label>
      <button onclick="refreshTelemetry()">Refresh Live UK Grid Feed</button>
    </div>
    <input type="range" id="flowSlider" min="600" max="1750" step="10" value="1420" oninput="updateFlowLabel(this.value)" onchange="refreshTelemetry()">
  </div>

  <div id="statusBanner" class="status-banner nominal">Loading live grid telemetry...</div>

  <div class="grid">
    <div class="card">
      <div class="label">Live UK Grid Frequency</div>
      <div class="value" id="freqVal">-- Hz</div>
      <div class="sub" id="freqDev">Target: 50.0000 Hz</div>
    </div>
    <div class="card">
      <div class="label">NW England Wind Share</div>
      <div class="value" id="windVal">-- %</div>
      <div class="sub" id="carbonVal">Carbon Intensity: --</div>
    </div>
    <div class="card">
      <div class="label">Active B6 Corridor Flow</div>
      <div class="value" id="activeFlowVal">-- MW</div>
      <div class="sub" id="stressVal">Impedance Stress Index: --</div>
    </div>
    <div class="card">
      <div class="label">Optimal BESS Dispatch</div>
      <div class="value" style="color:#38bdf8;" id="bessVal">-- MW</div>
      <div class="sub">Golborne / Stockport 400 kV Node</div>
    </div>
    <div class="card">
      <div class="label">Net Constraint Savings</div>
      <div class="value" style="color:#34d399;" id="savingsVal">£--</div>
      <div class="sub">Avoided NESO Curtailment Surcharge</div>
    </div>
  </div>

<script>
function updateFlowLabel(val) {
  document.getElementById("flowLabel").innerText = val + " MW";
}

async function refreshTelemetry() {
  const baseFlow = document.getElementById("flowSlider").value;
  const res = await fetch("/api/optimise?flow=" + baseFlow);
  const data = await res.json();

  document.getElementById("freqVal").innerText = data.telemetry.frequency_hz.toFixed(4) + " Hz";
  const dev = data.telemetry.freq_deviation_hz;
  document.getElementById("freqDev").innerText = "Deviation: " + (dev >= 0 ? "+" : "") + dev.toFixed(4) + " Hz (" + data.telemetry.freq_timestamp + ")";
  document.getElementById("windVal").innerText = data.telemetry.nw_wind_pct.toFixed(1) + "%";
  document.getElementById("carbonVal").innerText = "Carbon Intensity: " + data.telemetry.nw_carbon_gco2 + " gCO2/kWh";

  document.getElementById("activeFlowVal").innerText = data.result.active_flow_mw.toFixed(1) + " MW";
  document.getElementById("stressVal").innerText = "Impedance Stress Index: " + data.result.impedance_stress_index.toFixed(4);
  document.getElementById("bessVal").innerText = data.result.optimal_bess_dispatch_mw.toFixed(2) + " MW";
  document.getElementById("savingsVal").innerText = "£" + data.result.net_savings_gbp.toLocaleString("en-GB", {minimumFractionDigits: 2, maximumFractionDigits: 2});

  const banner = document.getElementById("statusBanner");
  banner.innerText = "STATUS: " + data.result.status;
  banner.className = "status-banner " + (data.result.status.includes("CRITICAL") ? "critical" : (data.result.status.includes("WARNING") ? "warning" : "nominal"));
}

refreshTelemetry();
</script>
</body>
</html>
"""

class DashboardHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        if parsed_url.path == "/api/optimise":
            qs = urllib.parse.parse_qs(parsed_url.query)
            base_flow = float(qs.get("flow", ["1420"])[0])
            telemetry = optimiser.fetch_live_telemetry()
            result = optimiser.optimise_boundary_flow(base_flow, telemetry)
            payload = json.dumps({"telemetry": telemetry, "result": result}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    port = 8080
    print(f"\n🚀 SLB RESONANT SYSTEMS DASHBOARD LIVE AT: http://localhost:{port}")
    print("Press Ctrl+C in this terminal to stop the server.\n")
    HTTPServer(("127.0.0.1", port), DashboardHandler).serve_forever()
