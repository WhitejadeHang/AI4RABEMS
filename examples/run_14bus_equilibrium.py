#!/usr/bin/env python
"""
AI4RABEMS: 14-Bus Multi-Agent Electric Market Equilibrium Deduction
====================================================================
Simulates 6 Heterogeneous Agents across the IEEE 14-Bus System:
  - Agent 1: Huaneng Coal Base-load SOE (gen_1 @ bus_1, 120 MW)
  - Agent 2: Guoneng CCGT Gas Merchant (gen_2 @ bus_2, 80 MW)
  - Agent 3: Clean Energy Solar IPP (gen_3 @ bus_3, 50 MW)
  - Agent 4: Wind Power Collective (gen_6 @ bus_6, 40 MW)
  - Agent 5: Aggressive Fast Peaker Gas (gen_8 @ bus_8, 35 MW)
  - Agent 6: Battery Energy Storage & VPP (gen_14 @ bus_14, 25 MW)

Across 3 Scenario Days:
  - Day 1: Baseline Normal Multi-Bus Demand (240 MW peak)
  - Day 2: High Renewable & Transmission Congestion on corridor line_1_2 / xfr_4_7
  - Day 3: Extreme Heatwave Peak Demand Surge (295 MW peak)
"""

import os
import sys
import json

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ai4rabems.core.grid import Grid
from ai4rabems.simulation.equilibrium_engine import EquilibriumDeductionEngine

def main():
    print("=" * 85)
    print("       AI4RABEMS: 14-BUS MULTI-AGENT ELECTRIC MARKET EQUILIBRIUM SIMULATION      ")
    print("               (14 Buses, 20 Branches, 6 Grounded Heterogeneous Agents)          ")
    print("=" * 85)
    
    # 1. Initialize IEEE 14-Bus Grid
    grid = Grid.create_14bus_system()
    
    # 2. Initialize Equilibrium Engine (6 rounds of game deduction)
    engine = EquilibriumDeductionEngine(
        grid=grid,
        max_rounds=6,
        epsilon_strategy=0.02,
        epsilon_profit=0.02
    )
    
    # 3. Execute deduction
    result = engine.run_deduction(verbose=True)
    
    # 4. Print final report
    summary = result.final_equilibrium_summary
    print("\n" + "=" * 85)
    print("                   FINAL 14-BUS EQUILIBRIUM STATE REPORT                         ")
    print("=" * 85)
    print(f"Convergence Status        : {'CONVERGED' if result.is_converged else 'STEADY'}")
    print(f"Equilibrium Reached Round : Round {result.converged_round or result.total_rounds}")
    print(f"Theoretical Ideal Cost    : ${summary['ideal_centralized_cost']:,.2f} (PoA = 1.0000)")
    print(f"Agent Equilibrium Cost    : ${summary['final_3day_production_cost']:,.2f}")
    print(f"Price of Anarchy (PoA)    : {summary['final_poa']:.4f} (Social Efficiency: {(1.0/summary['final_poa'])*100:.2f}%)")
    print(f"3-Day Social Welfare      : ${summary['final_3day_social_welfare']:,.2f}")
    print(f"System Average LMP        : ${summary['final_avg_lmp']:.2f}/MWh")
    print(f"Market Concentration HHI  : {summary['final_hhi']:.1f}")
    print(f"Total Computation Time    : {summary['elapsed_seconds']:.2f} seconds")
    print("-" * 85)
    print("Agent Payoff & Strategy Summary at Equilibrium:")
    for uid, profit in summary['agent_final_profits'].items():
        strat = summary['agent_final_strategies'][uid]
        margin = summary['agent_final_margins'][uid]
        print(f"  - Unit {uid:10s} ({grid.generators[uid].gen_type:7s} @ {grid.generators[uid].bus_uid:6s}) | Profit: ${profit:10,.2f} | Margin: {margin:6.1f}% | Markup: {strat.get('markup_factor',0):.3f}")
    print("=" * 85 + "\n")
    
    # 5. Save results to JSON
    output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    os.makedirs(output_dir, exist_ok=True)
    out_file = os.path.join(output_dir, '14bus_equilibrium_results.json')
    with open(out_file, 'w', encoding='utf-8') as f:
        export_data = {
            "converged": result.is_converged,
            "converged_round": result.converged_round,
            "ideal_baseline_cost": result.ideal_baseline_cost,
            "final_summary": result.final_equilibrium_summary,
            "daily_history": result.daily_clearing_history
        }
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    print(f"Saved 14-bus equilibrium trajectory to -> {out_file}")

if __name__ == '__main__':
    main()
