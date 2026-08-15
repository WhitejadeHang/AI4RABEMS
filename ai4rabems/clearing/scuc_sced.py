import time
import math
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass, field
import highspy
from ai4rabems.core.grid import Grid

@dataclass
class ClearingResult:
    day: int
    success: bool
    hourly_lmps: Dict[str, List[float]]  # bus_uid -> 24h LMP ($/MWh)
    system_avg_lmp: List[float]          # 24h system average LMP
    hourly_dispatch: Dict[str, List[float]] # gen_uid -> 24h MW output
    unit_commitment: Dict[str, List[int]]   # gen_uid -> 24h on/off status
    line_flows: Dict[str, List[float]]      # line_uid -> 24h MW power flow
    total_payment: float                 # Total market energy payment ($)
    total_production_cost: float         # True marginal + no-load + startup cost ($)
    social_welfare: float                # Gross consumer utility - total production cost ($)
    congestion_surplus: float            # Congestion rent ($)
    solve_time_seconds: float
    solver_status: str

class MarketClearingEngine:
    """
    Day-Ahead Electricity Spot Market Clearing Engine:
      1. SCUC (Security-Constrained Unit Commitment - MILP)
      2. SCED (Security-Constrained Economic Dispatch with DC Power Flow - LP)
    Uses high-performance HiGHS solver (highspy) to compute exact nodal LMPs via LP duals.
    """
    def __init__(self, grid: Grid, time_limit: float = 15.0):
        self.grid = grid
        self.time_limit = time_limit

    def solve_day_ahead_market(
        self,
        day: int,
        hourly_bus_load: Dict[str, List[float]],
        bids: Dict[str, List[List[Tuple[float, float]]]],
        solar_capacity_factor: Optional[List[float]] = None
    ) -> ClearingResult:
        """
        Clears 24 hours of day-ahead spot market.
        
        Args:
          day: Day index (1, 2, 3...)
          hourly_bus_load: Dict mapping bus_uid -> list of 24 load values (MW)
          bids: Dict mapping gen_uid -> list of 24 hourly bid curves [(price, mw_quantity), ...]
          solar_capacity_factor: List of 24 multipliers for renewable availability (0.0 to 1.0)
        """
        t0 = time.time()
        hours = 24
        gen_list = list(self.grid.generators.values())
        bus_list = list(self.grid.buses.values())
        line_list = list(self.grid.lines.values())
        
        # Calculate hourly total load
        total_load_h = [sum(hourly_bus_load.get(b.uid, [0.0]*hours)[t] for b in bus_list) for t in range(hours)]
        
        # Determine actual hourly Pmax for each generator (e.g. solar & wind availability)
        avail_pmax: Dict[str, List[float]] = {}
        for g in gen_list:
            if g.gen_type == "Solar" and solar_capacity_factor is not None:
                avail_pmax[g.uid] = [round(g.p_max * max(0.0, min(1.0, solar_capacity_factor[t])), 2) for t in range(hours)]
            elif g.gen_type == "Wind":
                # Wind profile: steady output with higher evening/night wind
                avail_pmax[g.uid] = [round(g.p_max * (0.50 + 0.20 * math.cos(t / 24 * 2 * math.pi)), 2) for t in range(hours)]
            else:
                avail_pmax[g.uid] = [g.p_max] * hours

        # =========================================================================
        # Stage 1: SCUC (MILP Network-Constrained Unit Commitment)
        # =========================================================================
        h_uc = highspy.Highs()
        h_uc.silent()
        h_uc.setOptionValue("time_limit", self.time_limit)
        h_uc.setOptionValue("mip_rel_gap", 0.01)

        u: Dict[Tuple[str, int], Any] = {}
        v: Dict[Tuple[str, int], Any] = {}
        p_uc: Dict[Tuple[str, int], Any] = {}
        theta_uc: Dict[Tuple[str, int], Any] = {}

        for t in range(hours):
            for b in bus_list:
                if b.uid == bus_list[0].uid:
                    theta_uc[(b.uid, t)] = h_uc.addVariable(lb=0.0, ub=0.0)
                else:
                    theta_uc[(b.uid, t)] = h_uc.addVariable(lb=-3.1415, ub=3.1415)

            for g in gen_list:
                u[(g.uid, t)] = h_uc.addVariable(lb=0, ub=1, type=highspy.HighsVarType.kInteger)
                v[(g.uid, t)] = h_uc.addVariable(lb=0, ub=1, type=highspy.HighsVarType.kInteger)
                p_uc[(g.uid, t)] = h_uc.addVariable(lb=0, ub=avail_pmax[g.uid][t], type=highspy.HighsVarType.kContinuous)

        # UC Constraints
        for t in range(hours):
            # Nodal power balance with DC power flow
            for b in bus_list:
                gen_at_b = [p_uc[(g.uid, t)] for g in gen_list if g.bus_uid == b.uid]
                gen_expr = sum(gen_at_b) if gen_at_b else 0.0
                
                flow_expr = 0.0
                for l in line_list:
                    susceptance = (self.grid.base_mva / l.x)
                    if l.fr_bus == b.uid:
                        flow_expr += susceptance * (theta_uc[(l.fr_bus, t)] - theta_uc[(l.to_bus, t)])
                    elif l.to_bus == b.uid:
                        flow_expr += susceptance * (theta_uc[(l.to_bus, t)] - theta_uc[(l.fr_bus, t)])
                        
                load_b = hourly_bus_load.get(b.uid, [0.0]*hours)[t]
                h_uc.addConstr(gen_expr - flow_expr == load_b)

            # Line thermal limits
            for l in line_list:
                susceptance = (self.grid.base_mva / l.x)
                line_flow = susceptance * (theta_uc[(l.fr_bus, t)] - theta_uc[(l.to_bus, t)])
                h_uc.addConstr(line_flow <= l.mva_limit)
                h_uc.addConstr(line_flow >= -l.mva_limit)
            
            for g in gen_list:
                # Capacity limits
                h_uc.addConstr(p_uc[(g.uid, t)] >= u[(g.uid, t)] * g.p_min)
                h_uc.addConstr(p_uc[(g.uid, t)] <= u[(g.uid, t)] * avail_pmax[g.uid][t])
                
                # Startup constraint
                if t == 0:
                    h_uc.addConstr(v[(g.uid, t)] >= u[(g.uid, t)] - 1)
                else:
                    h_uc.addConstr(v[(g.uid, t)] >= u[(g.uid, t)] - u[(g.uid, t-1)])
                    # Ramping limits
                    h_uc.addConstr(p_uc[(g.uid, t)] - p_uc[(g.uid, t-1)] <= g.ramp_up)
                    h_uc.addConstr(p_uc[(g.uid, t-1)] - p_uc[(g.uid, t)] <= g.ramp_down)

        # UC Objective
        uc_obj_expr = []
        for t in range(hours):
            for g in gen_list:
                g_bids = bids[g.uid][t]
                avg_bid_price = sum(p for (p, q) in g_bids) / max(1, len(g_bids)) if g_bids else g.marginal_cost
                uc_obj_expr.append(p_uc[(g.uid, t)] * avg_bid_price)
                uc_obj_expr.append(u[(g.uid, t)] * g.no_load_cost)
                uc_obj_expr.append(v[(g.uid, t)] * g.startup_cost)

        h_uc.minimize(sum(uc_obj_expr))
        h_uc.solve()
        
        # Extract fixed unit commitments
        u_fixed: Dict[str, List[int]] = {g.uid: [1]*hours for g in gen_list}
        if h_uc.getModelStatus() == highspy.HighsModelStatus.kOptimal:
            for g in gen_list:
                u_fixed[g.uid] = [int(round(h_uc.val(u[(g.uid, t)]))) for t in range(hours)]

        # =========================================================================
        # Stage 2: SCED (LP Economic Dispatch & DC Power Flow for exact Nodal LMPs)
        # =========================================================================
        h_ed = highspy.Highs()
        h_ed.silent()

        # Step quantities
        p_ed: Dict[Tuple[str, int, int], Any] = {}
        theta: Dict[Tuple[str, int], Any] = {}

        for t in range(hours):
            for b in bus_list:
                # Reference bus angle is fixed to 0
                if b.uid == bus_list[0].uid:
                    theta[(b.uid, t)] = h_ed.addVariable(lb=0.0, ub=0.0)
                else:
                    theta[(b.uid, t)] = h_ed.addVariable(lb=-3.1415, ub=3.1415)

            for g in gen_list:
                g_bids = bids[g.uid][t]
                is_on = u_fixed[g.uid][t]
                # Scale step bounds by solar availability if renewable
                cap_factor = (avail_pmax[g.uid][t] / g.p_max) if g.p_max > 0 else 1.0
                
                for k, (step_p, step_q) in enumerate(g_bids):
                    step_ub = step_q * is_on * cap_factor
                    p_ed[(g.uid, t, k)] = h_ed.addVariable(lb=0.0, ub=step_ub)

        # Nodal Power Balance Constraints (Dual values = Locational Marginal Prices LMPs)
        nodal_constrs: Dict[Tuple[str, int], Any] = {}
        for t in range(hours):
            for b in bus_list:
                # 1. Total Generation at bus b
                gen_at_b = [p_ed[(g.uid, t, k)] for g in gen_list if g.bus_uid == b.uid for k in range(len(bids[g.uid][t]))]
                gen_expr = sum(gen_at_b) if gen_at_b else 0.0
                
                # 2. Transmission Inflow / Outflow (DC Power Flow F_ij = (theta_i - theta_j) / x_ij * BaseMVA)
                flow_expr = 0.0
                for l in line_list:
                    susceptance = (self.grid.base_mva / l.x)
                    if l.fr_bus == b.uid:
                        flow_expr += susceptance * (theta[(l.fr_bus, t)] - theta[(l.to_bus, t)])
                    elif l.to_bus == b.uid:
                        flow_expr += susceptance * (theta[(l.to_bus, t)] - theta[(l.fr_bus, t)])
                        
                load_b = hourly_bus_load.get(b.uid, [0.0]*hours)[t]
                nodal_constrs[(b.uid, t)] = h_ed.addConstr(gen_expr - flow_expr == load_b)

            # Line Thermal Limits
            for l in line_list:
                susceptance = (self.grid.base_mva / l.x)
                line_flow = susceptance * (theta[(l.fr_bus, t)] - theta[(l.to_bus, t)])
                h_ed.addConstr(line_flow <= l.mva_limit)
                h_ed.addConstr(line_flow >= -l.mva_limit)

            # Generator Min/Max Output Limits
            for g in gen_list:
                is_on = u_fixed[g.uid][t]
                p_sum = sum(p_ed[(g.uid, t, k)] for k in range(len(bids[g.uid][t])))
                h_ed.addConstr(p_sum >= is_on * g.p_min)
                h_ed.addConstr(p_sum <= is_on * avail_pmax[g.uid][t])

        # SCED Objective: Minimize total bid cost
        ed_obj_expr = []
        for t in range(hours):
            for g in gen_list:
                g_bids = bids[g.uid][t]
                for k, (step_p, step_q) in enumerate(g_bids):
                    ed_obj_expr.append(p_ed[(g.uid, t, k)] * step_p)

        h_ed.minimize(sum(ed_obj_expr))
        h_ed.solve()

        # =========================================================================
        # Extraction & Post-processing
        # =========================================================================
        status_str = str(h_ed.getModelStatus())
        is_success = (h_ed.getModelStatus() == highspy.HighsModelStatus.kOptimal)
        
        hourly_lmps: Dict[str, List[float]] = {b.uid: [] for b in bus_list}
        hourly_dispatch: Dict[str, List[float]] = {g.uid: [] for g in gen_list}
        line_flows: Dict[str, List[float]] = {l.uid: [] for l in line_list}
        
        total_payment = 0.0
        total_prod_cost = 0.0
        total_consumer_welfare = 0.0
        
        for t in range(hours):
            # 1. LMPs from duals of nodal balance constraints
            for b in bus_list:
                if is_success:
                    lmp_val = round(float(h_ed.constrDual(nodal_constrs[(b.uid, t)])), 2)
                else:
                    lmp_val = 50.0  # Fallback
                hourly_lmps[b.uid].append(lmp_val)

            # 2. Generator dispatch & costs
            for g in gen_list:
                if is_success:
                    dispatched_mw = round(sum(float(h_ed.val(p_ed[(g.uid, t, k)])) for k in range(len(bids[g.uid][t]))), 2)
                else:
                    dispatched_mw = 0.0
                hourly_dispatch[g.uid].append(dispatched_mw)
                
                # True physical costs
                u_val = u_fixed[g.uid][t]
                true_cost = dispatched_mw * g.marginal_cost + u_val * g.no_load_cost
                total_prod_cost += true_cost
                
                # Market payment to generator at local nodal LMP
                local_lmp = hourly_lmps[g.bus_uid][t]
                total_payment += dispatched_mw * local_lmp

            # 3. Line flows
            for l in line_list:
                if is_success:
                    susceptance = (self.grid.base_mva / l.x)
                    th_fr = float(h_ed.val(theta[(l.fr_bus, t)]))
                    th_to = float(h_ed.val(theta[(l.to_bus, t)]))
                    flow = round(susceptance * (th_fr - th_to), 2)
                else:
                    flow = 0.0
                line_flows[l.uid].append(flow)
                
            # Gross consumer value
            total_consumer_welfare += total_load_h[t] * 120.0  # Value of Lost Load benchmark

        # Average system LMP
        sys_avg_lmp = [round(sum(hourly_lmps[b.uid][t] for b in bus_list) / len(bus_list), 2) for t in range(hours)]
        
        # Congestion surplus (Load payments - Generator revenues)
        load_payment = sum(hourly_bus_load.get(b.uid, [0.0]*hours)[t] * hourly_lmps[b.uid][t] for b in bus_list for t in range(hours))
        congestion_surplus = round(max(0.0, load_payment - total_payment), 2)
        social_welfare = round(total_consumer_welfare - total_prod_cost, 2)

        return ClearingResult(
            day=day,
            success=is_success,
            hourly_lmps=hourly_lmps,
            system_avg_lmp=sys_avg_lmp,
            hourly_dispatch=hourly_dispatch,
            unit_commitment=u_fixed,
            line_flows=line_flows,
            total_payment=round(total_payment, 2),
            total_production_cost=round(total_prod_cost, 2),
            social_welfare=social_welfare,
            congestion_surplus=congestion_surplus,
            solve_time_seconds=round(time.time() - t0, 4),
            solver_status=status_str
        )
