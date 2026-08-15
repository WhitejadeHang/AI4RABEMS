import numpy as np
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field
from ai4rabems.clearing.scuc_sced import ClearingResult

@dataclass
class RoundEvaluationResult:
    round_idx: int
    total_3day_production_cost: float
    total_3day_payment: float
    total_3day_social_welfare: float
    poa: float  # Price of Anarchy
    hhi: float  # Herfindahl-Hirschman Index
    avg_system_lmp: float
    lmp_volatility: float  # std dev
    violations_count: int
    agent_profits: Dict[str, float]
    agent_cleared_mwh: Dict[str, float]
    agent_profit_margins: Dict[str, float]  # profit / cost
    strategy_distance: float  # L1 distance to previous round
    profit_relative_change: float
    is_converged_nash: bool

class MarketMetricsEvaluator:
    """
    Evaluates market economic efficiency, game-theoretic convergence,
    and market structure metrics across simulation rounds.
    """
    def __init__(self, ideal_centralized_3day_cost: Optional[float] = None):
        self.ideal_centralized_3day_cost = ideal_centralized_3day_cost

    def evaluate_round(
        self,
        round_idx: int,
        daily_results: List[ClearingResult],
        agent_memories: Dict[str, List[Any]],
        previous_strategies: Optional[Dict[str, Dict[str, Any]]] = None,
        previous_profits: Optional[Dict[str, float]] = None,
        epsilon_strategy: float = 0.02,
        epsilon_profit: float = 0.02
    ) -> RoundEvaluationResult:
        """
        Computes comprehensive evaluation metrics across 3 days of simulation for a given round.
        """
        tot_cost = sum(r.total_production_cost for r in daily_results)
        tot_payment = sum(r.total_payment for r in daily_results)
        tot_welfare = sum(r.social_welfare for r in daily_results)
        
        # All 72 hours of system average LMPs
        all_lmps = [lmp for r in daily_results for lmp in r.system_avg_lmp]
        avg_lmp = float(np.mean(all_lmps)) if all_lmps else 0.0
        std_lmp = float(np.std(all_lmps)) if all_lmps else 0.0

        # PoA (Price of Anarchy) = Agent Production Cost / Ideal Centralized Baseline Cost
        if self.ideal_centralized_3day_cost and self.ideal_centralized_3day_cost > 0:
            poa = round(tot_cost / self.ideal_centralized_3day_cost, 4)
        else:
            poa = 1.0000

        # Market shares & HHI across all 3 days
        gen_uids = list(daily_results[0].hourly_dispatch.keys())
        tot_gen_by_agent = {uid: sum(r.hourly_dispatch[uid][t] for r in daily_results for t in range(24)) for uid in gen_uids}
        total_gen_mwh = sum(tot_gen_by_agent.values())
        
        m_shares = [(tot_gen_by_agent[uid] / max(1.0, total_gen_mwh)) * 100.0 for uid in gen_uids]
        hhi = round(sum(s**2 for s in m_shares), 2)

        # Agent profits & profit margins
        agent_profits = {}
        agent_margins = {}
        for uid, mem_list in agent_memories.items():
            # Get latest 3 day records for this round
            r_records = [m for m in mem_list if m.round_idx == round_idx]
            p_sum = sum(m.profit for m in r_records)
            c_sum = sum(m.true_cost for m in r_records)
            agent_profits[uid] = round(p_sum, 2)
            agent_margins[uid] = round((p_sum / max(1.0, c_sum)) * 100.0, 2)

        # Game Convergence Metrics
        strategy_dist = 0.0
        profit_rel_change = 0.0
        
        if previous_strategies:
            for uid, prev_s in previous_strategies.items():
                cur_records = [m for m in agent_memories[uid] if m.round_idx == round_idx]
                if cur_records:
                    cur_s = cur_records[-1].strategy
                    d_markup = abs(cur_s.get('markup_factor', 0.0) - prev_s.get('markup_factor', 0.0))
                    d_withhold = abs(cur_s.get('withholding_factor', 0.0) - prev_s.get('withholding_factor', 0.0))
                    strategy_dist += (d_markup + d_withhold)
            strategy_dist = round(strategy_dist, 4)

        if previous_profits:
            rel_changes = []
            for uid, prev_p in previous_profits.items():
                cur_p = agent_profits.get(uid, 0.0)
                if abs(prev_p) > 1.0:
                    rel_changes.append(abs(cur_p - prev_p) / abs(prev_p))
            if rel_changes:
                profit_rel_change = round(float(np.mean(rel_changes)), 4)

        is_converged = False
        if round_idx > 1 and strategy_dist < epsilon_strategy and profit_rel_change < epsilon_profit:
            is_converged = True

        return RoundEvaluationResult(
            round_idx=round_idx,
            total_3day_production_cost=round(tot_cost, 2),
            total_3day_payment=round(tot_payment, 2),
            total_3day_social_welfare=round(tot_welfare, 2),
            poa=poa,
            hhi=hhi,
            avg_system_lmp=round(avg_lmp, 2),
            lmp_volatility=round(std_lmp, 2),
            violations_count=0,  # Guarded by ActionValidator
            agent_profits=agent_profits,
            agent_cleared_mwh={k: round(v, 2) for k, v in tot_gen_by_agent.items()},
            agent_profit_margins=agent_margins,
            strategy_distance=strategy_dist,
            profit_relative_change=profit_rel_change,
            is_converged_nash=is_converged
        )
