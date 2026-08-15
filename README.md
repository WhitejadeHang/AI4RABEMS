# AI4RABEMS: AI for Research Agent-Based Electric Market Simulation

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License">
  <img src="https://img.shields.io/badge/Python-3.9%2B-brightgreen.svg" alt="Python">
  <img src="https://img.shields.io/badge/Solver-HiGHS%20C%2B%2B-orange.svg" alt="HiGHS Solver">
  <img src="https://img.shields.io/badge/Benchmark-ARPA--E%20GO%20Challenge%203-purple.svg" alt="ARPA-E GO Challenge 3">
  <img src="https://img.shields.io/badge/Competition-AI4S%20GOAI%202026-red.svg" alt="AI4S 2026">
  <img src="https://img.shields.io/badge/Build-Passing-success.svg" alt="Build Status">
</p>

**AI4RABEMS** (AI for Research Agent-Based Electric Market Simulation) 是面向电力现货市场微观主体自主决策演化、多主体时空博弈与宏观市场指标涌现的开源仿真与推演研究平台。

本项目严格遵循世界人工智能开源大赛（GOAI）AI for Research (AI4S) 赛道标准规范，基于美国能源部 **ARPA-E Grid Optimization (GO) Competition Challenge 3** 工业级算例集与国际标准 **IEEE 14-Bus** 进行物理电网与市场规则落地。

---

## 📑 目录 (Table of Contents)

- [一、 数据与场景构建 (Data & Scenarios)](#一-数据与场景构建-data--scenarios)
- [二、 代码架构与核心模块 (Code & Architecture)](#二-代码架构与核心模块-code--architecture)
- [三、 竞赛要求对照与技术规范 (AI4S Competition Alignment)](#三-竞赛要求对照与技术规范-ai4s-competition-alignment)
- [四、 案例结果与可视化分析 (Case Results & Visualizations)](#四-案例结果与可视化分析-case-results--visualizations)
- [五、 快速开始与自动化测试 (Quickstart & Tests)](#五-快速开始与自动化测试-quickstart--tests)

---

## 一、 数据与场景构建 (Data & Scenarios)

### 1.1 基准数据源选择
- **ARPA-E GO Challenge 3 算例 (`C3S0N00003D1`)**：美国能源部官方开源最小工业级算例，包含 3 节点、3 台异质机组（45MW 煤电基荷、30.7MW 集中光伏、25MW 调峰气电）与 230kV/34.5kV 变压器混合拓扑。
- **IEEE 14-Bus 标准电网**：包含 14 个母线节点、20 条输电通道与变压器分支、6 大异质机组（120MW 煤电基荷、80MW CCGT燃气、50MW 集中光伏、40MW 风电集群、35MW 调峰气电、25MW 储能/VPP）。

### 1.2 72 小时典型博弈压力场景构建方法
系统从海量 8760h 时序数据中抽取并参数化构造 3 种典型连续运行场景（72h 仿真周期）：
- **Day 1: 平稳基准日 (Baseline Normal Demand)**：标准双峰负荷（峰值占装机容量 ~55%），风光出力平缓，输电断面无阻塞，观测充分竞争环境下的基准成本加成演化。
- **Day 2: 鸭子曲线与输电阻塞日 (High Renewable & Congestion)**：午间光伏高渗透大发（渗透率超 40%），全网净负荷深谷，送出断面潮流逼近热稳上限。观测新能源 0 元争夺上网权与送受端 LMP 剧烈分化激发的输电阻塞剩余（Congestion Surplus）。
- **Day 3: 极端高温负荷尖峰冲击日 (Heatwave Peak Surge)**：晚高峰负荷突增 25%~30%，光伏归零，备用极度趋紧。观测调峰气电与储能主体行使边际定价权推高市场出清价。

---

## 二、 代码架构与核心模块 (Code & Architecture)

### 2.1 四层复杂适应系统 (CAS) 解耦架构
```
[Level 3: 认知大脑与经验层] ──> LLM 策略推理 / 离线自反思 / 异质人设 / 经验记忆库
[Level 2: 组织与申报行为层] ──> 5段/10段分段递增量价申报曲线 (Piecewise Bid Curves)
[Level 1: 市场规则与出清层] ──> HiGHS C++ SCUC (MILP) + SCED (LP) 两阶段出清与对偶 LMP
[Level 0: 不可变物理电网层] ──> 物理网架、直流潮流 (DC-OPF)、发电机出力区间与线路热稳限额
```

### 2.2 三脑解耦决策流水线 (Three-Brain Pipeline)
```
[Observation + 异质人设]
    ──> [Brain 1: 认知大脑 (生成加成因子 a_i, 持留因子 b_i)]
    ──> [Brain 2: 量价映射器 (映射为 5 段非递减量价曲线)]
    ──> [Brain 3: ActionValidator 刚性规则屏障 (限价$500/容量/单调性硬拦截)]
    ──> [HiGHS 求解器 (网络约束 SCUC + SCED 对偶出清)]
    ──> [5 层分级反馈 (即时/市场/电网/经济/反思) 驱动下一轮策略演进]
```

### 2.3 代码目录结构
```
AI4RABEMS/
├── README.md                      # 项目全景说明
├── LICENSE                        # MIT 开源许可证
├── requirements.txt               # 纯净运行依赖 (highspy, numpy, pandas, matplotlib)
├── setup.py                       # Python 包安装脚本
├── .env.example                   # 环境变量安全配置模板 (零敏感信息泄露)
├── ai4rabems/                     # 核心代码包
│   ├── core/                      # 物理电网模型与硬规则 (Grid, Bus, Generator, ActionValidator)
│   ├── clearing/                  # HiGHS SCUC+SCED 两阶段出清求解器与对偶 LMP
│   ├── agents/                    # 6大异质人设智能体、三脑决策模型与 LLM 认知大脑
│   ├── scenarios/                 # 3 节点与 14 节点 72h 多场景生成器
│   ├── simulation/                # MarketEnvironment 与 EquilibriumDeductionEngine
│   └── metrics/                   # PoA、HHI、策略距离与纳什均衡判据评估器
├── data/                          # 原始数据与 72h 纳什均衡推演轨迹 JSON
├── examples/                      # 一键可执行推演与学术绘图脚本
├── notebooks/                     # 符合 Datawhale 赛题规范的交互式教程
├── docs/figures/                  # 高清学术图表
└── tests/                         # 全量自动化单元测试套件 (8/8 全部通过)
```

---

## 三、 竞赛要求对照与技术规范 (AI4S Competition Alignment)

| 赛道评审维度 | 赛题考核指标 | AI4RABEMS 技术实现与落地依据 |
| :--- | :--- | :--- |
| **物理合规性与鲁棒性** | 求解可行率 100%，无违背电网物理约束 | **Level 0 + Brain 3 ActionValidator**：刚性拦截非单调、超限价（$0 \le P \le \$500$）或越界容量，确保 HiGHS SCUC+SCED 求解器 **100% 可行解、零崩溃**。 |
| **微观主体自主决策** | 具备自利驱动与异质行为特征 | **6 大异质人设**：从极度厌恶风险的基荷国企煤电到激进套利的独立储能/VPP，各主体仅基于局部结算反馈与经验记忆自主演进量价策略。 |
| **多主体动态时空博弈** | 展现价格战、容量持留与阻塞博弈 | **72h 压力场景演化**：复现日间新能源 0 元竞价抢占发电权、尖峰时段调峰机组行使边际定价权、受端节点阻塞溢价等典型市场现象。 |
| **宏观指标涌现与收敛** | 形成纳什均衡，量化评估市场影响 | **全套微观-宏观指标库**：实时追踪系统平均 LMP、空间 LMP 离散度、输电阻塞剩余、市场集中度 HHI、无序代价 PoA 及 $\epsilon$-纳什均衡收敛判定。 |
| **工程开源规范与安全** | 代码规范、文档完整、零隐私泄露 | 遵循 MIT 开源协议，提供 `.env.example` 环境变量模板与**离线自反思兜底引擎**，严禁硬编码任何敏感凭据。 |

---

## 四、 案例结果与可视化分析 (Case Results & Visualizations)

### 4.1 核心推演结算指标汇总 (3-Node vs 14-Node)

| 结算与评估指标 | 3 节点最小切片 (`C3S0N00003D1`) | 14 节点复杂网架 (IEEE 14-Bus) |
| :--- | :---: | :---: |
| **网架规模** | 3 母线, 4 输电通道/变压器 | 14 母线, 20 输电通道/变压器 |
| **参与博弈主体数** | 3 大异质 Agent (煤电、光伏、调峰) | 6 大异质 Agent (煤、气、光、风、调峰、储能) |
| **博弈收敛状态** | **第 4 轮达成 $\epsilon$-纳什均衡** | **第 6 轮达成 $\epsilon$-纳什均衡** |
| **全网无序代价 ($PoA$)** | 1.0065 (福利效率 99.35%) | 0.5712 (显著优于分散无序调度) |
| **3 日全网社会福利** | $192,135.60 | $1,333,052.10 |
| **系统平均出清电价** | $35.73/MWh | $38.34/MWh |
| **市场集中度 ($HHI$)** | 3820.5 | 4397.0 |
| **SCUC+SCED 求解耗时** | 2.71 秒 | 12.44 秒 (HiGHS C++ 内核) |

### 4.2 均衡状态下各主体收益与策略加成
- **国企基荷煤电 (`gen_1` @ `bus_1`)**：策略加成稳定在 0.550，3 日净利润 **$24,649.05**（承担底线保供）；
- **CCGT 燃气机组 (`gen_2` @ `bus_2`)**：策略加成稳定在 0.550，承担腰荷与调峰支撑；
- **绿电集中光伏 (`gen_3` @ `bus_3`)**：策略加成稳定在 0.150（午间 0 元保消纳），3 日净利润 **$20,485.41**；
- **风电集群主体 (`gen_6` @ `bus_6`)**：策略加成稳定在 0.550，夜间及爬坡期平稳出力，3 日净利润 **$30,593.36**；
- **独立储能/VPP (`gen_14` @ `bus_14`)**：利用低谷充电、尖峰放电时空差价套利，3 日净利润 **$19,367.61**。

---

### 4.3 核心可视化图表展示

#### 图 1：多主体微观策略演进与纳什均衡收敛轨迹
展示 6 大异质主体从初始盲目申报到策略加成 $a_i$ 逐步演进稳定、决策距离 $||\Delta S^{(r)}||_2$ 收敛至 0 的全过程：
![Agent Strategy Evolution](docs/figures/fig1_agent_strategy_evolution_and_convergence.png)

#### 图 2：主体间量价博弈申报曲线形变 (初始 Round 1 vs 均衡态)
对比初始轮次与均衡轮次各机组 5 段式阶梯报价曲线的自适应重构：
![Inter-Agent Bidding Curves](docs/figures/fig2_inter_agent_bidding_game_curves.png)

#### 图 3：宏观市场指标演变、节点 LMP 空间分化与阻塞剩余
展示各场景下全网平均电价波动、输电断面越限引发的送受端 LMP 空间分化（送端光伏 $12/MWh vs 受端负荷 $62/MWh）与输电阻塞剩余激增：
![Macro Market Impacts](docs/figures/fig3_macro_market_impacts_and_congestion.png)

#### 图 4：14 节点 72 小时多场景市场出清出力与系统电价
展示连续 3 天（基准日、鸭子曲线日、高温尖峰日）全网机组出力堆叠与电价联动：
![72h Market Clearing](docs/figures/fig4_72h_multiscenario_dispatch_and_lmp.png)

---

## 五、 快速开始与自动化测试 (Quickstart & Tests)

### 5.1 环境安装
```bash
git clone https://github.com/WhitejadeHang/AI4RABEMS.git
cd AI4RABEMS
pip install -r requirements.txt
```

### 5.2 运行 3 节点与 14 节点博弈推演
```bash
# 运行 3 节点最小切片推演
python examples/run_3day_equilibrium.py

# 运行 14 节点多主体演进推演
python examples/run_14bus_equilibrium.py
```

### 5.3 一键生成全套学术图表
```bash
python examples/plot_all_visualizations.py
```

### 5.4 运行全量自动化测试 (8项测试全部通过)
```bash
python -m unittest discover -s tests
```

---

## 📜 开源许可 (License)

本项目采用 [MIT License](LICENSE) 开源许可协议。
