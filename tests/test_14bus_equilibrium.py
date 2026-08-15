import unittest
from ai4rabems.core.grid import Grid
from ai4rabems.scenarios.fourteen_bus_cases import FourteenBusBenchmarkDataset
from ai4rabems.simulation.market_env import MarketEnvironment
from ai4rabems.simulation.equilibrium_engine import EquilibriumDeductionEngine

class Test14BusEquilibrium(unittest.TestCase):
    def setUp(self):
        self.grid = Grid.create_14bus_system()

    def test_14bus_grid_structure(self):
        self.assertEqual(len(self.grid.buses), 14)
        self.assertEqual(len(self.grid.lines), 20)
        self.assertEqual(len(self.grid.generators), 6)
        
        # Check generator types
        gen_types = {g.gen_type for g in self.grid.generators.values()}
        self.assertTrue({"Coal", "Gas", "Solar", "Wind", "Storage"}.issubset(gen_types))

    def test_14bus_scenarios(self):
        scenarios = FourteenBusBenchmarkDataset.get_14bus_benchmark()
        self.assertEqual(len(scenarios), 3)
        self.assertEqual(scenarios[0].day, 1)
        self.assertEqual(scenarios[1].day, 2)
        self.assertEqual(scenarios[2].day, 3)

    def test_14bus_market_environment_step(self):
        env = MarketEnvironment(grid=self.grid)
        obs = env.reset(day=1)
        self.assertEqual(obs["day"], 1)
        self.assertEqual(len(obs["bus_list"]), 14)
        self.assertEqual(len(obs["gen_list"]), 6)

        # Generate sample bids
        bids = {}
        for uid, gen in self.grid.generators.items():
            step_mw = gen.p_max / 5.0
            bids[uid] = [[(round(gen.marginal_cost * 1.05, 2), round(step_mw, 2)) for _ in range(5)] for _ in range(24)]

        next_obs, profits, done, info = env.step(bids, round_idx=1)
        self.assertTrue(info["clearing_result"].success)
        self.assertEqual(len(profits), 6)

    def test_14bus_equilibrium_deduction(self):
        engine = EquilibriumDeductionEngine(
            grid=self.grid,
            max_rounds=3,
            epsilon_strategy=0.05,
            epsilon_profit=0.05
        )
        res = engine.run_deduction(verbose=False)
        self.assertEqual(res.total_rounds, 3)
        self.assertTrue(res.final_equilibrium_summary["final_poa"] > 0)
        self.assertEqual(len(res.final_equilibrium_summary["agent_final_profits"]), 6)

if __name__ == '__main__':
    unittest.main()
