"""Apply explicit power widths to a temporary router DSN, preserving all nets.

KiCad can export cached project net classes; inspect the actual DSN rather than
assuming the UI class width reached the router. This does not change a PCB.
"""
from pathlib import Path
import sys
from build_schematic import psex, children, sx


def set_camera_power_rules(source, destination):
    s=Path(source).read_text()
    start=s.index('  (network\n');end=s.index('  (wiring\n',start)
    # DSN title paths contain Windows backslashes, so parse only the network.
    network=psex(s[start:end])
    for c in children(network,'class'):
        c[:]=[v for v in c if not (isinstance(v,str) and v in ['+5V_SYS','+5V_CAM','+5V_CAM_B'])]
    network.append(psex('(class RouteAuxPower +5V_SYS (circuit (use_via "Via[0-1]_800:400_um")) (rule (width 1200) (clearance 160)))'))
    network.append(psex('(class RouteCameraPower +5V_CAM +5V_CAM_B (circuit (use_via "Via[0-1]_800:400_um")) (rule (width 800) (clearance 160)))'))
    Path(destination).write_text(s[:start]+sx(network)+'\n'+s[end:])


if __name__=='__main__':
    set_camera_power_rules(sys.argv[1],sys.argv[2])
    print('DSN widths: 1.2mm main, 0.8mm camera branches, 0.8/0.4mm vias.')
