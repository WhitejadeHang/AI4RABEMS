# AI4RABEMS 场景数据构建、解析流水线与多主体博弈演化配置指南
# Scenario Construction, Data Parsing Pipeline, and Multi-Agent Game Evolution Guide

---

## 🎯 项目核心研究定位 (Core Research Positioning)

> **💡 重要科学认知与研究定位**：
> 
> 本项目**不是**为了证明“使用大模型后社会福利会更大”（这属于集中式理想规划的视角，而非分散竞争市场的现实机制）。
> 
> **AI4RABEMS 的核心定位是：电力现货市场环境下微观主体自主决策演化与多主体博弈对宏观市场影响的研究平台**。
> 
> 平台致力于复现与观测：
> 1. **主体的微观自主决策与策略演进**：各个异质主体（国企基荷煤电、新能源绿电、民营燃气、独立储能/VPP）在自利驱动下，如何根据历史出清电价、未中标弃电量及自身成本结构，逐轮动态演化其量价申报策略（加成因子 $a_i$、容量持留因子 $b_i$、阶梯曲线形态）；
> 2. **主体间的动态时空博弈机制**：在节点网络拓扑与输电阻塞约束下，不同机组如何相互博弈（如基荷低价抢占发电权、新能源零边际成本优先上网、调峰主体在尖峰/阻塞断面行使局部边际定价权）；
> 3. **微观博弈对宏观市场整体指标的影响**：主体自主报价演进如何传导并引发全网节点边际电价（LMP）剧烈波动、送受端电价时空分化、输电阻塞剩余激增、市场集中度（HHI）变化以及系统供电充裕度变化。

---

## 目录 (Table of Contents)

1. [一、 如何从原始数据集中选择与构建场景案例 (Scenario Construction)](#一-如何从原始数据集中选择与构建场景案例-scenario-construction)
   - 1.1 [原始数据集组成与数据抽取口径](#11-原始数据集组成与数据抽取口径)
   - 1.2 [典型日场景的选择与参数化构造方法](#12-典型日场景的选择与参数化构造方法)
   - 1.3 [物理电网拓扑与电气约束抽取](#13-物理电网拓扑与电气约束抽取)
2. [二、 数据解析流水线与拓扑映射 (Data Parsing Pipeline)](#二-数据解析流水线与拓扑映射-data-parsing-pipeline)
   - 2.1 [JSON/矩阵格式解析与强类型封装](#21-json矩阵格式解析与强类型封装)
   - 2.2 [网络约束出清引擎（SCUC+SCED）的数据输入格式](#22-网络约束出清引擎scucsced的数据输入格式)
3. [三、 Agent 自主博弈决策演化机制与配置 (Agent Strategic Evolution)](#三-agent-自主博弈决策演化机制与配置-agent-strategic-evolution)
   - 3.1 [四维异质人设参数空间](#31-四维异质人设参数空间)
   - 3.2 [三脑解耦流水线与逐轮策略更新动力学](#32-三脑解耦流水线与逐轮策略更新动力学)
   - 3.3 [Brain 1 认知大脑配置 (环境变量与零泄露安全规范)](#33-brain-1-认知大脑配置-环境变量与零泄露安全规范)
   - 3.4 [微观策略演进与宏观市场指标观测维度](#34-微观策略演进与宏观市场指标观测维度)
4. [四、 实战范例：从零注册自定义博弈主体并观测演化轨迹](#四-实战范例从零注册自定义博弈主体并观测演化轨迹)

---

## 一、 如何从原始数据集中选择与构建场景案例 (Scenario Construction)

在电力市场仿真中，场景构建的目标是**挑选具有代表性供需紧张度、新能源渗透率和输电瓶颈的典型运行日**，以充分检验和暴露主体的策略演化行为。

```
[ARPA-E GO Challenge 3 原始工程数据集 / IEEE 标准基准库]
  ├── network (静态电气参数: bus, branch, transformer, generator)
  └── time_series (海量 8760h 连续时序: load_profiles, solar_ghi, wind_speed)
          │
          ▼ [数据清洗、特征筛选与典型日场景切片抽取]
  ┌────────────────────────────────────────────────────────────────────────┐
  │ Day 1 (基准日): 从时序中挑选常规双峰负荷日，全网裕度充足，无输电阻塞          │
  │ Day 2 (高比例新能源日): 挑选日光辐射极值日，午间光伏高渗透，触发断面传输上限    │
  │ Day 3 (极端负荷冲击日): 挑选晚高峰负荷突增日，风光低迷，全网备用极限收紧        │
  └────────────────────────────────────────────────────────────────────────┘
```

### 1.1 原始数据集组成与数据抽取口径
以 ARPA-E GO Challenge 3 数据集为例，原始数据包含物理网架与 24 小时时序负荷曲线：
- **静态网架数据**：从 `scenario.json` 中的 `network` 字典提取：
  - `bus`：母线节点编号、额定电压等级（$230\text{ kV}, 132\text{ kV}, 34.5\text{ kV}$）、负荷母线标识；
  - `branch` / `aclink` / `transformer`：线路两端母线、支路电阻 $r_{ij}$、电抗 $x_{ij}$、长期热稳定输送极限 $S_{\max}$（MVA）；
  - `simple_dispatchable_device`：各发电主体的技术参数（出力下限 $P_{\min}$、出力上限 $P_{\max}$、上下爬坡率 $R_u, R_d$、分段或线性燃料边际成本 $C_1$、空载运行成本 $C_0$、启停成本 $C_{start}$）。
- **动态时序数据**：从 `time_series` 提取各母线 24 小时有功负荷时序 $P_{L, i}(t)$ 与光伏/风电理论出力系数 $CF_{solar}(t), CF_{wind}(t)$。

### 1.2 典型日场景的选择与参数化构造方法
为了观测多主体在不同市场环境下的博弈演进，我们从海量时序中提取并参数化构造 3 种典型压力测试场景：

1. **场景 1：平稳基准日 (Baseline Normal Demand)**
   - **数据特征**：系统负荷呈现标准“双峰”（早峰 10:00、晚峰 19:00），最高负荷约占全网装机容量的 55%~60%；风光出力平缓；输电通道有充裕裕度。
   - **预期观测的主体博弈行为**：各主体面临充分竞争环境，煤电与 CCGT 机组加成收敛于微小比例（$3\% \sim 10\%$），市场电价平稳跟随边际机组燃料成本。
2. **场景 2：鸭子曲线与输电阻塞日 (High Renewable & Congestion)**
   - **数据特征**：午间（11:00~14:00）光伏利用率达 95%（大发），造成全网净负荷断崖式下跌（鸭子曲线深谷）；同时新能源集中送出断面（如 `line_1_2` 或 `xfr_4_7`）潮流接近热稳上限。
   - **预期观测的主体博弈行为**：
     - **新能源主体**：为了避免弃电，自发将报价降至 0 元/MWh 或微利竞价以争夺有限的上网通道；
     - **送端与受端电价分化**：送端节点 LMP 因过剩而暴跌，受端节点 LMP 因外来电受阻而走高，市场激发出显著的**输电阻塞剩余（Congestion Surplus）**。
3. **场景 3：极端高温负荷尖峰冲击日 (Heatwave Peak Surge)**
   - **数据特征**：晚间 18:00~21:00 空调用电暴涨（负荷激增 25%~30%），此时光伏归零，风电低迷，全网备用容量跌入预警区间。
   - **预期观测的主体博弈行为**：
     - **调峰气电与储能/VPP 主体**：察觉到全网供需极度紧平衡，开始逐轮提高加成因子 $a_i$（行使边际定价权），推高全网边际出清价；
     - **基荷主体**：满负荷稳定发电，享受调峰机组推高的高电价红利（红利捕获效应）。

---

## 二、 数据解析流水线与拓扑映射 (Data Parsing Pipeline)

### 2.1 JSON/矩阵格式解析与强类型封装
数据解析模块（`ai4rabems.core.grid` 与 `ai4rabems.scenarios`）将原始数据转换为标准强类型对象：

```python
from ai4rabems.core.grid import Grid, Bus, Generator, Line

# 1. 自动从 ARPA-E JSON 提取物理网架
grid = Grid.load_from_arpa_e_json("data/C3S0N00003D1/scenario_003.json")

# 2. 或者加载 IEEE 14 节点标准网架
grid = Grid.create_14bus_system()

# 3. 校验网架完整性
print(f"网架名称: {grid.name}")
print(f"母线节点数: {len(grid.buses)}, 输电分支数: {len(grid.lines)}, 发电机台数: {len(grid.generators)}")
```

### 2.2 网络约束出清引擎（SCUC+SCED）的数据输入格式
出清引擎（`MarketClearingEngine`）接收各主体申报的 24 小时分段阶梯报价：
$$\text{Bids}[g][t] = \big[ (P_{g,t,1}, Q_{g,t,1}), (P_{g,t,2}, Q_{g,t,2}), \dots, (P_{g,t,K}, Q_{g,t,K}) \big]$$
以及各节点负荷时序 $P_{D, b}(t)$，在物理电网直流潮流与发电机启停约束下求解混合整数规划（SCUC）与线性规划（SCED），对偶导出各节点的时空边际电价 $\text{LMP}_{b}(t)$。

---

## 三、 Agent 自主博弈决策演化机制与配置 (Agent Strategic Evolution)

### 3.1 四维异质人设参数空间
每个智能体代表一个具有独立产权和经营目标的市场主体：

| 异质主体类型 | 物理机组典型参数 | 风险偏好系数 ($\text{risk}$) | 经营目标与博弈人设定位 |
| :--- | :--- | :--- | :--- |
| **国企基荷煤电** | 120MW, 成本 $25/MWh, 空载 $150/h | $\text{risk} = 0.20$ (极度厌恶) | 追求高负荷率与稳定在线保供，加成微薄（$3\% \sim 8\%$），零容量持留。 |
| **CCGT 燃气机组** | 80MW, 成本 $38/MWh, 空载 $100/h | $\text{risk} = 0.35$ (商业平衡) | 提供腰荷与调峰支撑，紧跟系统平均电价波动进行适度加成。 |
| **绿电新能源 (风/光)** | 50MW/40MW, 边际成本 $0/MWh | $\text{risk} = 0.45$ (消纳优先) | 追求 100% 全额消纳，在日间以零价或低价锁定上网，晚峰获取绿色溢价。 |
| **民营调峰气电** | 35MW, 成本 $58/MWh, 快启快爬 | $\text{risk} = 0.75$ (激进套利) | 在平水期待机，在高温尖峰和断面阻塞时果断行使边际定价权获取超额收益。 |
| **储能 / VPP 聚合商** | 25MW, 充放循环折算成本 $15/MWh | $\text{risk} = 0.60$ (时空套利) | 利用毫秒级响应特性，在低谷时段充电、尖峰时段放电实现跨时空差价套利。 |

---

### 3.2 三脑解耦流水线与逐轮策略更新动力学

在每一轮（Round $r$）博弈中，智能体经历如下闭环演化：

```
                    ┌────────────────────────────────────────────────────────┐
                    │ 市场环境观测 (Observation: 日前负荷预测、风光出力、电网阻塞风险) │
                    └──────────────────────────┬─────────────────────────────┘
                                               │
                                               ▼
                    ┌────────────────────────────────────────────────────────┐
                    │ Brain 1 (认知大脑 / LLM 推理):                          │
                    │ 结合异质人设、历史收益与出清价，生成战略调控参数:        │
                    │   • a_i: 价格加成因子 (Markup Factor)                   │
                    │   • b_i: 容量持留因子 (Withholding Factor)              │
                    └──────────────────────────┬─────────────────────────────┘
                                               │
                                               ▼
                    ┌────────────────────────────────────────────────────────┐
                    │ Brain 2 (量价映射器):                                   │
                    │ 将 a_i, b_i 映射为 24 小时 5 段式递增量价阶梯曲线         │
                    └──────────────────────────┬─────────────────────────────┘
                                               │
                                               ▼
                    ┌────────────────────────────────────────────────────────┐
                    │ Brain 3 (ActionValidator 刚性规则屏障):                 │
                    │ 拦截违规报价（超限价 $500、容量超界、非单调），确保合法合规 │
                    └──────────────────────────┬─────────────────────────────┘
                                               │
                                               ▼
                    ┌────────────────────────────────────────────────────────┐
                    │ HiGHS 出清求解器 (SCUC + SCED):                         │
                    │ 物理直流潮流计算 ➔ 确定机组开停、出力分配与各节点 LMP    │
                    └──────────────────────────┬─────────────────────────────┘
                                               │
                                               ▼
                    ┌────────────────────────────────────────────────────────┐
                    │ 5 层多粒度反馈 (即时合规/中标电量/节点LMP/净利润/反思Prompt)│
                    │ ➔ 写入智能体 Episodic 经验记忆库，驱动下一轮博弈演进      │
                    └────────────────────────────────────────────────────────┘
```

#### 策略演进动力学（启发式与大模型推理对齐）
智能体根据第 $r-1$ 轮的结算反馈，按以下微观经济逻辑自适应更新：
- **当未中标弃电量较大且节点 LMP > 自身成本时**：调低加成 $a_i \leftarrow \max(0, a_i - \Delta a)$，以更具竞争力的价格争夺出清电量；
- **当自身处于边际机组且全网备用紧张时**：调高加成 $a_i \leftarrow a_i + \text{risk} \cdot \Delta a$，探索更高市场溢价；
- **当连续多轮收益波动小于容差 $\epsilon$ 时**：判定达成局部最优反应，策略稳定收敛至 **$\epsilon$-纳什均衡**。

---

### 3.3 Brain 1 认知大脑配置 (环境变量与零泄露安全规范)

#### 🔒 API Key 零泄露安全规范
开源项目中严禁在代码、注释或配置文件中出现明文 API Key。AI4RABEMS 统一采用**系统环境变量**解耦凭据：

```bash
# 复制配置文件模板
cp .env.example .env

# 配置大模型端点（支持 OpenAI、Cursor API、Azure、本地 Ollama / vLLM）
export OPENAI_API_KEY="your-api-key-here"
export OPENAI_BASE_URL="https://api.openai.com/v1"
export OPENAI_MODEL="gpt-4o-mini"
```

#### 💡 离线确定性自反思兜底 (Offline Fallback Engine)
若未配置环境变量或处于离线测试环境，系统**自动无缝激活微观经济学自反思启发式引擎**，无需任何网络请求即可完整复现多轮博弈演进与纳什均衡推演过程，保障开源项目的**高可用性与 100% 可复现性**。

---

### 3.4 微观策略演进与宏观市场指标观测维度

在推演过程中，重点观测以下两层维度的演变：

```
  【微观主体层指标】                                 【宏观市场层指标】
  ┌─────────────────────────────────┐               ┌─────────────────────────────────┐
  │ 1. 各主体报价加成 a_i 逐轮演进轨迹 │               │ 1. 系统平均 LMP 时序波动曲线     │
  │ 2. 容量持留因子 b_i 的策略变化   │ ──(市场出清)──>│ 2. 节点 LMP 空间分化与离散度     │
  │ 3. 各主体 3 日累计净利润与收益率 │               │ 3. 输电通道拥塞剩余 (Congestion) │
  │ 4. 主体间市场份额与开工率博弈   │               │ 4. 市场集中度指数 (HHI) 演变    │
  │ 5. 策略收敛距离与纳什均衡判定   │               │ 5. 全网无序代价 (PoA) 与福利效率 │
  └─────────────────────────────────┘               └─────────────────────────────────┘
```

---

## 四、 实战范例：从零注册自定义博弈主体并观测演化轨迹

```python
import os
from ai4rabems.core.grid import Grid, Generator
from ai4rabems.agents.base_agent import BaseMarketAgent
from ai4rabems.agents.llm_brain import LLMCognitiveBrain
from ai4rabems.core.action_validator import ActionValidator
from ai4rabems.simulation.equilibrium_engine import EquilibriumDeductionEngine

# 1. 创建 14 节点电网
grid = Grid.create_14bus_system()

# 2. 注册一个新的独立储能/虚拟电厂 (VPP) 发电主体
custom_storage = Generator(
    uid="gen_vpp_bus14",
    bus_uid="bus_14",
    gen_type="Storage",
    p_min=0.0,
    p_max=30.0,            # 30 MW 调节容量
    ramp_up=30.0,          # 快速爬坡
    ramp_down=30.0,
    marginal_cost=16.0,    # 充放电循环折算成本 $16/MWh
    no_load_cost=10.0,
    startup_cost=0.0,
    is_renewable=False
)
grid.add_generator(custom_storage)

# 3. 配置自定义 Agent 异质人设
class CustomVPPAgent(BaseMarketAgent):
    def __init__(self, generator):
        persona_prompt = (
            "You are the Commercial Operations Trader of a 30 MW Battery Storage VPP at Bus 14. "
            "Your base degradation cost is $16/MWh. "
            "Strategy: Aggressive arbitrage (risk=0.65). Bid at cost during midday solar valley, "
            "and charge a 30%~50% markup during evening peak hours to maximize profit."
        )
        super().__init__(
            agent_id="Agent_VPP_Bus14",
            generator=generator,
            persona_name="Independent VPP Arbitrageur",
            persona_prompt=persona_prompt,
            brain1=LLMCognitiveBrain(), # 自动读取环境变量或启用离线自反思
            validator=ActionValidator(price_cap=500.0),
            num_bid_steps=5
        )

# 4. 运行 6 轮多场景博弈推演，观测演化过程
engine = EquilibriumDeductionEngine(
    grid=grid,
    max_rounds=6,
    epsilon_strategy=0.02,
    epsilon_profit=0.02
)
result = engine.run_deduction(verbose=True)

# 5. 查看最终纳什均衡状态与各主体收益
print("\n博弈收敛轮次:", result.converged_round)
print("各主体最终策略加成与收益:")
for uid, profit in result.final_equilibrium_summary['agent_final_profits'].items():
    strat = result.final_equilibrium_summary['agent_final_strategies'][uid]
    print(f"  - 主体 {uid:15s} | 收益: ${profit:10,.2f} | 最终加成: {strat.get('markup_factor',0):.3f}")
```
