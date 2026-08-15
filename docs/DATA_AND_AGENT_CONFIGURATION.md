# AI4RABEMS 数据选择、数据解析与 Agent 配置指南
# Data Selection, Parsing Pipeline, and Agent Configuration Guide

本文档系统介绍 **AI4RABEMS** 仿真平台中的**数据源选择原则**、**物理/经济数据解析流水线**，以及**如何安全、灵活地配置自定义多主体 Agent**（含 LLM 认知大脑的通用环境变量配置，杜绝 API Key 泄露）。

---

## 目录 (Table of Contents)

1. [一、 数据源选择标准与场景构造方法 (Data Selection)](#一-数据源选择标准与场景构造方法-data-selection)
   - 1.1 [基准数据源规范](#11-基准数据源规范)
   - 1.2 [3 节点与 14 节点数据选择依据](#12-3-节点与-14-节点数据选择依据)
   - 1.3 [3 天典型博弈场景设计原则](#13-3-天典型博弈场景设计原则)
2. [二、 数据解析与电网拓扑转换流水线 (Data Parsing Pipeline)](#二-数据解析与电网拓扑转换流水线-data-parsing-pipeline)
   - 2.1 [ARPA-E GO Challenge 3 JSON 结构解析](#21-arpa-e-go-challenge-3-json-结构解析)
   - 2.2 [物理-经济核心数据结构封装](#22-物理-经济核心数据结构封装)
3. [三、 Agent 配置与异质人设定制 (Agent Configuration)](#三-agent-配置与异质人设定制-agent-configuration)
   - 3.1 [Agent 异质人设参数空间](#31-agent-异质人设参数空间)
   - 3.2 [Brain 1 认知大脑配置 (环境变量与零泄露安全规范)](#32-brain-1-认知大脑配置-环境变量与零泄露安全规范)
   - 3.3 [Brain 2 报价曲线映射与 Brain 3 刚性拦截](#33-brain-2-报价曲线映射与-brain-3-刚性拦截)
   - 3.4 [实战范例：从零注册一个新型虚拟电厂 (VPP) Agent](#34-实战范例从零注册一个新型虚拟电厂-vpp-agent)

---

## 一、 数据源选择标准与场景构造方法 (Data Selection)

### 1.1 基准数据源规范
本项目采用美国能源部高级研究计划署 **ARPA-E Grid Optimization (GO) Challenge 3** 官方开源工业级算例集与国际标准 **IEEE 14-Bus** 基准网架：
- **ARPA-E GO Challenge 3**: 包含真实电网物理约束（交流潮流/直流潮流限额、变压器变比、机组开停特性、空载与分段发电成本、时序负荷与可再生能源渗透曲线）。
- **权威性与开放性**: 所有数据均基于公开学术与工程基准，具备完整的物理拓扑与微观经济学参数，拒绝不可复现的合成黑盒数据。

### 1.2 3 节点与 14 节点数据选择依据
| 测试电网规模 | 选型依据与研究定位 | 适用研究场景 |
| :--- | :--- | :--- |
| **3 节点最小切片 (`C3S0N00003D1`)** | ARPA-E 最小可调度算例。包含 3 台异质机组（煤电、光伏、调峰）、230kV/34.5kV 混合电压与变压器。可做纳什均衡解析计算与快速代码验证。 | 算法收敛性测试、极速单元测试、微观博弈机理教学。 |
| **14 节点标准网架 (IEEE 14-Bus)** | 包含 14 个母线节点、20 条交直流线路/变压器分支、6 台发电机组与 11 处负荷中心。能够清晰展现输电断面热稳阻塞与局部市场力。 | 空间边际电价 (LMP) 分化、输电阻塞剩余分配、网络约束机组组合 (SCUC) 演化。 |

### 1.3 3 天典型博弈场景设计原则
为了充分激发智能体在不同电网供需与阻塞状态下的博弈策略，系统设计了 72 小时（3 天）连续多场景矩阵：
1. **Day 1: 平稳基准日 (Baseline Normal Demand)**
   - 全网常规双峰负荷，备用充裕，线路无阻塞，检验各主体在充分竞争环境下的基准加成策略。
2. **Day 2: 鸭子曲线与输电拥塞日 (High Renewable & Bottleneck)**
   - 午间光伏/风电高比例并网（渗透率超 40%），引发全网净负荷深谷与局部汇集通道潮流越限。检验新能源主体的优先消纳报价（0元上网）与送端/受端 LMP 空间分化。
3. **Day 3: 极端高温负荷尖峰冲击日 (Heatwave Peak Surge)**
   - 晚间空调用电暴涨（负荷激增 25%~30%），光伏出力归零，全网备用紧张。检验调峰气电与储能主体行使边际定价权捕获高电价溢价的激进策略。

---

## 二、 数据解析与电网拓扑转换流水线 (Data Parsing Pipeline)

### 2.1 ARPA-E GO Challenge 3 JSON 结构解析
ARPA-E 原始数据采用层次化 JSON 格式存储。AI4RABEMS 内部通过 `Grid.load_from_arpa_e_json()` 实现高容错解析：

```
ARPA-E scenario.json
 ├── network
 │    ├── bus (节点编号, 基准电压 kV, 负荷属性)
 │    ├── branch / aclink (阻抗 r, x, 热稳容量 limit)
 │    ├── transformer (变压器漏抗, 变比, 变压器容量上限)
 │    └── simple_dispatchable_device (发电机 Pmin, Pmax, 爬坡 ramp, 边际成本, 空载/启停成本)
 └── time_series
      ├── load (各节点 24 小时有功负荷时序)
      └── renewable (光伏/风电理论最大出力曲线)
```

### 2.2 物理-经济核心数据结构封装
解析器将原始数据清洗并映射为 `ai4rabems.core.grid` 中的类型化对象：

```python
from ai4rabems.core.grid import Grid, Bus, Generator, Line

# 1. 创建电网实例
grid = Grid(name="Custom_Grid", base_mva=100.0)

# 2. 注册节点
grid.add_bus(Bus(uid="bus_1", base_nom_volt=132.0, is_load_bus=False))
grid.add_bus(Bus(uid="bus_2", base_nom_volt=132.0, is_load_bus=True))

# 3. 注册物理发电机与经济成本参数
grid.add_generator(Generator(
    uid="gen_1",
    bus_uid="bus_1",
    gen_type="Coal",         # "Coal" | "Gas" | "Solar" | "Wind" | "Storage"
    p_min=20.0,              # 最小技术出力 (MW)
    p_max=120.0,             # 最大装机容量 (MW)
    ramp_up=60.0,            # 上爬坡速率 (MW/h)
    ramp_down=60.0,          # 下爬坡速率 (MW/h)
    marginal_cost=25.0,      # 边际燃料成本 ($/MWh)
    no_load_cost=150.0,      # 空载运行成本 ($/h)
    startup_cost=250.0,      # 冷态启动成本 ($)
    is_renewable=False
))

# 4. 注册输电线路与变压器分支 (阻抗用于直流潮流计算)
grid.add_line(Line(
    uid="line_1_2",
    fr_bus="bus_1",
    to_bus="bus_2",
    r=0.01,
    x=0.05,                  # 电抗值 (p.u.)
    mva_limit=100.0,         # 热稳传输限额 (MW)
    is_transformer=False
))
```

---

## 三、 Agent 配置与异质人设定制 (Agent Configuration)

### 3.1 Agent 异质人设参数空间
AI4RABEMS 强调主体的**物理真实性**与**人设异质性**。每个 Agent 均由以下四维参数空间完整刻画：

1. **物理机组绑定 (`Generator`)**: 绑定物理母线、装机容量、开停成本及最小出力；
2. **风险偏好系数 (`risk` $\in [0, 1]$)**:
   - $\text{risk} \le 0.25$: **极度风险厌恶型**（如大型央国企基荷煤电），追求高开工率与稳定收益，加成微薄（$3\% \sim 8\%$），零容量持留；
   - $0.30 \le \text{risk} \le 0.50$: **稳健消纳型 / 商业平衡型**（如绿电新能源、CCGT 燃气机组），追求 100% 全额消纳，灵活申报；
   - $\text{risk} \ge 0.65$: **激进投机 / 时空套利型**（如快速调峰机组、储能/VPP），在极端尖峰与阻塞时段果断行使边际定价权（加成 $20\% \sim 55\%$）。
3. **人设系统提示词 (`persona_prompt`)**: 注入微观经济学身份定位与经营目标，引导大模型进行推演。
4. **分段申报段数 (`num_bid_steps`)**: 支持 5 段或 10 段非递减阶梯量价申报曲线。

---

### 3.2 Brain 1 认知大脑配置 (环境变量与零泄露安全规范)

#### 🔒 安全第一原则：杜绝硬编码 API Key
在开源协作中，**严禁将 API Key 写入任何代码、Notebook 或 Markdown 文件**。
本项目通过操作系统环境变量进行统一管理：

```bash
# Linux / macOS
export OPENAI_API_KEY="your-api-key-here"
export OPENAI_BASE_URL="https://api.openai.com/v1"   # 或兼容代理/本地端点 (如 vLLM, Ollama)
export OPENAI_MODEL="gpt-4o-mini"                    # 推荐使用的模型标识

# Windows PowerShell
$env:OPENAI_API_KEY="your-api-key-here"
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
$env:OPENAI_MODEL="gpt-4o-mini"
```

#### 本地配置文件 `.env` (已加入 `.gitignore`)
您可以在项目根目录复制模板创建本地环境文件：
```bash
cp .env.example .env
```
`.env` 内容示例：
```ini
# LLM Cognitive Brain Configuration (Keep private, never commit)
OPENAI_API_KEY=your_actual_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

#### 零依赖离线自反思兜底 (Offline Deterministic Fallback)
若未配置环境变量或无法联网，`LLMCognitiveBrain` 将**自动无缝激活微观经济学自反思启发式引擎**（基于各主体历史出清量、节点 LMP 与未中标弃电量自适应更新 $a_i$ 与 $b_i$），确保全套代码**开箱即用、零报错、100% 可复现**！

---

### 3.3 Brain 2 报价曲线映射与 Brain 3 刚性拦截

```
[Brain 1 决策输出] 
  ├── a: 价格加成因子 (markup_factor, 如 0.15)
  └── b: 容量持留因子 (withholding_factor, 如 0.00)
       │
       ▼
[Brain 2 阶梯报价生成器]
  └── 根据机组物理成本 C_marg 与 Pmax，生成 5 段递增报价对 [(P_1, Q_1), ..., (P_5, Q_5)]
       │
       ▼
[Brain 3 ActionValidator 刚性拦截屏障]
  ├── ① 价格非负与限价检查: 0 <= P_k <= $500/MWh
  ├── ② 容量非负与上限检查: sum(Q_k) <= Pmax
  ├── ③ 曲线单调性硬修正: P_1 <= P_2 <= ... <= P_k
  └── ④ 爬坡率与最小出力刚性合规化
       │
       ▼
[交付给 HiGHS 求解器执行 SCUC + SCED 出清] (确保 100% 可行解，绝不报错)
```

---

### 3.4 实战范例：从零注册一个新型虚拟电厂 (VPP) Agent

以下示例展示如何在 Python 中配置一个挂载在 `bus_14` 的新型独立储能/虚拟电厂（VPP）智能体：

```python
from ai4rabems.core.grid import Grid, Generator
from ai4rabems.agents.base_agent import BaseMarketAgent
from ai4rabems.agents.llm_brain import LLMCognitiveBrain
from ai4rabems.core.action_validator import ActionValidator

# 1. 定义物理电网与发电机组
grid = Grid.create_14bus_system()
vpp_generator = Generator(
    uid="gen_vpp_custom",
    bus_uid="bus_14",
    gen_type="Storage",
    p_min=0.0,
    p_max=30.0,             # 30 MW 储能/聚合容量
    ramp_up=30.0,           # 具备秒级/快速爬坡能力
    ramp_down=30.0,
    marginal_cost=18.0,     # 循环充放电损耗折算成本 $18/MWh
    no_load_cost=10.0,
    startup_cost=0.0,
    is_renewable=False
)
grid.add_generator(vpp_generator)

# 2. 实例化认知大脑与动作校验器
# （自动从环境变量读取 OPENAI_API_KEY，未配置则自动使用离线自反思引擎）
brain1 = LLMCognitiveBrain()
validator = ActionValidator(price_cap=500.0)

# 3. 创建自定义 VPP 智能体
class CustomVPPAgent(BaseMarketAgent):
    def __init__(self, generator: Generator):
        persona_prompt = (
            "You are the Chief Trading Strategist of a 30 MW Virtual Power Plant (VPP) and Battery Storage System located at Bus 14. "
            "Your marginal cycle degradation cost is $18.0/MWh. "
            "Your objective: Maximizing arbitrage profit by bidding low during high-renewable midday hours and charging a high markup (25%~45%) during evening peak hours."
        )
        super().__init__(
            agent_id="Agent_VPP_Bus14",
            generator=generator,
            persona_name="Custom VPP Arbitrageur",
            persona_prompt=persona_prompt,
            brain1=brain1,
            validator=validator,
            num_bid_steps=5
        )

# 4. 实例化智能体
my_vpp_agent = CustomVPPAgent(generator=vpp_generator)

# 5. 执行一次报价推演
sample_obs = {
    "day": 2,
    "scenario_name": "High Solar Day",
    "scenario_type": "duck_curve",
    "peak_load_mw": 210.0,
    "solar_availability_avg": 0.65
}
bids_24h = my_vpp_agent.decide_and_generate_bids(day=2, round_idx=1, observation=sample_obs)

print(f"Agent [{my_vpp_agent.agent_id}] 24小时申报完成！")
print(f"第 12 小时 (午间大发) 报价曲线: {bids_24h[11]}")
print(f"第 20 小时 (晚高峰尖峰) 报价曲线: {bids_24h[19]}")
```

---

## 四、 总结与最佳实践建议 (Summary & Best Practices)

1. **小步快跑**: 开发新策略时，先在 **3 节点最小切片** 上运行 3~5 轮测试，观察加成 $a_i$ 与纳什均衡收敛性；
2. **网络效应**: 验证电价空间分化与阻塞剩余时，切换到 **14 节点网架**，重点观测 `bus_3`（光伏）与 `bus_8`（受端负荷）的 LMP 差异；
3. **安全合规**: 在任何情况下，不要在代码中留下明文 API Key，使用 `.env` 或系统环境变量传入。
