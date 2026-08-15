import unittest
from ai4rabems.core.grid import Grid, Bus, Generator, Line

class TestGrid(unittest.TestCase):
    def test_3bus_grid_creation(self):
        grid = Grid.create_3bus_c3s0()
        self.assertEqual(len(grid.buses), 3)
        self.assertEqual(len(grid.generators), 3)
        self.assertEqual(len(grid.lines), 4)
        
        # Check buses
        self.assertIn("bus_0", grid.buses)
        self.assertIn("bus_1", grid.buses)
        self.assertIn("bus_2", grid.buses)
        self.assertTrue(grid.buses["bus_0"].is_load_bus)
        
        # Check generators
        gen_coal = grid.generators["sd_2"]
        self.assertEqual(gen_coal.gen_type, "Coal")
        self.assertEqual(gen_coal.p_max, 45.0)
        self.assertEqual(gen_coal.marginal_cost, 25.0)
        
        gen_solar = grid.generators["sd_1"]
        self.assertEqual(gen_solar.gen_type, "Solar")
        self.assertTrue(gen_solar.is_renewable)
        self.assertEqual(gen_solar.marginal_cost, 0.0)
        
        gen_peaker = grid.generators["sd_0_peaker"]
        self.assertEqual(gen_peaker.gen_type, "Gas")
        self.assertEqual(gen_peaker.p_max, 25.0)

if __name__ == '__main__':
    unittest.main()
