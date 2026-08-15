from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass, field
from ai4rabems.core.grid import Generator
from ai4rabems.core.action_validator import ActionValidator
from ai4rabems.agents.llm_brain import LLMCognitiveBrain

@dataclass
class AgentMemoryItem:
    round_idx: int
    day: int
    profit: float
    revenue: float
    true_cost: float
    cleared_mwh: float
    cleared_ratio: float
    avg_received_lmp: float
    strategy: Dict[str, Any]
    reflection: str

class BaseMarketAgent:
    """
    Market Agent encapsulating the Three-Brain Decoupled Decision Framework:
      - Brain 1: LLM Cognitive Brain (Strategic reasoning & reflection)
      - Brain 2: Numerical Bid Curve Generator (Mapping strategy to 10-step/5-step bids)
      - Brain 3: Action Validator (Rule & physical constraint guardrail)
    """
    def __init__(
        self,
        agent_id: str,
        generator: Generator,
        persona_name: str = "Generic Market Agent",
        persona_prompt: str = "",
        brain1: Optional[LLMCognitiveBrain] = None,
        validator: Optional[ActionValidator] = None,
        num_bid_steps: int = 5
    ):
        self.agent_id = agent_id
        self.generator = generator
        self.persona_name = persona_name
        self.persona_prompt = persona_prompt
        self.brain1 = brain1 or LLMCognitiveBrain()
        self.validator = validator or ActionValidator()
        self.num_bid_steps = num_bid_steps
        
        self.memory: List[AgentMemoryItem] = []
        self.latest_strategy: Dict[str, Any] = {}

    def decide_and_generate_bids(
        self,
        day: int,
        round_idx: int,
        observation: Dict[str, Any]
    ) -> List[List[Tuple[float, float]]]:
        """
        Executes full Three-Brain bidding pipeline for 24 hours:
          1. Brain 1: Produce strategy JSON (markup_factor, withholding_factor)
          2. Brain 2: Map to piecewise curve [(P_k, Q_k)] for each hour
          3. Brain 3: Hard ActionValidator interception & sanitization
        """
        # --- Brain 1: Strategic Cognitive Reasoning ---
        memory_records = [
            {
                'round': m.round_idx,
                'day': m.day,
                'profit': m.profit,
                'cleared_ratio': m.cleared_ratio,
                'avg_lmp': m.avg_received_lmp
            }
            for m in self.memory
        ]
        
        strat = self.brain1.reason_strategy(
            agent_id=self.agent_id,
            persona_name=self.persona_name,
            persona_prompt=self.persona_prompt,
            day=day,
            round_idx=round_idx,
            observation=observation,
            memory_history=memory_records
        )
        self.latest_strategy = strat
        
        markup = float(strat.get('markup_factor', 0.05))
        withholding = float(strat.get('withholding_factor', 0.0))
        
        # --- Brain 2: Numerical 5-step / 10-step Bid Curve Mapping ---
        raw_24h_bids: List[List[Tuple[float, float]]] = []
        c_base = self.generator.marginal_cost
        p_max = self.generator.p_max
        
        # Effective capacity after strategic withholding
        effective_cap = max(self.generator.p_min, p_max * (1.0 - withholding))
        step_mw = effective_cap / float(self.num_bid_steps)
        
        for h in range(24):
            # Hourly time-of-day shaping factor
            tod_shaping = 1.0 + 0.10 * (1 if (9 <= h <= 12 or 17 <= h <= 21) else -0.05)
            
            hourly_curve = []
            for k in range(1, self.num_bid_steps + 1):
                step_mult = 0.85 + (0.30 / self.num_bid_steps) * k
                
                if self.generator.is_renewable:
                    # Renewable: base cost is $0/MWh; bid close to zero or small strategic margin
                    price = round((0.5 * k + 1.0) * (1.0 + markup * tod_shaping), 2)
                else:
                    # Thermal / Gas: markup based on marginal fuel cost
                    price = round(c_base * step_mult * (1.0 + markup * tod_shaping), 2)
                    
                hourly_curve.append((price, round(step_mw, 2)))
                
            raw_24h_bids.append(hourly_curve)
            
        # --- Brain 3: ActionValidator Hard Guardrail ---
        sanitized_24h_bids: List[List[Tuple[float, float]]] = []
        for h in range(24):
            sanitized_curve, _ = self.validator.validate_and_sanitize_bid(
                gen=self.generator,
                raw_bid_curve=raw_24h_bids[h],
                hour=h,
                day=day
            )
            sanitized_24h_bids.append(sanitized_curve)
            
        return sanitized_24h_bids

    def receive_feedback(
        self,
        round_idx: int,
        day: int,
        hourly_dispatch: List[float],
        hourly_lmps: List[float],
        unit_commitment: List[int]
    ) -> AgentMemoryItem:
        """
        Receives 5-Tier feedback from ISO market clearing, computes economic payoff,
        and logs reflection into Episodic memory.
        """
        hours = len(hourly_dispatch)
        total_rev = 0.0
        total_cost = 0.0
        total_mwh = sum(hourly_dispatch)
        max_possible_mwh = sum(self.generator.p_max * u for u in unit_commitment)
        
        for t in range(hours):
            p = hourly_dispatch[t]
            lmp = hourly_lmps[t]
            u = unit_commitment[t]
            
            total_rev += p * lmp
            total_cost += p * self.generator.marginal_cost + u * self.generator.no_load_cost
            
        profit = total_rev - total_cost
        cleared_ratio = (total_mwh / max(1.0, max_possible_mwh)) if max_possible_mwh > 0 else 0.0
        avg_received_lmp = (total_rev / total_mwh) if total_mwh > 0 else sum(hourly_lmps)/max(1, hours)
        
        item = AgentMemoryItem(
            round_idx=round_idx,
            day=day,
            profit=round(profit, 2),
            revenue=round(total_rev, 2),
            true_cost=round(total_cost, 2),
            cleared_mwh=round(total_mwh, 2),
            cleared_ratio=round(cleared_ratio, 4),
            avg_received_lmp=round(avg_received_lmp, 2),
            strategy=self.latest_strategy,
            reflection=self.latest_strategy.get('reflection_update', '')
        )
        self.memory.append(item)
        return item
