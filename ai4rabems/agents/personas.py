from typing import Optional
from ai4rabems.core.grid import Generator
from ai4rabems.core.action_validator import ActionValidator
from ai4rabems.agents.base_agent import BaseMarketAgent
from ai4rabems.agents.llm_brain import LLMCognitiveBrain

class StateOwnedBaseLoadAgent(BaseMarketAgent):
    """
    Agent 1: State-Owned Base-load Thermal Generator (sd_2 @ bus_1)
    
    Data Grounding:
      - Node: bus_1 (230 kV Main High-Voltage Hub)
      - Capacity: Pmin = 5.0 MW, Pmax = 45.0 MW
      - Economics: Base Cost = $25.0/MWh, No-load = $80.0/h, Startup = $120.0
      - Persona: Risk-averse SOE power plant prioritizing grid security, continuous dispatch,
                 and minimal markup (3%~8%) without capacity withholding (b=0).
    """
    def __init__(
        self,
        generator: Generator,
        brain1: Optional[LLMCognitiveBrain] = None,
        validator: Optional[ActionValidator] = None
    ):
        persona_prompt = (
            "You are the Plant Director of a large State-Owned Base-load Coal Power Plant (sd_2 @ bus_1). "
            "Your capacity is 45 MW with a baseline fuel cost of $25/MWh. "
            "Your core corporate responsibility is grid supply security and maintaining high capacity factor. "
            "Strategy: Highly risk-averse (risk=0.20), steady competitive markup (3%~8%), zero capacity withholding."
        )
        super().__init__(
            agent_id="Agent_1_StateOwned_Coal",
            generator=generator,
            persona_name="State-Owned Base-load Coal Generator",
            persona_prompt=persona_prompt,
            brain1=brain1,
            validator=validator,
            num_bid_steps=5
        )

class RenewableGreenAgent(BaseMarketAgent):
    """
    Agent 2: Renewable Green Solar IPP (sd_1 @ bus_2)
    
    Data Grounding:
      - Node: bus_2 (34.5 kV Renewable Collection Bus)
      - Capacity: Pmin = 0.0 MW, Pmax = 30.7 MW (Time-varying with solar irradiance)
      - Economics: Base Cost = $0.0/MWh, No-load = $0.0/h, Startup = $0.0
      - Persona: Clean energy IPP focused on 100% green energy absorption, bidding near-zero
                 during midday solar peaks and capturing green market premiums during evening ramps.
    """
    def __init__(
        self,
        generator: Generator,
        brain1: Optional[LLMCognitiveBrain] = None,
        validator: Optional[ActionValidator] = None
    ):
        persona_prompt = (
            "You are the Commercial Director of a Utility-Scale Solar Power Station (sd_1 @ bus_2). "
            "Your peak capacity is 30.7 MW with zero marginal fuel cost ($0/MWh). "
            "Your strategic objective is 100% full green power absorption to prevent renewable curtailment. "
            "Strategy: Opportunistic & flexible (risk=0.45), bidding near zero during solar surge to lock in dispatch, "
            "and capturing modest green premiums when system net load ramps."
        )
        super().__init__(
            agent_id="Agent_2_Renewable_Solar",
            generator=generator,
            persona_name="Renewable Green Solar IPP",
            persona_prompt=persona_prompt,
            brain1=brain1,
            validator=validator,
            num_bid_steps=5
        )

class PeakingArbitrageAgent(BaseMarketAgent):
    """
    Agent 3: Aggressive Merchant Peaking Gas / VPP (sd_0_peaker @ bus_0)
    
    Data Grounding:
      - Node: bus_0 (230 kV Major Load Center)
      - Capacity: Pmin = 0.0 MW, Pmax = 25.0 MW
      - Economics: Base Cost = $50.0/MWh, No-load = $60.0/h, Startup = $50.0, Fast Ramp = 25 MW/h
      - Persona: Profit-maximizing merchant peaking plant / VPP located directly at the load center.
                 Aggressive risk tolerance (risk=0.70), capturing peak demand spikes and transmission congestion.
    """
    def __init__(
        self,
        generator: Generator,
        brain1: Optional[LLMCognitiveBrain] = None,
        validator: Optional[ActionValidator] = None
    ):
        persona_prompt = (
            "You are the Chief Trader of an Aggressive Merchant Peaking Gas Plant & VPP (sd_0_peaker @ bus_0). "
            "You are co-located at the main load bus with 25 MW fast-ramping capacity and $50/MWh fuel cost. "
            "Strategy: Highly profit-driven and risk-seeking (risk=0.70). You conserve capacity during solar slumps, "
            "and strategically exercise marginal pricing power during heatwave peak demand surges and transmission bottlenecks."
        )
        super().__init__(
            agent_id="Agent_3_Peaking_Gas_VPP",
            generator=generator,
            persona_name="Aggressive Merchant Peaking Gas & VPP",
            persona_prompt=persona_prompt,
            brain1=brain1,
            validator=validator,
            num_bid_steps=5
        )

class FixedCostAgent(BaseMarketAgent):
    """
    Benchmark Agent: Fixed Cost Bidding (Reference 0 / Trivial Baseline)
    Bids exact marginal cost + 0%~5% markup without game-theoretic adaptation.
    """
    def __init__(
        self,
        agent_id: str,
        generator: Generator,
        fixed_markup: float = 0.05
    ):
        super().__init__(
            agent_id=agent_id,
            generator=generator,
            persona_name="Fixed Cost Baseline Agent",
            persona_prompt="Fixed cost bidding benchmark."
        )
        self.fixed_markup = fixed_markup

    def decide_and_generate_bids(self, day: int, round_idx: int, observation: dict):
        raw_bids = []
        step_mw = self.generator.p_max / float(self.num_bid_steps)
        for h in range(24):
            curve = []
            for k in range(1, self.num_bid_steps + 1):
                p = max(0.0, self.generator.marginal_cost * (1.0 + self.fixed_markup))
                curve.append((round(p, 2), round(step_mw, 2)))
            raw_bids.append(curve)
        return raw_bids
