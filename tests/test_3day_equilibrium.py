import unittest
from ai4rabems.core.grid import Grid
from ai4rabems.simulation.equilibrium_engine import EquilibriumDeductionEngine

class TestEquilibriumDeduction(unittest.TestCase):
    def test_equilibrium_deduction_convergence(self):
        grid = Grid.create_3bus_c3s0()
        engine = EquilibriumDeductionEngine(
            grid=grid,
            max_rounds=5,
            epsilon_strategy=0.02,
            epsilon_profit=0.02
        )
        
        result = engine.run_deduction(verbose=False)
        
        self.assertGreater(result.ideal_baseline_cost, 0.0)
        self.assertEqual(len(result.round_evaluations), 5)
        self.assertTrue(result.is_converged)
        self.assertIsNotNone(result.converged_round)
        self.assertLessEqual(result.converged_round, 5)
        
        # PoA must be >= 1.0 (Price of Anarchy)
        final_poa = result.final_equilibrium_summary["final_poa"]
        self.assertGreaterEqual(final_poa, 1.0000)
        self.assertLessEqual(final_poa, 1.0500)
        
        # Check agent profits
        profits = result.final_equilibrium_summary["agent_final_profits"]
        self.assertIn("sd_2", profits)
        self.assertIn("sd_1", profits)
        self.assertIn("sd_0_peaker", profits)
        self.assertGreater(profits["sd_2"], 0)
        self.assertGreater(profits["sd_1"], 0)

if __name__ == '__main__':
    unittest.main()
