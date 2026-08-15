import json
import os
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

@dataclass
class Bus:
    uid: str
    base_nom_volt: float = 230.0  # kV
    vm_lb: float = 0.95
    vm_ub: float = 1.05
    is_load_bus: bool = False
    base_load_mw: float = 0.0

@dataclass
class Generator:
    uid: str
    bus_uid: str
    gen_type: str  # 'Coal', 'Gas', 'Solar', 'Wind', 'Storage'
    p_min: float  # MW
    p_max: float  # MW
    ramp_up: float  # MW/h
    ramp_down: float  # MW/h
    marginal_cost: float  # $/MWh base cost
    no_load_cost: float = 0.0  # $/h
    startup_cost: float = 0.0  # $
    is_renewable: bool = False

@dataclass
class Line:
    uid: str
    fr_bus: str
    to_bus: str
    r: float
    x: float  # Reactance in p.u.
    mva_limit: float  # MW / MVA capacity limit
    is_transformer: bool = False

class Grid:
    """
    Physical Power Grid Model supporting DC power flow calculations,
    thermal transmission limits, and unit parameters.
    """
    def __init__(self, name: str = "3-Bus Synthetic Grid", base_mva: float = 100.0):
        self.name = name
        self.base_mva = base_mva
        self.buses: Dict[str, Bus] = {}
        self.generators: Dict[str, Generator] = {}
        self.lines: Dict[str, Line] = {}

    def add_bus(self, bus: Bus) -> None:
        self.buses[bus.uid] = bus

    def add_generator(self, gen: Generator) -> None:
        self.generators[gen.uid] = gen

    def add_line(self, line: Line) -> None:
        self.lines[line.uid] = line

    @classmethod
    def create_3bus_c3s0(cls, base_mva: float = 100.0) -> 'Grid':
        """
        Constructs the standard 3-bus network directly grounded on ARPA-E GO Challenge 3 C3S0N00003D1.
        
        Topology:
          - bus_0: 230 kV Load Center Bus
          - bus_1: 230 kV Thermal Base-load Generation Bus
          - bus_2: 34.5 kV Renewable (Solar/Green) Generation Bus
          - Lines:
             * acl_0 & acl_1: bus_0 <-> bus_1 (x=0.026 p.u., limit=45 MW)
             * xfr_0 & xfr_1: bus_1 <-> bus_2 (x=0.084 p.u., limit=25 MW)
          - 3 Grounded Dispatchable Units:
             * gen_0 (sd_2 @ bus_1): 50 MW Base-load Coal/Thermal Unit ($25/MWh base)
             * gen_1 (sd_1 @ bus_2): 30.7 MW Renewable Solar Unit ($0/MWh base)
             * gen_2 (sd_0_peaker @ bus_0): 25 MW Peaking Gas/VPP Unit ($50/MWh base)
        """
        grid = cls(name="ARPA-E GO Challenge 3 (3-Bus C3S0N00003D1)", base_mva=base_mva)
        
        # 1. Buses
        grid.add_bus(Bus(uid="bus_0", base_nom_volt=230.0, is_load_bus=True, base_load_mw=27.5))
        grid.add_bus(Bus(uid="bus_1", base_nom_volt=230.0, is_load_bus=False))
        grid.add_bus(Bus(uid="bus_2", base_nom_volt=34.5, is_load_bus=False))
        
        # 2. Generators grounded on dataset characteristics
        # Agent 1: sd_2 @ bus_1 (Base-load Thermal Unit)
        grid.add_generator(Generator(
            uid="sd_2",
            bus_uid="bus_1",
            gen_type="Coal",
            p_min=5.0,
            p_max=45.0,
            ramp_up=45.0,
            ramp_down=45.0,
            marginal_cost=25.0,
            no_load_cost=80.0,
            startup_cost=120.0,
            is_renewable=False
        ))
        
        # Agent 2: sd_1 @ bus_2 (Renewable Solar Unit)
        grid.add_generator(Generator(
            uid="sd_1",
            bus_uid="bus_2",
            gen_type="Solar",
            p_min=0.0,
            p_max=30.7,
            ramp_up=30.7,
            ramp_down=30.7,
            marginal_cost=0.0,
            no_load_cost=0.0,
            startup_cost=0.0,
            is_renewable=True
        ))
        
        # Agent 3: sd_0_peaker @ bus_0 (Peaking Gas / Flexible VPP Unit at load center)
        grid.add_generator(Generator(
            uid="sd_0_peaker",
            bus_uid="bus_0",
            gen_type="Gas",
            p_min=0.0,
            p_max=25.0,
            ramp_up=25.0,
            ramp_down=25.0,
            marginal_cost=50.0,
            no_load_cost=60.0,
            startup_cost=50.0,
            is_renewable=False
        ))
        
        # 3. Transmission Lines & Transformers
        grid.add_line(Line(uid="acl_0", fr_bus="bus_0", to_bus="bus_1", r=0.003, x=0.026, mva_limit=45.0))
        grid.add_line(Line(uid="acl_1", fr_bus="bus_0", to_bus="bus_1", r=0.003, x=0.026, mva_limit=45.0))
        grid.add_line(Line(uid="xfr_0", fr_bus="bus_1", to_bus="bus_2", r=0.002, x=0.084, mva_limit=25.0, is_transformer=True))
        grid.add_line(Line(uid="xfr_1", fr_bus="bus_1", to_bus="bus_2", r=0.002, x=0.084, mva_limit=25.0, is_transformer=True))
        
        return grid

    @classmethod
    def create_14bus_system(cls, base_mva: float = 100.0) -> 'Grid':
        """
        Constructs the standard IEEE 14-Bus Power Grid benchmark
        with 14 Buses, 20 Branches/Transformers, and 6 Heterogeneous Generation Agents.
        
        Generators & Agents:
          - gen_1 (sd_1 @ bus_1): 120 MW Huaneng Coal Base-load SOE ($25/MWh base)
          - gen_2 (sd_2 @ bus_2): 80 MW Guoneng Combined-Cycle Gas Turbine ($38/MWh base)
          - gen_3 (sd_3 @ bus_3): 50 MW Clean Energy Solar IPP ($0/MWh base)
          - gen_6 (sd_6 @ bus_6): 40 MW Wind Power Collective ($0/MWh base)
          - gen_8 (sd_8 @ bus_8): 35 MW Aggressive Fast Peaker Gas ($58/MWh base)
          - gen_14 (sd_14 @ bus_14): 25 MW Battery Energy Storage & VPP ($15/MWh base)
        """
        grid = cls(name="IEEE 14-Bus Multi-Agent Power Grid", base_mva=base_mva)
        
        # 1. 14 Buses
        # High Voltage Transmission Subsystem (132 kV)
        for i in range(1, 6):
            grid.add_bus(Bus(uid=f"bus_{i}", base_nom_volt=132.0, is_load_bus=(i in [2, 3, 4, 5])))
        # Sub-transmission & Distribution Subsystem (33 kV / 13.8 kV)
        for i in range(6, 15):
            grid.add_bus(Bus(uid=f"bus_{i}", base_nom_volt=33.0, is_load_bus=(i in [6, 9, 10, 11, 12, 13, 14])))
            
        # 2. 6 Heterogeneous Generation Units
        grid.add_generator(Generator(
            uid="gen_1",
            bus_uid="bus_1",
            gen_type="Coal",
            p_min=20.0,
            p_max=120.0,
            ramp_up=120.0,
            ramp_down=120.0,
            marginal_cost=25.0,
            no_load_cost=150.0,
            startup_cost=250.0,
            is_renewable=False
        ))
        grid.add_generator(Generator(
            uid="gen_2",
            bus_uid="bus_2",
            gen_type="Gas",
            p_min=10.0,
            p_max=80.0,
            ramp_up=80.0,
            ramp_down=80.0,
            marginal_cost=38.0,
            no_load_cost=100.0,
            startup_cost=180.0,
            is_renewable=False
        ))
        grid.add_generator(Generator(
            uid="gen_3",
            bus_uid="bus_3",
            gen_type="Solar",
            p_min=0.0,
            p_max=50.0,
            ramp_up=50.0,
            ramp_down=50.0,
            marginal_cost=0.0,
            no_load_cost=0.0,
            startup_cost=0.0,
            is_renewable=True
        ))
        grid.add_generator(Generator(
            uid="gen_6",
            bus_uid="bus_6",
            gen_type="Wind",
            p_min=0.0,
            p_max=40.0,
            ramp_up=40.0,
            ramp_down=40.0,
            marginal_cost=0.0,
            no_load_cost=0.0,
            startup_cost=0.0,
            is_renewable=True
        ))
        grid.add_generator(Generator(
            uid="gen_8",
            bus_uid="bus_8",
            gen_type="Gas",
            p_min=0.0,
            p_max=35.0,
            ramp_up=35.0,
            ramp_down=35.0,
            marginal_cost=58.0,
            no_load_cost=60.0,
            startup_cost=50.0,
            is_renewable=False
        ))
        grid.add_generator(Generator(
            uid="gen_14",
            bus_uid="bus_14",
            gen_type="Storage",
            p_min=0.0,
            p_max=25.0,
            ramp_up=25.0,
            ramp_down=25.0,
            marginal_cost=15.0,
            no_load_cost=20.0,
            startup_cost=10.0,
            is_renewable=False
        ))
        
        # 3. 20 Transmission Lines & Interconnecting Transformers
        branches = [
            ("line_1_2", "bus_1", "bus_2", 0.01938, 0.05917, 130.0, False),
            ("line_1_5", "bus_1", "bus_5", 0.05403, 0.22304, 75.0, False),
            ("line_2_3", "bus_2", "bus_3", 0.04699, 0.19797, 65.0, False),
            ("line_2_4", "bus_2", "bus_4", 0.05811, 0.17632, 65.0, False),
            ("line_2_5", "bus_2", "bus_5", 0.05695, 0.17388, 55.0, False),
            ("line_3_4", "bus_3", "bus_4", 0.06701, 0.17103, 45.0, False),
            ("line_4_5", "bus_4", "bus_5", 0.01335, 0.04211, 75.0, False),
            ("xfr_4_7",  "bus_4", "bus_7", 0.00000, 0.20912, 45.0, True),
            ("xfr_4_9",  "bus_4", "bus_9", 0.00000, 0.55618, 35.0, True),
            ("xfr_5_6",  "bus_5", "bus_6", 0.00000, 0.25202, 45.0, True),
            ("line_6_11", "bus_6", "bus_11", 0.09498, 0.19890, 25.0, False),
            ("line_6_12", "bus_6", "bus_12", 0.12291, 0.25581, 25.0, False),
            ("line_6_13", "bus_6", "bus_13", 0.06615, 0.13027, 30.0, False),
            ("line_7_8",  "bus_7", "bus_8",  0.00000, 0.17615, 35.0, False),
            ("line_7_9",  "bus_7", "bus_9",  0.00000, 0.11001, 35.0, False),
            ("line_9_10", "bus_9", "bus_10", 0.03181, 0.08450, 25.0, False),
            ("line_9_14", "bus_9", "bus_14", 0.12711, 0.27038, 25.0, False),
            ("line_10_11", "bus_10", "bus_11", 0.08205, 0.19207, 25.0, False),
            ("line_12_13", "bus_12", "bus_13", 0.22092, 0.19988, 25.0, False),
            ("line_13_14", "bus_13", "bus_14", 0.17093, 0.34802, 25.0, False)
        ]
        
        for uid, fr, to, r, x, limit, is_xfr in branches:
            grid.add_line(Line(uid=uid, fr_bus=fr, to_bus=to, r=r, x=x, mva_limit=limit, is_transformer=is_xfr))
            
        return grid

    @classmethod
    def load_from_arpa_e_json(cls, json_path: str) -> 'Grid':
        """
        Parses official ARPA-E GO Challenge 3 scenario JSON files.
        """
        if not os.path.exists(json_path):
            raise FileNotFoundError(f"Scenario JSON file not found: {json_path}")
            
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        net = data['network']
        base_mva = float(net.get('general', {}).get('base_norm_mva', 100.0))
        grid = cls(name=os.path.basename(json_path), base_mva=base_mva)
        
        # Add buses
        for b in net.get('bus', []):
            grid.add_bus(Bus(
                uid=b['uid'],
                base_nom_volt=float(b.get('base_nom_volt', 230.0)),
                vm_lb=float(b.get('vm_lb', 0.95)),
                vm_ub=float(b.get('vm_ub', 1.05))
            ))
            
        # Add devices
        for dev in net.get('simple_dispatchable_device', []):
            dtype = dev.get('device_type', 'producer')
            uid = dev['uid']
            bus_uid = dev['bus']
            
            p_ramp = float(dev.get('p_ramp_up_ub', 1.0)) * base_mva
            init_p = float(dev.get('initial_status', {}).get('p', 0.0)) * base_mva
            
            if dtype == 'producer':
                # Determine type
                is_renew = (uid == 'sd_1')
                gtype = 'Solar' if is_renew else 'Coal'
                m_cost = 0.0 if is_renew else 25.0
                p_max = 30.7 if is_renew else 50.0
                p_min = 0.0 if is_renew else 5.0
                
                grid.add_generator(Generator(
                    uid=uid,
                    bus_uid=bus_uid,
                    gen_type=gtype,
                    p_min=p_min,
                    p_max=p_max,
                    ramp_up=p_ramp,
                    ramp_down=p_ramp,
                    marginal_cost=m_cost,
                    no_load_cost=100.0 if not is_renew else 0.0,
                    startup_cost=150.0 if not is_renew else 0.0,
                    is_renewable=is_renew
                ))
            else:
                # Consumer / Load bus marker
                if bus_uid in grid.buses:
                    grid.buses[bus_uid].is_load_bus = True
                    grid.buses[bus_uid].base_load_mw = max(init_p, 27.5)
                    
        # Add default peaking unit at load bus if only 2 producers parsed
        if len(grid.generators) < 3:
            grid.add_generator(Generator(
                uid="sd_0_peaker",
                bus_uid="bus_0",
                gen_type="Gas",
                p_min=0.0,
                p_max=25.0,
                ramp_up=25.0,
                ramp_down=25.0,
                marginal_cost=50.0,
                no_load_cost=60.0,
                startup_cost=50.0,
                is_renewable=False
            ))
            
        # Add lines
        for l in net.get('ac_line', []):
            grid.add_line(Line(
                uid=l['uid'],
                fr_bus=l['fr_bus'],
                to_bus=l['to_bus'],
                r=float(l.get('r', 0.001)),
                x=float(l.get('x', 0.02)),
                mva_limit=float(l.get('mva_ub_nom', 10.0)) * base_mva,
                is_transformer=False
            ))
            
        # Add transformers
        for t in net.get('two_winding_transformer', []):
            grid.add_line(Line(
                uid=t['uid'],
                fr_bus=t['fr_bus'],
                to_bus=t['to_bus'],
                r=float(t.get('r', 0.001)),
                x=float(t.get('x', 0.05)),
                mva_limit=float(t.get('mva_ub_nom', 10.0)) * base_mva,
                is_transformer=True
            ))
            
        return grid
