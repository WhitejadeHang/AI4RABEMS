import time
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field

from ai4rabems.core.grid import Grid
from ai4rabems.simulation.market_env import MarketEnvironment
from ai4rabems.agents.personas import (
    StateOwnedBaseLoadAgent,
    RenewableGreenAgent,
    PeakingArbitrageAgent,
    CCGTGasMerchantAgent,
    WindGreenAgent,
    StorageVPPAgent,
    FixedCostAgent
)
from ai4rabems.agents.base_agent import BaseMarketAgent
from ai4rabems.metrics.evaluator import MarketMetricsEvaluator, RoundEvaluationResult

@dataclass
class SimulationResult:
    total_rounds: int
    converged_round: Optional[int]
    is_converged: bool
    ideal_baseline_cost: float
    round_evaluations: List[RoundEvaluationResult]
    final_equilibrium_summary: Dict[str, Any]
    daily_clearing_history: List[Dict[str, Any]]

class EquilibriumDeductionEngine:
    """
    Orchestrates the multi-round iterative game-theoretic simulation
    until the participating heterogeneous agents converge to an epsilon-Nash Equilibrium.
    Supports 3-Node, 14-Node, and arbitrary power grids.
    """
    def __init__(
        self,
        grid: Optional[Grid] = None,
        max_rounds: int = 6,
        epsilon_strategy: float = 0.02,
        epsilon_profit: float = 0.02
    ):
        self.grid = grid or Grid.create_3bus_c3s0()
        self.max_rounds = max_rounds
        self.epsilon_strategy = epsilon_strategy
        self.epsilon_profit = epsilon_profit

    def _create_agents(self) -> Dict[str, BaseMarketAgent]:
        """Creates grounded heterogeneous persona agents adapted to the grid topology."""
        g_map = self.grid.generators
        agents: Dict[str, BaseMarketAgent] = {}
        
        for uid, gen in g_map.items():
            if gen.gen_type == "Coal":
                agents[uid] = StateOwnedBaseLoadAgent(generator=gen)
            elif gen.gen_type == "Solar":
                agents[uid] = RenewableGreenAgent(generator=gen)
            elif gen.gen_type == "Wind":
                agents[uid] = WindGreenAgent(generator=gen)
            elif gen.gen_type == "Storage":
                agents[uid] = StorageVPPAgent(generator=gen)
            elif gen.gen_type == "Gas" and gen.p_max >= 50.0:
                agents[uid] = CCGTGasMerchantAgent(generator=gen)
            else:  # Peaking Gas / VPP
                agents[uid] = PeakingArbitrageAgent(generator=gen)
                
        return agents

    def calculate_ideal_baseline(self) -> float:
        """
        Runs Reference 0 (Ideal Centralized Optimization) across 3 days
        with exact marginal cost bidding to determine theoretical lowest social cost.
        """
        env = MarketEnvironment(grid=self.grid)
        fixed_agents = {
            uid: FixedCostAgent(agent_id=f"Fixed_{uid}", generator=gen, fixed_markup=0.0)
            for uid, gen in self.grid.generators.items()
        }
        
        total_3day_cost = 0.0
        for day in [1, 2, 3]:
            obs = env.reset(day=day)
            bids = {uid: ag.decide_and_generate_bids(day=day, round_idx=0, observation=obs) for uid, ag in fixed_agents.items()}
            _, _, _, info = env.step(bids, round_idx=0)
            total_3day_cost += info['clearing_result'].total_production_cost
            
        return round(total_3day_cost, 2)

    def run_deduction(self, verbose: bool = True) -> SimulationResult:
        """
        Executes the full multi-round 3-day iterative equilibrium deduction.
        """
        t_start = time.time()
        ideal_cost = self.calculate_ideal_baseline()
        if verbose:
            print("="*75)
            print("  AI4RABEMS: 3-Node 3-Day Heterogeneous Agent Game Equilibrium Deduction")
            print(f"  Grounded Grid: {self.grid.name} (3 Buses, 3 Dispatchable Units)")
            print(f"  Reference 0 Ideal Central 3-Day Cost: ${ideal_cost:,.2f} (PoA = 1.0000)")
            print("="*75)

        agents = self._create_agents()
        evaluator = MarketMetricsEvaluator(ideal_centralized_3day_cost=ideal_cost)
        
        round_evals: List[RoundEvaluationResult] = []
        daily_history: List[Dict[str, Any]] = []
        
        converged_round: Optional[int] = None
        prev_strategies: Optional[Dict[str, Dict[str, Any]]] = None
        prev_profits: Optional[Dict[str, float]] = None

        for r in range(1, self.max_rounds + 1):
            if verbose:
                print(f"\n--- [Round {r}/{self.max_rounds} Game Iteration] ---")
                
            env = MarketEnvironment(grid=self.grid)
            round_daily_results = []
            
            for day in [1, 2, 3]:
                obs = env.reset(day=day)
                
                # 1. Agents generate 24h bids (Three-Brain Pipeline)
                bids = {}
                for uid, ag in agents.items():
                    bids[uid] = ag.decide_and_generate_bids(day=day, round_idx=r, observation=obs)
                    
                # 2. Market environment step (HiGHS Clearing + 5-Tier Feedback)
                _, profits, done, info = env.step(bids, round_idx=r)
                clearing_res = info['clearing_result']
                round_daily_results.append(clearing_res)
                
                # 3. Agents receive feedback & log to memory
                for uid, ag in agents.items():
                    ag.receive_feedback(
                        round_idx=r,
                        day=day,
                        hourly_dispatch=clearing_res.hourly_dispatch[uid],
                        hourly_lmps=clearing_res.hourly_lmps[ag.generator.bus_uid],
                        unit_commitment=clearing_res.unit_commitment[uid]
                    )
                    
                daily_history.append({
                    "round": r,
                    "day": day,
                    "scenario_name": env.scenarios[day].name,
                    "avg_lmp": round(sum(clearing_res.system_avg_lmp)/24.0, 2),
                    "total_cost": clearing_res.total_production_cost,
                    "social_welfare": clearing_res.social_welfare,
                    "profits": profits
                })
                
                if verbose:
                    d_lmp = sum(clearing_res.system_avg_lmp)/24.0
                    print(f"  Day {day} ({env.scenarios[day].scenario_type:13s}) | Avg LMP: ${d_lmp:.2f}/MWh | Welfare: ${clearing_res.social_welfare:,.2f}")

            # Evaluate Round
            agent_memories = {uid: ag.memory for uid, ag in agents.items()}
            eval_res = evaluator.evaluate_round(
                round_idx=r,
                daily_results=round_daily_results,
                agent_memories=agent_memories,
                previous_strategies=prev_strategies,
                previous_profits=prev_profits,
                epsilon_strategy=self.epsilon_strategy,
                epsilon_profit=self.epsilon_profit
            )
            round_evals.append(eval_res)
            
            if verbose:
                print(f"  >> Round {r} Summary: PoA={eval_res.poa:.4f} | 3-Day Cost=${eval_res.total_3day_production_cost:,.2f} | StratDist={eval_res.strategy_distance:.4f} | ProfRelChg={eval_res.profit_relative_change*100:.2f}%")
                for uid, p in eval_res.agent_profits.items():
                    strat = agents[uid].latest_strategy
                    print(f"     * {agents[uid].persona_name[:24]:24s} | Profit: ${p:,.2f} (Margin: {eval_res.agent_profit_margins[uid]:.1f}%) | Markup: {strat.get('markup_factor',0):.3f}")

            # Check convergence
            if eval_res.is_converged_nash and converged_round is None:
                converged_round = r
                if verbose:
                    print(f"\n  [SUCCESS] Agents reached stable epsilon-Nash Equilibrium at Round {r}!")

            # Update previous round tracking
            prev_strategies = {uid: agents[uid].latest_strategy for uid in agents.keys()}
            prev_profits = eval_res.agent_profits

        # Final Equilibrium Summary
        final_eval = round_evals[-1]
        final_summary = {
            "converged_at_round": converged_round,
            "is_converged": (converged_round is not None),
            "final_poa": final_eval.poa,
            "final_3day_social_welfare": final_eval.total_3day_social_welfare,
            "final_3day_production_cost": final_eval.total_3day_production_cost,
            "ideal_centralized_cost": ideal_cost,
            "final_avg_lmp": final_eval.avg_system_lmp,
            "final_hhi": final_eval.hhi,
            "agent_final_profits": final_eval.agent_profits,
            "agent_final_margins": final_eval.agent_profit_margins,
            "agent_final_strategies": {uid: agents[uid].latest_strategy for uid in agents.keys()},
            "elapsed_seconds": round(time.time() - t_start, 3)
        }

        return SimulationResult(
            total_rounds=self.max_rounds,
            converged_round=converged_round,
            is_converged=(converged_round is not None),
            ideal_baseline_cost=ideal_cost,
            round_evaluations=round_evals,
            final_equilibrium_summary=final_summary,
            daily_clearing_history=daily_history
        )
