import math
from typing import Dict, List, Any
from dataclasses import dataclass

@dataclass
class DayScenario:
    day: int
    name: str
    scenario_type: str  # 'normal', 'duck_curve', 'heatwave_peak'
    description: str
    hourly_bus_load: Dict[str, List[float]]  # bus_uid -> 24h MW
    solar_capacity_factor: List[float]       # 24h multipliers (0.0 to 1.0)
    line_limit_override: Dict[str, float]    # line_uid -> MVA limit override
    metadata: Dict[str, Any]

class ThreeDayBenchmarkDataset:
    """
    Constructs the 3-Day multi-scenario benchmark grounded in the 3-node ARPA-E network:
      - Day 1: Baseline Normal Demand (Standard dual-peak load, ample reserve)
      - Day 2: High Renewable Duck Curve & Congestion (Midday solar surge, nodal LMP divergence)
      - Day 3: Extreme Heatwave Peak Demand Surge (+28% load surge, tight reserve, high LMP)
    """
    @staticmethod
    def generate_day_1_normal() -> DayScenario:
        """Day 1: Normal Base-load Day."""
        # 24h standard daily load curve at bus_0 (base 27.5 MW)
        base_mw = 27.5
        hourly_load = []
        for h in range(24):
            # Double peak at 10:00 (h=10) and 19:00 (h=19), valley at 03:00 (h=3)
            shape = 0.82 + 0.18 * math.sin((h - 6) / 12 * math.pi) if 6 <= h <= 22 else 0.75
            if h in [10, 11, 19, 20]:
                shape += 0.12
            hourly_load.append(round(base_mw * shape, 2))

        # Solar profile (clear sky, moderate peak 55% at 12:00)
        solar_cf = []
        for h in range(24):
            if 6 <= h <= 18:
                cf = math.sin((h - 6) / 12 * math.pi) * 0.55
            else:
                cf = 0.0
            solar_cf.append(round(max(0.0, cf), 4))

        return DayScenario(
            day=1,
            name="Day 1: 平稳基准日 (Baseline Normal Demand)",
            scenario_type="normal",
            description="标准双峰负荷，新能源平稳消纳，供需充裕无阻塞，基准竞争出清。",
            hourly_bus_load={"bus_0": hourly_load, "bus_1": [0.0]*24, "bus_2": [0.0]*24},
            solar_capacity_factor=solar_cf,
            line_limit_override={},
            metadata={"peak_load_mw": max(hourly_load), "solar_peak_factor": max(solar_cf)}
        )

    @staticmethod
    def generate_day_2_duck_curve() -> DayScenario:
        """Day 2: High Solar Penetration & Duck Curve with Mild Transmission Congestion."""
        base_mw = 28.0
        hourly_load = []
        for h in range(24):
            shape = 0.85 + 0.15 * math.sin((h - 5) / 12 * math.pi) if 5 <= h <= 23 else 0.72
            hourly_load.append(round(base_mw * shape, 2))

        # High solar irradiance (95% peak at 11:00-14:00)
        solar_cf = []
        for h in range(24):
            if 6 <= h <= 18:
                cf = math.sin((h - 6) / 12 * math.pi) ** 0.85 * 0.95
            else:
                cf = 0.0
            solar_cf.append(round(max(0.0, cf), 4))

        return DayScenario(
            day=2,
            name="Day 2: 鸭子曲线与反调峰日 (High Solar Duck Curve & Congestion)",
            scenario_type="duck_curve",
            description="午间光伏大发（近 30MW 全发）引发净负荷深谷，变压器潮流接近上限，节点 LMP 空间分化。",
            hourly_bus_load={"bus_0": hourly_load, "bus_1": [0.0]*24, "bus_2": [0.0]*24},
            solar_capacity_factor=solar_cf,
            line_limit_override={"xfr_0": 18.0, "xfr_1": 18.0},  # Mild transformer congestion
            metadata={"peak_load_mw": max(hourly_load), "solar_peak_factor": max(solar_cf)}
        )

    @staticmethod
    def generate_day_3_heatwave_peak() -> DayScenario:
        """Day 3: Extreme Heatwave Peak Demand Surge (+30% load surge)."""
        base_mw = 28.0
        hourly_load = []
        for h in range(24):
            # Normal load during morning/afternoon, extreme air conditioning surge during evening peak 17:00-22:00
            if 17 <= h <= 22:
                shape = 1.65 + 0.15 * math.sin((h - 17) / 5 * math.pi)
            else:
                shape = 1.05 + 0.15 * math.sin((h - 6) / 12 * math.pi)
            hourly_load.append(round(base_mw * shape, 2))

        # Normal solar, dropping to 0 when evening heatwave peaks
        solar_cf = []
        for h in range(24):
            if 6 <= h <= 18:
                cf = math.sin((h - 6) / 12 * math.pi) * 0.60
            else:
                cf = 0.0
            solar_cf.append(round(max(0.0, cf), 4))

        return DayScenario(
            day=3,
            name="Day 3: 极端高温负荷尖峰冲击日 (Extreme Heatwave Peak Surge)",
            scenario_type="heatwave_peak",
            description="傍晚负荷暴涨（峰值达 50.4 MW），光伏归零，煤电满发（45MW），调峰机组必开并设定边际出清价。",
            hourly_bus_load={"bus_0": hourly_load, "bus_1": [0.0]*24, "bus_2": [0.0]*24},
            solar_capacity_factor=solar_cf,
            line_limit_override={},
            metadata={"peak_load_mw": max(hourly_load), "solar_peak_factor": max(solar_cf)}
        )

    @classmethod
    def get_3day_benchmark(cls) -> List[DayScenario]:
        return [
            cls.generate_day_1_normal(),
            cls.generate_day_2_duck_curve(),
            cls.generate_day_3_heatwave_peak()
        ]
