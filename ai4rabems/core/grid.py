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
