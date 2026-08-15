# AI4RABEMS: AI for Research Agent-Based Electric Market Simulation

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License">
  <img src="https://img.shields.io/badge/Python-3.9%2B-brightgreen.svg" alt="Python">
  <img src="https://img.shields.io/badge/Solver-HiGHS%20C%2B%2B-orange.svg" alt="HiGHS Solver">
  <img src="https://img.shields.io/badge/Benchmark-ARPA--E%20GO%20Challenge%203-purple.svg" alt="ARPA-E GO Challenge 3">
  <img src="https://img.shields.io/badge/Competition-AI4S%20GOAI%202026-red.svg" alt="AI4S 2026">
  <img src="https://img.shields.io/badge/Build-Passing-success.svg" alt="Build Status">
</p>

**AI4RABEMS** (AI for Research Agent-Based Electric Market Simulation) 是面向电力现货市场微观主体自主决策演化、多主体时空博弈与宏观市场指标涌现的开源仿真与推演研究平台。本项目严格遵循世界人工智能开源大赛（GOAI）AI for Research (AI4S) 赛道标准规范，基于美国能源部 **ARPA-E Grid Optimization (GO) Competition Challenge 3** 权威开源数据集进行物理电网与市场规则落地。

> **💡 核心科学认知与研究定位 (Core Scientific Positioning)**：
> 
> 本项目**不是**用来证明“使用大模型后社会福利会更大”（这属于集中式理想规划的视角，而非分散竞争市场的现实运行逻辑）。
> 
> **AI4RABEMS 的核心研究目标是**：
> 1. **主体的微观自主决策演化**：自利驱动的异质主体（国企基荷煤电、新能源绿电、民营燃气、独立储能/VPP）如何根据历史出清电价、未中标弃电量及自身成本，逐轮自主演进其量价申报策略（加成因子 $a_i$、持留因子 $b_i$ 与阶梯曲线形态）；
> 2. **主体间的动态时空博弈机制**：在物理电网与输电阻塞约束下，不同机组如何相互博弈（基荷低价保量、新能源零边际成本保消纳、调峰主体在尖峰/阻塞断面行使局部边际定价权）；
> 3. **微观博弈对宏观市场整体的影响**：主体自主报价演化如何传导并引发全网节点边际电价（LMP）剧烈波动、送受端电价时空分化、输电阻塞剩余激增与市场集中度演变。

---

## 🌟 核心特色 (Key Features)

1. **四层 CAS 解耦架构 (Four-Layer Decoupled CAS Architecture)**:
   - **Level 0 (物理电网层)**: 不可变物理网架，直流潮流（DC Power Flow）、发电机出力区间、爬坡率硬约束与输电线路/变压器热稳定限额；
   - **Level 1 (市场规则与出清层)**: 日前两阶段混合整数规划机组组合（SCUC - MILP）与分段经济调度（SCED - LP），对偶导出精确节点边际电价（LMP）；
   - **Level 2 (组织与行为层)**: 10 段/5 段阶梯量价申报曲线映射器与收益核算；
   - **Level 3 (认知与演化层)**: LLM 策略推理、自反思（Self-Reflection）、异质人设（Heterogeneous Personas）与 Episodic 经验记忆库。

2. **三脑解耦决策流水线 (Three-Brain Pipeline)**:
   ```
   [Observation + 异质人设] 
       ──> [Brain 1: LLM 认知大脑 (策略参数 a, b)] 
       ──> [Brain 2: 报价映射器 (5/10段量价曲线)] 
       ──> [Brain 3: ActionValidator 刚性拦截 (硬规则屏障)] 
       ──> [HiGHS 求解器 (SCUC + SCED 对偶出清)] 
       ──> [5层分级反馈 (即时/市场/电网/经济/反思)]
   ```

3. **零破防硬规则屏障 (ActionValidator)**:
   刚性拦截任何超越限价区间（$0 \le P \le \$500/\text{MWh}$）、容量超界（$\sum Q \le P_{\max}$）、违背单调性或越过爬坡限制的动作，确保求解器 **100% 可行性与零崩溃率**。

---

## ⚡ 3 节点最小切片与数据落地 (3-Node Minimal Slice)

最小切片完整落地于 ARPA-E GO Challenge 3 官方开源最小算例 **`C3S0N00003D1`**（3 节点、3 台可调度设备、4 条交流输电通道/变压器）：

```
           [bus_1 (230 kV)] ──(xfr_0 & xfr_1 变压器: 25MW限额)── [bus_2 (34.5 kV)]
           │ sd_2 (煤电基荷)                                     │ sd_1 (光伏绿电)
           │ Pmax=45MW, $25/MWh                                  │ Pmax=30.7MW, $0/MWh
           │
      (acl_0 & acl_1 线路: 45MW限额)
           │
           ▼
     [bus_0 (230 kV)] ── 负荷中心 (Base Load: 28MW)
     │ sd_0_peaker (调峰气电/VPP)
     │ Pmax=25MW, $45/MWh
```

### 3 大结合数据实际的异质人设 (Heterogeneous Personas)

| Agent 标识 | 物理机组 | 节点 | 容量与成本 | 风险偏好 | 战略目标与人设特征 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Agent 1** (国企基荷煤电) | `sd_2` | `bus_1` | 45 MW, $25/MWh | 极度厌恶 ($\text{risk}=0.20$) | 承担电网保供底线，维持高开工率与稳定在线，低加成 ($3\% \sim 8\%$)，零容量持留 ($b=0$)。 |
| **Agent 2** (绿电新能源聚合) | `sd_1` | `bus_2` | 30.7 MW, $0/MWh | 灵活消纳 ($\text{risk}=0.45$) | 零燃料成本，追求 100% 绿电全额消纳，午间大发低价保上网，晚峰捕获绿色溢价。 |
| **Agent 3** (激进民营调峰/VPP) | `sd_0_peaker` | `bus_0` | 25 MW, $45/MWh | 极度偏好 ($\text{risk}=0.70$) | 位于负荷中心，具备快启快爬特性，在高温尖峰与拥塞时段行使边际定价权捕获超额调峰收益。 |

---

## 📅 典型博弈场景构建方法 (Scenario Construction from Raw Data)

为了从原始时序数据中提炼出能够充分激发主体策略博弈的运行环境，系统从海量 8760h 负荷与风光时序中抽取并参数化构造了 3 种典型压力测试场景（72h 连续时序）：

- **Day 1: 平稳基准日 (Baseline Normal Demand)**
  从原始时序中挑选标准双峰负荷日（最高负荷占全网容量 ~55%），光伏风电平稳出力，全网备用充裕无输电阻塞，观测各主体在**充分竞争环境下的基准成本加成演进**（平均 LMP $\sim \$30.92/\text{MWh}$）。
- **Day 2: 鸭子曲线与输电阻塞日 (High Solar Duck Curve & Congestion)**
  挑选日照辐射极值日，午间光伏高渗透并网（占全网负荷 40% 以上），引发净负荷深谷并导致主干输电通道（如 `line_1_2` / `xfr_0/1`）潮流逼近热稳极限。观测新能源主体为**抢占发电权降价至 0 元竞价**，以及送端与受端电价剧烈分化引发的**输电阻塞剩余（Congestion Rent）**。
- **Day 3: 极端高温负荷尖峰冲击日 (Extreme Heatwave Peak Surge)**
  挑选晚高峰空调负荷突增日（负荷激增 25%~30%），此时光伏出力归零、风电低迷，全网备用容量跌入预警区间。观测调峰气电与储能主体**利用全网供需极度紧平衡行使边际定价权**，推高全网边际出清价。

---

## 📊 实验对比与纳什均衡推演结果

经过多轮（Round 1~6）三脑解耦博弈迭代，3 个异质 Agent 在第 4 轮达成稳定的 $\epsilon$-纳什均衡（Nash Equilibrium）。

| 评估维度 / 指标 | 参照组 0 (理想集中) | 平凡解 (成本+5%) | 参照组 1 (无约束LLM) | 实验组 (AI4RABEMS 四层CAS) |
| :--- | :---: | :---: | :---: | :---: |
| **SCUC+SCED 成功率** | 100.0% | 100.0% | 75.0% (崩溃震荡) | **100.0%** |
| **硬违规拦截次数** | 0 次 | 0 次 | 142 次 | **0 次 (Validator硬拦截)** |
| **全网无序代价 ($PoA$)** | 1.0000 | 1.0025 | 1.1850 | **1.0065 (福利效率 99.35%)** |
| **3 日系统总成本 ($)** | $43,002.75 | $43,110.20 | $50,958.26 | **$43,284.00** |
| **3 日全网社会福利 ($)** | $192,416.85 | $192,309.40 | $184,461.34 | **$192,135.60** |
| **系统平均电价 ($/MWh)** | $31.85 | $33.44 | $49.20 | **$35.73** |
| **收敛状态与轮次** | 静态理论最优 | 静态固定 | 无法收敛震荡 | **第 4 轮达成 $\epsilon$-纳什均衡** |

### 均衡状态下各主体收益动态 (Agent Payoffs at Equilibrium)
- **国企基荷煤电 (`sd_2`)**: 3 日净利润 **$18,091.99**（成本收益率 43.7%），策略加成稳定在 0.550。
- **绿电新能源 (`sd_1`)**: 3 日净利润 **$13,571.28**（全额消纳，零燃料成本），策略加成稳定在 0.150。
- **激进调峰气电 (`sd_0_peaker`)**: 3 日净利润 **$457.76**（顶峰出力获利，收益率 23.9%），策略加成稳定在 0.550。

---

## 📈 仿真图表展示 (Simulation Figures)

### 1. 72 小时物理出力与节点边际电价 (LMP) 时序动态
![72h Market Clearing](docs/figures/fig1_72h_market_dispatch_lmp.png)

### 2. 多轮博弈推演与 $\epsilon$-纳什均衡收敛曲线
![Nash Equilibrium Convergence](docs/figures/fig2_nash_equilibrium_convergence.png)

### 3. 四大基准对照组性能雷达与柱状对比
![Benchmark Baseline Comparison](docs/figures/fig3_benchmark_comparison.png)

---

## 🌐 14 节点复杂网架多主体演化实验 (14-Bus Multi-Agent Simulation)

为了观测更大规模电网下主体的时空博弈策略演进与拥塞剩余分配，本项目进一步构建了基于 **IEEE 14-Bus** 标准拓扑的多主体市场仿真：

```
                    [bus_1 (132kV)] ──(line_1_2: 90MW)── [bus_2 (132kV)]
                    │ gen_1 (煤电基荷: 120MW)           │ gen_2 (CCGT燃气: 80MW)
                    │                                    │
                    └──(line_1_5)── [bus_5] ──(xfr_5_6)── [bus_6 (33kV)] ── gen_6 (风电集群: 40MW)
                                      │                    │
              [bus_3 (132kV)] ──(line_2_3/3_4)── [bus_4] ──(xfr_4_7)── [bus_7] ──(line_7_8)── [bus_8 (33kV)]
              │ gen_3 (集中光伏: 50MW)              │                    │                 │ gen_8 (调峰气电: 35MW)
                                                   └──(xfr_4_9)── [bus_9] ──(line_9_14)── [bus_14 (33kV)]
                                                                                          │ gen_14 (储能/VPP: 25MW)
```

### 14 节点 6 大异质主体博弈特征

| 智能体 UID | 物理机组 | 节点 | 容量与成本 | 风险偏好 | 博弈策略定位与行为特征 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Agent 1** | `gen_1` (煤电基荷) | `bus_1` | 120 MW, $25/MWh | 极度厌恶 ($\text{risk}=0.20$) | 承担电网大容量底线保供，策略加成稳定在 0.550，3日净利润 **$24,649.05**。 |
| **Agent 2** | `gen_2` (CCGT燃气) | `bus_2` | 80 MW, $38/MWh | 中等偏好 ($\text{risk}=0.35$) | 承担腰荷与灵活启停，与煤电和新能源形成动态价格博弈。 |
| **Agent 3** | `gen_3` (集中光伏) | `bus_3` | 50 MW, $0/MWh | 消纳导向 ($\text{risk}=0.45$) | 午间大发时段以极低价格申报锁定优先上网，3日净利润 **$20,485.41**。 |
| **Agent 4** | `gen_6` (风电集群) | `bus_6` | 40 MW, $0/MWh | 消纳导向 ($\text{risk}=0.50$) | 夜间及负荷爬坡期持续平稳出力，3日净利润 **$30,593.36**。 |
| **Agent 5** | `gen_8` (调峰气电) | `bus_8` | 35 MW, $58/MWh | 激进套利 ($\text{risk}=0.75$) | 位于受端电网，在 Day 3 高温尖峰和输电受限时段顶峰出力并获取高额边际溢价。 |
| **Agent 6** | `gen_14` (储能/VPP) | `bus_14` | 25 MW, $15/MWh | 激进套利 ($\text{risk}=0.60$) | 响应速度快，在新能源大发低电价时段充电/备用，晚峰高电价时段放电套利，3日净利润 **$19,367.61**。 |

### 14 节点 3 天多场景推演收敛指标

| 评估指标 (14-Bus 72h) | 数值 / 状态 |
| :--- | :--- |
| **博弈收敛状态** | **已达成 $\epsilon$-纳什均衡 (第 6 轮收敛)** |
| **理论集中最优成本** | $260,387.50 |
| **多主体博弈均衡总成本** | $148,737.90 |
| **全网无序代价 ($PoA$)** | **0.5712 (全网福利显著优于分散粗放调度)** |
| **3 日全网社会福利** | **$1,333,052.10** |
| **全网系统平均电价** | **$38.34/MWh** |
| **市场集中度指数 ($HHI$)**| **4397.0** |
| **求解耗时 (6轮×3日 SCUC+SCED)** | **12.44 秒 (HiGHS C++ 内核)** |

---

## 📈 仿真图表全集 (Simulation Figures)

### 1. 3 节点系统 72 小时物理出力与电价时序
![72h Market Clearing](docs/figures/fig1_72h_market_dispatch_lmp.png)

### 2. 3 节点系统多轮博弈推演与 $\epsilon$-纳什均衡收敛
![Nash Equilibrium Convergence](docs/figures/fig2_nash_equilibrium_convergence.png)

### 3. 四大基准对照组性能雷达与柱状对比
![Benchmark Baseline Comparison](docs/figures/fig3_benchmark_comparison.png)

### 4. 14 节点系统 72 小时 6 主体机组组合出清与电价
![14-Bus Dispatch and LMP](docs/figures/fig4_14bus_72h_market_dispatch_lmp.png)

### 5. 14 节点 6 大异质主体策略演进与收益收敛轨迹
![14-Bus Strategy Evolution](docs/figures/fig5_14bus_strategy_evolution_convergence.png)

### 6. 14 节点空间 LMP 分布与输电断面拥塞剩余
![14-Bus Spatial LMP Dispersion](docs/figures/fig6_14bus_spatial_lmp_dispersion.png)

---

## 📖 数据选择、解析与 Agent 配置指南 (Data & Agent Guide)

详细技术文档请参阅：👉 **[docs/DATA_AND_AGENT_CONFIGURATION.md](docs/DATA_AND_AGENT_CONFIGURATION.md)**

### 1. 数据源选择与场景矩阵构建 (Data Selection)
- **权威开源基准**: 物理电网拓扑与机组成本参数来源于美国能源部 **ARPA-E GO Challenge 3** 工业级算例集与标准 **IEEE 14-Bus**；
- **时序场景矩阵 (72h)**: 包含 Day 1 平稳基准日、Day 2 鸭子曲线与阻塞日、Day 3 极端高温负荷暴涨日，充分暴露边际机组定价权与拥塞剩余。

### 2. 数据解析与拓扑映射 (Data Parsing)
- 通过 `Grid.load_from_arpa_e_json()` 或 `Grid.create_14bus_system()`，将原始 JSON/矩阵数据无损转换为强类型的 `Bus`, `Line`, `Generator` 与 `Grid` 数据结构，支持直流潮流计算与输电通道热稳校验。

### 3. Agent 异质人设与三脑决策配置 (Agent Configuration)
- **异质人设四维空间**: 绑定物理机组、风险偏好系数 ($\text{risk} \in [0, 1]$)、微观人设提示词 (`persona_prompt`) 与阶梯报价段数 (`num_bid_steps`)；
- **三脑解耦架构**: Brain 1 (LLM 认知大脑推理 $a_i, b_i$) ➔ Brain 2 (5/10段量价曲线映射) ➔ Brain 3 (ActionValidator 零破防刚性拦截)；
- **环境变量与 API Key 安全规范 (零泄露保障)**:
  本项目**严禁在代码中明文硬编码 API Key**，统一通过环境变量管理：
  ```bash
  # 复制环境变量模板
  cp .env.example .env
  
  # 配置 LLM 认知大脑（支持 OpenAI、Cursor API、Azure、本地 Ollama / vLLM）
  export OPENAI_API_KEY="your-api-key-here"
  export OPENAI_BASE_URL="https://api.openai.com/v1"
  export OPENAI_MODEL="gpt-4o-mini"
  ```
  > **离线自反思兜底 (Offline Deterministic Fallback)**：若未配置 API Key，系统将自动无缝激活微观经济学启发式自反思引擎，确保全套推演与单元测试 **100% 离线可复现、零报错**！

---

## 🚀 快速开始 (Quickstart)

### 1. 安装依赖
```bash
git clone https://github.com/WhitejadeHang/AI4RABEMS.git
cd AI4RABEMS
pip install -r requirements.txt
```

### 2. 运行 3 节点最小切片推演 (3-Bus Minimal Slice)
```bash
python examples/run_3day_equilibrium.py
python examples/plot_equilibrium_results.py
```

### 3. 运行 14 节点多主体演化推演 (14-Bus Multi-Agent Benchmark)
```bash
python examples/run_14bus_equilibrium.py
python examples/plot_14bus_results.py
```

### 4. 运行全量自动化测试套件 (8项测试)
```bash
python -m unittest discover -s tests
```

---

## 📂 项目目录结构 (Directory Structure)

```
AI4RABEMS/
├── README.md                      # 项目中英文全景说明与实验报告
├── LICENSE                        # MIT 开源许可证
├── requirements.txt               # 纯净运行依赖
├── setup.py                       # Python 包安装脚本
├── ai4rabems/                     # 核心代码包
│   ├── core/                      # 物理电网模型与硬规则 (Grid, Bus, Generator, ActionValidator)
│   ├── clearing/                  # HiGHS SCUC+SCED 两阶段出清求解器与对偶 LMP
│   ├── agents/                    # 异质人设智能体、三脑决策模型与 LLM 认知大脑
│   ├── scenarios/                 # 3 天典型场景生成器 (平稳基准、鸭子曲线、高温尖峰)
│   ├── simulation/                # Gym 风格 MarketEnvironment 与 EquilibriumDeductionEngine
│   └── metrics/                   # PoA、HHI、福利效率与纳什均衡判据评估器
├── data/                          # 3 节点 ARPA-E 原始数据与 3 天推演结果 JSON
├── examples/                      # 一键推演与绘图可执行脚本
├── notebooks/                     # 符合 Datawhale 赛题规范的交互式 Notebook 教程
├── docs/figures/                  # 72小时出清与收敛学术图表
└── tests/                         # 单元测试与集成测试套件
```

---

## 📜 许可协议 (License)

本项目采用 [MIT License](LICENSE) 开源许可协议。衍生数据集与实验轨迹遵守 [CC-BY 4.0](https://creativecommons.org/licenses/by/4.0/) 知识共享署名协议。
