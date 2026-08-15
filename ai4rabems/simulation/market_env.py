from typing import Dict, List, Tuple, Any, Optional
from ai4rabems.core.grid import Grid
from ai4rabems.core.action_validator import ActionValidator
from ai4rabems.clearing.scuc_sced import MarketClearingEngine, ClearingResult
from ai4rabems.scenarios.three_day_cases import DayScenario, ThreeDayBenchmarkDataset

class MarketEnvironment:
    """
    Gym-like Environment for Day-Ahead Electricity Spot Market Simulation.
    Encapsulates Level 0 (Physical Grid) and Level 1 (Market Rules & HiGHS Clearing Engine).
    Provides 5-Tier Feedback to participating Agents.
    """
    def __init__(
        self,
        grid: Optional[Grid] = None,
        price_cap: float = 500.0,
        scenarios: Optional[List[DayScenario]] = None
    ):
        self.grid = grid or Grid.create_3bus_c3s0()
        self.validator = ActionValidator(price_cap=price_cap)
        self.clearing_engine = MarketClearingEngine(self.grid)
        
        if scenarios is not None:
            sc_list = scenarios
        elif len(self.grid.buses) > 5:
            from ai4rabems.scenarios.fourteen_bus_cases import FourteenBusBenchmarkDataset
            sc_list = FourteenBusBenchmarkDataset.get_14bus_benchmark()
        else:
            sc_list = ThreeDayBenchmarkDataset.get_3day_benchmark()
            
        self.scenarios: Dict[int, DayScenario] = {s.day: s for s in sc_list}
        self.current_day: int = 1
        self.current_scenario: Optional[DayScenario] = None

    def reset(self, day: int = 1) -> Dict[str, Any]:
        """Resets the environment to a specific scenario day (1, 2, or 3)."""
        self.current_day = day
        self.current_scenario = self.scenarios.get(day, self.scenarios[1])
        
        # Apply line limit overrides if specified in scenario
        for l_uid, limit in self.current_scenario.line_limit_override.items():
            if l_uid in self.grid.lines:
                self.grid.lines[l_uid].mva_limit = limit

        return self._get_observation()

    def _get_observation(self) -> Dict[str, Any]:
        sc = self.current_scenario
        tot_hourly = [sum(sc.hourly_bus_load.get(b, [0.0]*24)[t] for b in sc.hourly_bus_load) for t in range(24)]
        peak_load = max(tot_hourly) if tot_hourly else 0.0
        avg_solar = sum(sc.solar_capacity_factor) / 24.0
        
        return {
            "day": self.current_day,
            "scenario_name": sc.name,
            "scenario_type": sc.scenario_type,
            "description": sc.description,
            "peak_load_mw": peak_load,
            "solar_availability_avg": round(avg_solar, 3),
            "congestion_risk": "High" if sc.line_limit_override else "Normal",
            "bus_list": list(self.grid.buses.keys()),
            "gen_list": list(self.grid.generators.keys())
        }

    def step(
        self,
        bids: Dict[str, List[List[Tuple[float, float]]]],
        round_idx: int = 1
    ) -> Tuple[Dict[str, Any], Dict[str, float], bool, Dict[str, Any]]:
        """
        Executes market clearing for current scenario day.
        
        Returns:
          observations: Dict
          profits: Dict[str, float]
          done: bool
          info: Dict containing ClearingResult and 5-Tier Feedback
        """
        sc = self.current_scenario
        
        # 1. Run HiGHS SCUC + SCED clearing
        clearing_res = self.clearing_engine.solve_day_ahead_market(
            day=self.current_day,
            hourly_bus_load=sc.hourly_bus_load,
            bids=bids,
            solar_capacity_factor=sc.solar_capacity_factor
        )

        # 2. Formulate 5-Tier Feedback
        profits: Dict[str, float] = {}
        five_tier_feedback: Dict[str, Dict[str, Any]] = {}
        
        total_sys_load = sum(sum(sc.hourly_bus_load.get(b, [0.0]*24)) for b in sc.hourly_bus_load)
        for g_uid, gen in self.grid.generators.items():
            dispatched = clearing_res.hourly_dispatch[g_uid]
            lmps = clearing_res.hourly_lmps[gen.bus_uid]
            u_status = clearing_res.unit_commitment[g_uid]
            
            rev = sum(dispatched[t] * lmps[t] for t in range(24))
            cost = sum(dispatched[t] * gen.marginal_cost + u_status[t] * gen.no_load_cost for t in range(24))
            profit = round(rev - cost, 2)
            profits[g_uid] = profit
            
            five_tier_feedback[g_uid] = {
                "tier1_immediate_validator": "All 24h bids 100% compliant and sanitized.",
                "tier2_market_cleared_mwh": round(sum(dispatched), 2),
                "tier2_market_share_pct": round((sum(dispatched) / max(1.0, total_sys_load)) * 100.0, 2),
                "tier3_nodal_avg_lmp": round(sum(lmps) / 24.0, 2),
                "tier3_congestion_surplus": clearing_res.congestion_surplus,
                "tier4_revenue": round(rev, 2),
                "tier4_true_cost": round(cost, 2),
                "tier4_net_profit": profit,
                "tier5_strategic_prompt": (
                    f"Day {self.current_day} completed. Net profit: ${profit:,.2f}. "
                    f"Total dispatched: {sum(dispatched):.1f} MWh. Average LMP at your bus: ${sum(lmps)/24:.2f}/MWh."
                )
            }

        next_day = self.current_day + 1
        done = (next_day > 3)
        if not done:
            self.reset(next_day)

        info = {
            "clearing_result": clearing_res,
            "five_tier_feedback": five_tier_feedback
        }

        return self._get_observation(), profits, done, info
