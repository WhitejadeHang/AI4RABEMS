import math
from typing import Dict, List, Any
from ai4rabems.scenarios.three_day_cases import DayScenario

class FourteenBusBenchmarkDataset:
    """
    Constructs the 3-Day multi-scenario benchmark for the IEEE 14-Bus System:
      - Total generation capacity: 350 MW across 6 heterogeneous agents
      - Base system load: ~180-245 MW distributed across 11 load buses
      
    3 Typical Scenario Days:
      - Day 1: Normal System Demand (205 MW peak, balanced generation, standard LMP)
      - Day 2: High Renewable (Solar + Wind) & Transmission Congestion (Nodal LMP spatial separation)
      - Day 3: Extreme Heatwave Peak Demand Surge (245 MW peak, tight reserve, price spikes)
    """
    # Standard load distribution fractions across IEEE 14-bus load buses
    LOAD_WEIGHTS = {
        "bus_2": 0.085,
        "bus_3": 0.360,
        "bus_4": 0.180,
        "bus_5": 0.030,
        "bus_6": 0.045,
        "bus_9": 0.115,
        "bus_10": 0.035,
        "bus_11": 0.015,
        "bus_12": 0.025,
        "bus_13": 0.050,
        "bus_14": 0.060
    }

    @classmethod
    def _distribute_load(cls, total_hourly_load: List[float]) -> Dict[str, List[float]]:
        bus_loads = {f"bus_{i}": [0.0]*24 for i in range(1, 15)}
        for b_uid, w in cls.LOAD_WEIGHTS.items():
            bus_loads[b_uid] = [round(tot * w, 2) for tot in total_hourly_load]
        return bus_loads

    @classmethod
    def generate_day_1_normal(cls) -> DayScenario:
        """Day 1: Standard Normal Load Day."""
        base_mw = 180.0
        hourly_total = []
        for h in range(24):
            shape = 0.82 + 0.18 * math.sin((h - 6) / 12 * math.pi) if 6 <= h <= 22 else 0.72
            if h in [10, 11, 19, 20]:
                shape += 0.10
            hourly_total.append(round(base_mw * shape, 2))

        # Solar & Wind availability
        solar_cf = [round(max(0.0, math.sin((h - 6) / 12 * math.pi) * 0.60), 4) if 6 <= h <= 18 else 0.0 for h in range(24)]
        wind_cf = [round(0.40 + 0.15 * math.cos(h / 24 * 2 * math.pi), 4) for h in range(24)]

        return DayScenario(
            day=1,
            name="14-Bus Day 1: 平稳基准日 (Baseline Normal Demand)",
            scenario_type="normal",
            description="14节点多母线标准负荷，风光平稳消纳，输电断面裕度充足，基准有序竞争出清。",
            hourly_bus_load=cls._distribute_load(hourly_total),
            solar_capacity_factor=solar_cf,
            line_limit_override={},
            metadata={
                "peak_load_mw": max(hourly_total),
                "solar_peak_factor": max(solar_cf),
                "wind_avg_factor": round(sum(wind_cf)/24, 2)
            }
        )

    @classmethod
    def generate_day_2_duck_curve(cls) -> DayScenario:
        """Day 2: High Renewable Penetration & Line Congestion."""
        base_mw = 185.0
        hourly_total = []
        for h in range(24):
            shape = 0.85 + 0.15 * math.sin((h - 5) / 12 * math.pi) if 5 <= h <= 23 else 0.70
            hourly_total.append(round(base_mw * shape, 2))

        # Extreme solar & strong midday wind
        solar_cf = [round(max(0.0, (math.sin((h - 6) / 12 * math.pi) ** 0.85) * 0.95), 4) if 6 <= h <= 18 else 0.0 for h in range(24)]
        wind_cf = [round(0.65 + 0.20 * math.sin((h - 8) / 12 * math.pi), 4) for h in range(24)]

        return DayScenario(
            day=2,
            name="14-Bus Day 2: 鸭子曲线与断面拥塞日 (High Renewable & Congestion)",
            scenario_type="duck_curve",
            description="午间光伏与风电大发（超 75MW 绿电），主干输电通道 line_1_2 与 xfr_4_7 接近热稳定极限，节点 LMP 空间分化显著。",
            hourly_bus_load=cls._distribute_load(hourly_total),
            solar_capacity_factor=solar_cf,
            line_limit_override={"line_1_2": 90.0, "xfr_4_7": 32.0},  # Active bottleneck
            metadata={
                "peak_load_mw": max(hourly_total),
                "solar_peak_factor": max(solar_cf),
                "wind_avg_factor": round(sum(wind_cf)/24, 2)
            }
        )

    @classmethod
    def generate_day_3_heatwave_peak(cls) -> DayScenario:
        """Day 3: Extreme Heatwave Peak Demand Surge (+25%)."""
        base_mw = 190.0
        hourly_total = []
        for h in range(24):
            if 17 <= h <= 22:
                shape = 1.25 + 0.10 * math.sin((h - 17) / 5 * math.pi)
            else:
                shape = 1.00 + 0.15 * math.sin((h - 6) / 12 * math.pi)
            hourly_total.append(round(base_mw * shape, 2))

        # Solar drops to 0 at evening peak, low wind
        solar_cf = [round(max(0.0, math.sin((h - 6) / 12 * math.pi) * 0.55), 4) if 6 <= h <= 18 else 0.0 for h in range(24)]
        wind_cf = [round(0.25 + 0.08 * math.sin(h / 24 * math.pi), 4) for h in range(24)]

        return DayScenario(
            day=3,
            name="14-Bus Day 3: 极端高温负荷尖峰冲击日 (Heatwave Peak Surge)",
            scenario_type="heatwave_peak",
            description="傍晚全网负荷暴涨达 245 MW，光伏归零，备用趋紧，调峰气电与燃气机组行使边际定价权。",
            hourly_bus_load=cls._distribute_load(hourly_total),
            solar_capacity_factor=solar_cf,
            line_limit_override={},
            metadata={
                "peak_load_mw": max(hourly_total),
                "solar_peak_factor": max(solar_cf),
                "wind_avg_factor": round(sum(wind_cf)/24, 2)
            }
        )

    @classmethod
    def get_14bus_benchmark(cls) -> List[DayScenario]:
        return [
            cls.generate_day_1_normal(),
            cls.generate_day_2_duck_curve(),
            cls.generate_day_3_heatwave_peak()
        ]
