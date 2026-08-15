import unittest
from ai4rabems.core.grid import Generator
from ai4rabems.core.action_validator import ActionValidator

class TestActionValidator(unittest.TestCase):
    def test_action_validator_guardrails(self):
        validator = ActionValidator(price_cap=500.0, price_floor=0.0)
        gen = Generator(
            uid="test_gen",
            bus_uid="bus_1",
            gen_type="Coal",
            p_min=5.0,
            p_max=50.0,
            ramp_up=50.0,
            ramp_down=50.0,
            marginal_cost=25.0
        )
        
        # 1. Test normal legal bid
        legal_bid = [(25.0, 10.0), (30.0, 10.0), (35.0, 10.0), (40.0, 10.0), (45.0, 10.0)]
        sanitized, violations = validator.validate_and_sanitize_bid(gen, legal_bid, hour=0, day=1)
        self.assertEqual(len(violations), 0)
        self.assertEqual(sanitized, legal_bid)
        
        # 2. Test price cap breach
        illegal_price_bid = [(600.0, 10.0), (700.0, 10.0)]
        sanitized, violations = validator.validate_and_sanitize_bid(gen, illegal_price_bid, hour=1, day=1)
        self.assertTrue(len(violations) > 0)
        self.assertTrue(all(p <= 500.0 for (p, q) in sanitized))
        
        # 3. Test capacity limit breach
        illegal_cap_bid = [(30.0, 40.0), (40.0, 40.0)]  # 80 MW > 50 MW
        sanitized, violations = validator.validate_and_sanitize_bid(gen, illegal_cap_bid, hour=2, day=1)
        self.assertTrue(len(violations) > 0)
        self.assertTrue(sum(q for (p, q) in sanitized) <= 50.0)
        
        # 4. Test monotonicity breach
        non_monotonic_bid = [(50.0, 10.0), (30.0, 10.0)]
        sanitized, violations = validator.validate_and_sanitize_bid(gen, non_monotonic_bid, hour=3, day=1)
        self.assertTrue(len(violations) > 0)
        self.assertTrue(sanitized[1][0] >= sanitized[0][0])

if __name__ == '__main__':
    unittest.main()
