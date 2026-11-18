#!/usr/bin/env python3
"""
SLB RESONANT SYSTEMS // AUTOMATED ENGINEERING VERIFICATION SUITE
Validates 400kV per-unit impedance, B6 boundary limits, and BESS dispatch savings.
"""

import unittest
from uk_grid_constraint_optimiser import UKGridConstraintOptimiser


class TestUKGridConstraintOptimiser(unittest.TestCase):
    def setUp(self):
        self.optimiser = UKGridConstraintOptimiser()

    def test_400kv_per_unit_base_constants(self):
        """Verify Z_base = 160 Ohms and Stockport p.u. reactance."""
        self.assertAlmostEqual(self.optimiser.z_base_ohms, 160.0, places=4)
        self.assertAlmostEqual(self.optimiser.stockport_xl_pu, 0.03198, places=5)

    def test_nominal_grid_stability_zero_dispatch(self):
        """Under low load (800 MW) and exact 50.000 Hz, BESS dispatch must be 0 MW."""
        calm_telemetry = {
            "frequency_hz": 50.0000,
            "freq_deviation_hz": 0.0000,
            "freq_timestamp": "TEST-NOMINAL",
            "nw_wind_pct": 10.0,
            "nw_carbon_gco2": 50,
            "live_connected": False
        }
        result = self.optimiser.optimise_boundary_flow(800.0, calm_telemetry)
        self.assertEqual(result["status"], "NOMINAL REGIONAL SYSTEM STABILITY")
        self.assertEqual(result["optimal_bess_dispatch_mw"], 0.0)
        self.assertEqual(result["net_savings_gbp"], 0.0)

    def test_critical_redline_breach_triggers_bess_savings(self):
        """High flow (1520 MW) + high wind + frequency surge must trigger BESS savings."""
        surge_telemetry = {
            "frequency_hz": 50.1500,
            "freq_deviation_hz": 0.1500,
            "freq_timestamp": "TEST-SURGE",
            "nw_wind_pct": 45.0,
            "nw_carbon_gco2": 15,
            "live_connected": False
        }
        result = self.optimiser.optimise_boundary_flow(1520.0, surge_telemetry)
        self.assertEqual(result["status"], "CRITICAL BOUNDARY CONGESTION REDLINE BREACH")
        self.assertGreater(result["optimal_bess_dispatch_mw"], 0.0)
        self.assertGreater(result["net_savings_gbp"], 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
