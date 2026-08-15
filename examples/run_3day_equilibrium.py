#!/usr/bin/env python
"""
AI4RABEMS: 3-Node 3-Day Multi-Scenario Agent Equilibrium Deduction
===================================================================
Executes iterative game deduction of 3 grounded heterogeneous agents
(State-Owned Coal, Renewable Solar, Peaking Gas/VPP) across 3 scenario days:
  - Day 1: Baseline Normal Demand
  - Day 2: High Renewable Duck Curve & Transmission Congestion
  - Day 3: Extreme Heatwave Peak Demand Surge
"""

import os
import sys
import json

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from ai4rabems.core.grid import Grid
from ai4rabems.simulation.equilibrium_engine import EquilibriumDeductionEngine

def main():
    print("=" * 80)
    print("      AI4RABEMS: AGENT-BASED ELECTRIC MARKET EQUILIBRIUM SIMULATION       ")
    print("             ARPA-E GO Challenge 3 (3-Bus C3S0N00003D1 Minimal Slice)     ")
    print("=" * 80)
    
    # 1. Initialize 3-bus grid grounded in dataset
    grid = Grid.create_3bus_c3s0()
    
    # 2. Initialize Equilibrium Engine (6 rounds of 3-day game deduction)
    engine = EquilibriumDeductionEngine(
        grid=grid,
        max_rounds=6,
        epsilon_strategy=0.015,
        epsilon_profit=0.02
    )
    
    # 3. Execute deduction
    result = engine.run_deduction(verbose=True)
    
    # 4. Print formatted equilibrium table
    summary = result.final_equilibrium_summary
    print("\n" + "=" * 80)
    print("                       FINAL EQUILIBRIUM STATE REPORT                     ")
    print("=" * 80)
    print(f"Convergence Status        : {'CONVERGED' if result.is_converged else 'STEADY'}")
    print(f"Equilibrium Reached Round : Round {result.converged_round or result.total_rounds}")
    print(f"Theoretical Ideal Cost    : ${summary['ideal_centralized_cost']:,.2f} (PoA = 1.0000)")
    print(f"Agent Equilibrium Cost    : ${summary['final_3day_production_cost']:,.2f}")
    print(f"Price of Anarchy (PoA)    : {summary['final_poa']:.4f} (Social Efficiency: {(1.0/summary['final_poa'])*100:.2f}%)")
    print(f"3-Day Social Welfare      : ${summary['final_3day_social_welfare']:,.2f}")
    print(f"System Average LMP        : ${summary['final_avg_lmp']:.2f}/MWh")
    print(f"Market Concentration HHI  : {summary['final_hhi']:.1f}")
    print(f"Total Computation Time    : {summary['elapsed_seconds']:.2f} seconds")
    print("-" * 80)
    print("Agent Payoff & Strategy Summary at Equilibrium:")
    for uid, profit in summary['agent_final_profits'].items():
        strat = summary['agent_final_strategies'][uid]
        margin = summary['agent_final_margins'][uid]
        print(f"  - Unit {uid:12s} | Profit: ${profit:9,.2f} | Margin: {margin:7.1f}% | Markup: {strat.get('markup_factor',0):.3f} | Withholding: {strat.get('withholding_factor',0):.3f}")
    print("=" * 80 + "\n")
    
    # 5. Save results to JSON
    output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
    os.makedirs(output_dir, exist_ok=True)
    out_file = os.path.join(output_dir, '3day_equilibrium_results.json')
    with open(out_file, 'w', encoding='utf-8') as f:
        export_data = {
            "converged": result.is_converged,
            "converged_round": result.converged_round,
            "ideal_baseline_cost": result.ideal_baseline_cost,
            "final_summary": result.final_equilibrium_summary,
            "daily_history": result.daily_clearing_history
        }
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    print(f"Saved equilibrium trajectory to -> {out_file}")

if __name__ == '__main__':
    main()
