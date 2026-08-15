import os
import json
import random
import requests
from typing import Dict, Any, List, Optional

class LLMCognitiveBrain:
    """
    Brain 1: Cognitive & Strategic Reasoning Engine.
    
    Supports:
      1. Online Cloud LLM calling (Cursor SDK API, OpenAI, Gemini)
      2. High-performance offline heuristic & microeconomic cognitive engine
         incorporating self-reflection and risk preferences.
    """
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "offline-cognitive-v1",
        api_base: Optional[str] = None
    ):
        self.api_key = api_key or os.getenv("CURSOR_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.model_name = model_name
        self.api_base = api_base or "https://api.cursor.com/v1/agents"

    def reason_strategy(
        self,
        agent_id: str,
        persona_name: str,
        persona_prompt: str,
        day: int,
        round_idx: int,
        observation: Dict[str, Any],
        memory_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Produces dimensionless strategy JSON:
          {
            "markup_factor": float (e.g. 0.05 ~ 0.50),
            "withholding_factor": float (e.g. 0.00 ~ 0.15),
            "risk_tolerance": float,
            "reasoning": str,
            "reflection_update": str
          }
        """
        # If API key is provided and model is online, attempt cloud API call
        if self.api_key and self.model_name != "offline-cognitive-v1":
            cloud_res = self._call_cloud_llm(
                agent_id, persona_name, persona_prompt, day, round_idx, observation, memory_history
            )
            if cloud_res:
                return cloud_res

        # Fallback / Default: Robust Microeconomic Cognitive Simulation with Self-Reflection
        return self._offline_cognitive_reasoning(
            agent_id, persona_name, persona_prompt, day, round_idx, observation, memory_history
        )

    def _call_cloud_llm(
        self,
        agent_id: str,
        persona_name: str,
        persona_prompt: str,
        day: int,
        round_idx: int,
        observation: Dict[str, Any],
        memory_history: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        prompt_text = f"""
System: You are an autonomous electricity spot market bidding agent in a 3-node power grid.
Your Identity & Persona:
{persona_name}
{persona_prompt}

Current Round: {round_idx}, Day: {day}
Market Observation:
- Forecasted Peak Load: {observation.get('peak_load', 35.0)} MW
- Renewable Availability: {observation.get('solar_forecast', 'Normal')}
- Congestion Signal: {observation.get('congestion_risk', 'Low')}

Recent Memory & Reflection:
{json.dumps(memory_history[-2:], indent=2) if memory_history else "No previous history (Day 1)."}

Goal: Output a strict JSON object with:
{{
  "markup_factor": <float between 0.0 and 1.5>,
  "withholding_factor": <float between 0.0 and 0.3>,
  "risk_tolerance": <float between 0.0 and 1.0>,
  "reasoning": "<concise explanation of strategic decision>",
  "reflection_update": "<lesson learned from feedback>"
}}
"""
        payload = {
            "prompt": {"text": prompt_text}
        }
        try:
            resp = requests.post(self.api_base, headers=headers, json=payload, timeout=8)
            if resp.status_code in [200, 201]:
                content = resp.text
                # Try to extract JSON
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                if json_start != -1 and json_end != -1:
                    return json.loads(content[json_start:json_end])
        except Exception:
            pass
        return None

    def _offline_cognitive_reasoning(
        self,
        agent_id: str,
        persona_name: str,
        persona_prompt: str,
        day: int,
        round_idx: int,
        observation: Dict[str, Any],
        memory_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Microeconomic finite-rationality cognitive model with experience adaptation.
        """
        scenario_type = observation.get('scenario_type', 'normal')
        
        # Base personality parameter defaults
        if "StateOwned" in persona_name or "BaseLoad" in persona_name:
            base_markup = 0.05
            base_risk = 0.20
            max_markup = 0.12
            withholding = 0.0
            
            # Adaptation logic across rounds
            if memory_history:
                last = memory_history[-1]
                # If dispatched well, slightly optimize markup
                if last.get('cleared_ratio', 0.8) > 0.85:
                    learned_markup = min(max_markup, base_markup + 0.005 * round_idx)
                else:
                    learned_markup = max(0.02, base_markup - 0.005 * round_idx)
            else:
                learned_markup = base_markup
                
            reasoning = f"State-Owned Base-load Strategy: Day {day} ({scenario_type}). Ensuring high availability and grid supply security with modest markup {learned_markup:.3f}."
            reflection = f"Reflected on round {round_idx-1}: Prioritizing high capacity factor and unit stability."

        elif "Renewable" in persona_name or "Green" in persona_name:
            base_markup = 0.08
            base_risk = 0.45
            withholding = 0.0
            
            if scenario_type == 'duck_curve':  # High solar day
                # Must bid very close to 0 to ensure full absorption
                learned_markup = 0.02
                reasoning = f"Renewable IPP Strategy: Day {day} (High Solar Penetration). Bidding near zero ({learned_markup:.3f}) to ensure 100% priority dispatch."
            elif scenario_type == 'heatwave_peak':  # High heatwave day
                learned_markup = 0.15
                reasoning = f"Renewable IPP Strategy: Day {day} (Heatwave Peak). Capitalizing on daytime demand surge with green premium markup {learned_markup:.3f}."
            else:
                learned_markup = base_markup + 0.01 * min(round_idx, 5)
                reasoning = f"Renewable IPP Strategy: Day {day} (Normal). Balancing full green energy dispatch and market revenue with markup {learned_markup:.3f}."
                
            reflection = f"Reflected on round {round_idx-1}: Adapting to solar generation profile and local nodal pricing."

        else:  # PeakingArbitrageAgent / Flexible Gas / VPP
            base_markup = 0.25
            base_risk = 0.70
            
            if scenario_type == 'heatwave_peak':
                # Peak demand surge -> aggressive strategic pricing
                learned_markup = 0.40 + 0.05 * min(round_idx, 3)
                withholding = 0.05
                reasoning = f"Peaking Gas/VPP Strategy: Day {day} (Heatwave Demand Surge). Exploiting supply scarcity with aggressive peak markup {learned_markup:.3f} and 5% strategic reserve."
            elif scenario_type == 'duck_curve':
                # Afternoon slump -> shut down or low markup; ramp up for evening peak
                learned_markup = 0.18
                withholding = 0.0
                reasoning = f"Peaking Gas/VPP Strategy: Day {day} (Duck Curve). Conserving fuel during midday solar peak, targeting evening ramp."
            else:
                # Normal day competitive learning
                if memory_history and memory_history[-1].get('profit', 0) > 0:
                    learned_markup = base_markup + 0.02 * min(round_idx, 4)
                else:
                    learned_markup = max(0.10, base_markup - 0.03 * round_idx)
                withholding = 0.02
                reasoning = f"Peaking Gas/VPP Strategy: Day {day} (Normal). Flexible peaking dispatch with tactical markup {learned_markup:.3f}."
                
            reflection = f"Reflected on round {round_idx-1}: Monitoring marginal clearing prices and transmission congestion."

        return {
            "markup_factor": round(float(learned_markup), 4),
            "withholding_factor": round(float(withholding), 4),
            "risk_tolerance": round(float(base_risk), 2),
            "reasoning": reasoning,
            "reflection_update": reflection
        }
