# AI4RABEMS: AI for Research Agent-Based Electric Market Simulation

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License">
  <img src="https://img.shields.io/badge/Python-3.9%2B-brightgreen.svg" alt="Python">
  <img src="https://img.shields.io/badge/Solver-HiGHS%20C%2B%2B-orange.svg" alt="HiGHS Solver">
  <img src="https://img.shields.io/badge/Benchmark-ARPA--E%20GO%20Challenge%203-purple.svg" alt="ARPA-E GO Challenge 3">
  <img src="https://img.shields.io/badge/Competition-AI4S%20GOAI%202026-red.svg" alt="AI4S 2026">
  <img src="https://img.shields.io/badge/Build-Passing-success.svg" alt="Build Status">
</p>

**AI4RABEMS** (AI for Research Agent-Based Electric Market Simulation) 是面向电力现货市场多主体博弈、复杂适应系统（CAS）演化与纳什均衡推演的开源仿真与决策研究平台。本项目严格遵循世界人工智能开源大赛（GOAI）AI for Research (AI4S) 赛道标准规范，基于美国能源部 **ARPA-E Grid Optimization (GO) Competition Challenge 3** 权威开源数据集进行物理电网与市场规则落地。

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

## 📅 3 天多场景矩阵 (3-Day Multi-Scenario Cases)

- **Day 1: 平稳基准日 (Baseline Normal Demand)**
  标准双峰负荷（峰值 35 MW），光伏平稳出力，全网备用充裕无拥塞，验证基础竞争报价与基准出清（平均 LMP $\sim \$30.92/\text{MWh}$）。
- **Day 2: 鸭子曲线与反调峰日 (High Solar Duck Curve & Congestion)**
  午间光伏大发（近 30 MW 全发）导致净负荷深谷，变压器潮流接近上限，光伏节点 `bus_2` 电价跌至低谷，负荷中心维持常价，检验边际定价空间分化（平均 LMP $\sim \$25.35/\text{MWh}$）。
- **Day 3: 极端高温负荷尖峰冲击日 (Extreme Heatwave Peak Surge)**
  傍晚负荷暴涨 30%（峰值达 50.4 MW），光伏归零，煤电满发（45 MW），调峰机组必开并设定边际出清价（平均 LMP $\sim \$48.04/\text{MWh}$）。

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

## 🚀 快速开始 (Quickstart)

### 1. 安装依赖
```bash
git clone https://github.com/WhitejadeHang/AI4RABEMS.git
cd AI4RABEMS
pip install -r requirements.txt
```

### 2. 运行 3 天多场景 Agent 均衡推演
```bash
python examples/run_3day_equilibrium.py
```

### 3. 生成高清学术图表
```bash
python examples/plot_equilibrium_results.py
```

### 4. 运行全量自动化测试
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
