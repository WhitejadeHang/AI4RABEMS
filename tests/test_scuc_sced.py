import unittest
from ai4rabems.core.grid import Grid
from ai4rabems.clearing.scuc_sced import MarketClearingEngine
from ai4rabems.scenarios.three_day_cases import ThreeDayBenchmarkDataset

class TestClearingEngine(unittest.TestCase):
    def test_scuc_sced_clearing(self):
        grid = Grid.create_3bus_c3s0()
        engine = MarketClearingEngine(grid)
        scenarios = ThreeDayBenchmarkDataset.get_3day_benchmark()
        
        # Simple marginal cost bids
        bids = {}
        for g_uid, gen in grid.generators.items():
            step_mw = gen.p_max / 5.0
            g_bids_24h = []
            for h in range(24):
                curve = [(round(gen.marginal_cost * (0.9 + 0.05 * k), 2), round(step_mw, 2)) for k in range(1, 6)]
                g_bids_24h.append(curve)
            bids[g_uid] = g_bids_24h
            
        for sc in scenarios:
            res = engine.solve_day_ahead_market(
                day=sc.day,
                hourly_bus_load=sc.hourly_bus_load,
                bids=bids,
                solar_capacity_factor=sc.solar_capacity_factor
            )
            self.assertTrue(res.success)
            self.assertEqual(len(res.system_avg_lmp), 24)
            self.assertGreater(res.total_production_cost, 0.0)
            self.assertGreater(res.social_welfare, 0.0)
            
            # Power balance check
            for t in range(24):
                total_gen = sum(res.hourly_dispatch[g.uid][t] for g in grid.generators.values())
                total_load = sum(sc.hourly_bus_load[b.uid][t] for b in grid.buses.values())
                self.assertAlmostEqual(total_gen, total_load, delta=0.01)

if __name__ == '__main__':
    unittest.main()
