"""Run bounded subsystem simulations using KiCad's shared ngspice library.

Python standard library only. No vendor transistor/IC accuracy is claimed.
"""
import argparse
import csv
import ctypes as ct
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
OUT = HERE / 'results'
OUT.mkdir(exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument('--kicad-bin', default='C:/Program Files/KiCad/10.0/bin')
args = parser.parse_args()
BIN = Path(args.kicad_bin)
subprocess.run([str(BIN / 'kicad-cli.exe'), 'sch', 'export', 'netlist',
                '--format', 'kicadxml', '-o', str(OUT / 'source.xml'),
                str(PROJECT / 'Robot_V1.kicad_sch')], check=True)
root = ET.parse(OUT / 'source.xml').getroot()
parts = {c.attrib['ref']: c.findtext('value') for c in root.findall('./components/comp')}
pins = {(n.attrib['ref'], n.attrib['pin']): net.attrib['name'].split('/')[-1]
        for net in root.findall('./nets/net') for n in net.findall('node')}

def check(ref, pin, net):
    assert pins[ref, str(pin)] == net, (ref, pin, pins[ref, str(pin)], net)

def value(ref):
    match = re.match(r'([\d.]+)([kmunp]?)', parts[ref])
    return float(match[1]) * {'': 1, 'k': 1e3, 'm': 1e-3, 'u': 1e-6,
                              'n': 1e-9, 'p': 1e-12}[match[2]]

def passive(ref, n1, n2, scale=1):
    # Nodes are checked against the fresh native schematic export.
    check(ref, 1, n1); check(ref, 2, n2)
    return f'{ref} {node(n1)} {node(n2)} {value(ref)*scale:.12g}'

def node(name):
    return '0' if name == 'GND' else re.sub(r'[^a-zA-Z0-9_]', '_', name)

class Vector(ct.Structure):
    _fields_ = [('name', ct.c_char_p), ('kind', ct.c_int), ('flags', ct.c_short),
                ('real', ct.POINTER(ct.c_double)), ('complex', ct.c_void_p),
                ('length', ct.c_int)]

dll_dir = os.add_dll_directory(str(BIN))
lib = ct.CDLL(str(BIN / 'ngspice.dll'))
messages = []
@ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
def output(msg, ident, user):
    messages.append(msg.decode(errors='replace'))
    return 0
lib.ngSpice_Init.argtypes = [ct.c_void_p]*7
lib.ngSpice_Init(output, None, None, None, None, None, None)
lib.ngSpice_Circ.argtypes = [ct.POINTER(ct.c_char_p)]
lib.ngSpice_Command.argtypes = [ct.c_char_p]
model_dir = BIN.parent / 'lib' / 'ngspice'
code_dll_dir = os.add_dll_directory(str(model_dir))
for code_model in sorted(model_dir.glob('*.cm')):
    short = ct.create_unicode_buffer(32768)
    ct.windll.kernel32.GetShortPathNameW(str(code_model), short, len(short))
    lib.ngSpice_Command(f'codemodel {short.value.replace(chr(92), "/")}'.encode())
lib.ngGet_Vec_Info.argtypes = [ct.c_char_p]
lib.ngGet_Vec_Info.restype = ct.POINTER(Vector)
lib.ngSpice_Command(b'version')
version = list(messages)
results = {}

def run(name, lines, vectors, analysis):
    messages.clear()
    lib.ngSpice_Command(b'destroy all')
    deck = [name, '* Extracted passives; all active models are explicit approximations.',
            *lines, analysis, '.end']
    (OUT / (name + '.cir')).write_text('\n'.join(deck)+'\n', encoding='utf-8')
    array = (ct.c_char_p * (len(deck)+1))(*[x.encode() for x in deck], None)
    assert lib.ngSpice_Circ(array) == 0
    assert lib.ngSpice_Command(b'run') == 0
    data = {}
    for name_ in vectors:
        ptr = lib.ngGet_Vec_Info(name_.encode())
        assert ptr and ptr.contents.length > 0, (name_, messages)
        v = ptr.contents
        data[name_] = [v.real[i] for i in range(v.length)]
    (OUT / (name + '.txt')).write_text('\n'.join(messages), encoding='utf-8')
    assert not any('error' in s.lower() or 'aborted' in s.lower() for s in messages), messages
    with (OUT / (name + '.csv')).open('w', newline='') as f:
        w = csv.writer(f); w.writerow(data); w.writerows(zip(*data.values()))
    return data

# Battery divider: unloaded input, exact native passives, 1% resistor corners.
for a, b in [(1, 1), *itertools.product([.99, 1.01], repeat=2)]:
    name = f'battery_{a}_{b}'
    d = run(name, ['Vbat BAT_SW 0 PULSE(0 8.4 1m 1u 1u 100m 200m)',
                  passive('R22', 'BAT_SW', 'VBAT_SENSE', a),
                  passive('R23', 'VBAT_SENSE', 'GND', b),
                  passive('C22', 'VBAT_SENSE', 'GND')],
            ['time', 'v(vbat_sense)'], '.tran 20u 30m 0 20u')
    expected = 8.4*value('R23')*b/(value('R22')*a+value('R23')*b)
    assert abs(d['v(vbat_sense)'][-1] - expected) < .0001
    results[name] = {'status': 'PASS: unloaded RC response only',
                     'final_V': d['v(vbat_sense)'][-1], 'analytical_V': expected}

# Current sense low-pass: source and ADC input represented as ideal boundaries.
d = run('current_filter', ['Vsource CURRENT_L 0 PULSE(0 1.65 1m 1u 1u 10m 20m)',
        passive('R26', 'CURRENT_L', 'CURRENT_L_ADC'),
        passive('C25', 'CURRENT_L_ADC', 'GND')],
        ['time', 'v(current_l_adc)'], '.tran 1u 3m 0 1u')
assert abs(d['v(current_l_adc)'][-1]-1.65)<1e-5
results['current_filter'] = {'status': 'PASS: unloaded RC response only',
                             'tau_s': value('R26')*value('C25')}

# USB detector: generic level-1 NMOS, not a qualified 2N7002 model.
for p, n in [(1, 'VBUS_GATE'), (2, 'GND'), (3, 'VBUS_PRESENT_N')]: check('Q5', p, n)
for vdd, vbus, threshold in itertools.product([0, 3.3], [0, 4.75, 5.25], [1, 2.5]):
    name = f'usb_{vdd}_{vbus}_{threshold}'
    d = run(name, [f'Vdd _3V3_MCU 0 {vdd}', f'Vusb USB_VBUS 0 {vbus}',
            passive('R35', 'USB_VBUS', 'VBUS_GATE'),
            passive('R36', 'VBUS_GATE', 'GND'),
            passive('R37', '+3V3_MCU', 'VBUS_PRESENT_N'),
            'Mdet VBUS_PRESENT_N VBUS_GATE 0 0 APPROX',
            f'.model APPROX NMOS(level=1 vto={threshold} kp=0.05)'],
            ['v(vbus_gate)', 'v(vbus_present_n)'], '.op')
    out = d['v(vbus_present_n)'][0]
    assert (out > .75*vdd if vdd and not vbus else abs(out) < .1)
    results[name] = {'status': 'PASS: generic static model only',
                     'gate_V': d['v(vbus_gate)'][0], 'gpio_V': out}

# Back-power sensitivity study. Clamp and unpowered load are assumptions,
# not measured ESP32 protection or DRV8874 powered-off output models.
check('D2', 3, 'CURRENT_L_ADC'); check('D2', 2, '+3V3_MCU')
for load in [1000, 10000, 100000]:
    d = run(f'injection_{load}', [
        'Vbat BAT_SW 0 8.4',
        passive('R22', 'BAT_SW', 'VBAT_SENSE'),
        passive('R23', 'VBAT_SENSE', 'GND'),
        'Dbat VBAT_SENSE mcu APPROX_D',
        'Ipropi 0 CURRENT_L 0.0006626506024',
        passive('R5', 'CURRENT_L', 'GND'),
        passive('R26', 'CURRENT_L', 'CURRENT_L_ADC'),
        'Dcurrent CURRENT_L_ADC mcu APPROX_D',
        f'Roff mcu 0 {load}',
        '.model APPROX_D D(is=1n n=1.5 rs=1)'],
        ['v(mcu)', 'v(vbat_sense)', 'v(current_l_adc)'], '.op')
    results[f'injection_{load}'] = {'status': 'RISK: assumed live sense sources with MCU off',
         'assumed_off_load_ohm': load, 'unwanted_rail_V': d['v(mcu)'][0],
         'warning': 'Hypothetical clamp/source behavior; not measured device behavior.'}

# Isolate the always-connected battery divider from the hypothetical driver.
for load in [1000, 10000, 100000]:
    d = run(f'battery_only_off_{load}', ['Vbat BAT_SW 0 8.4',
        passive('R22', 'BAT_SW', 'VBAT_SENSE'),
        passive('R23', 'VBAT_SENSE', 'GND'),
        'Dinput VBAT_SENSE mcu APPROX_D', f'Roff mcu 0 {load}',
        '.model APPROX_D D(is=1n n=1.5 rs=1)'],
        ['v(mcu)', 'v(vbat_sense)'], '.op')
    results[f'battery_only_off_{load}'] = {
        'status': 'RISK: battery divider alone, assumed input protection diode',
        'unwanted_rail_V': d['v(mcu)'][0],
        'warning': 'ESP32 internal protection and off-state load are not characterized.'}

# Event-driven functional simulation, explicitly separate from SPICE.
# This is the specified asynchronous-clear DFF behavior, not a vendor timing model.
for p, n in [(1, 'ARM_PULSE'), (2, '+3V3_MCU'), (6, 'SAFE_CLEAR_N'),
             (7, '+3V3_MCU'), (5, 'MOTOR_ENABLE')]: check('U4', p, n)
for p, n in [(1, 'RUN_AFTER_NC_LOOP'), (3, 'WDO_N'), (6, 'RESET_OK'),
             (4, 'SAFE_CLEAR_N')]: check('U11', p, n)
trace = []
for timeout in [.170, .200, .230]:
    q = 0; previous_arm = 0
    events = [(0,0,0,0,0,0), (.25,1,1,1,0,0), (.26,1,1,1,1,1),
              (.27,1,1,1,0,1), (.30,0,1,1,0,0), (.31,0,1,1,1,0),
              (.32,1,1,1,1,0), (.33,1,1,1,0,0), (.34,1,1,1,1,1),
              (.35,1,1,1,0,1), (.40+timeout,1,0,1,0,0),
              (.70,1,1,1,0,0), (.71,1,1,1,1,1), (.72,1,1,0,1,0),
              (.73,1,1,1,1,0), (.74,1,1,1,0,0), (.75,1,1,1,1,1)]
    for t, run_, wdo, reset, arm, expected in events:
        clear_n = run_ and wdo and reset
        if not clear_n: q = 0
        elif arm and not previous_arm: q = 1
        previous_arm = arm
        assert q == expected
        trace.append([timeout, t, run_, wdo, reset, arm, q])
with (OUT / 'safety_events.csv').open('w', newline='') as f:
    w = csv.writer(f); w.writerow(['timeout_s','time_s','run','wdo_n','reset_ok','arm','enable']); w.writerows(trace)
results['safety'] = {'status': 'PASS: functional model, 51 events',
    'limitations': 'Watchdog output is a supplied stimulus, not TPS3431 simulation. No propagation, setup/hold, metastability or brownout model.'}
report = {'engine': version, 'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
          for p in PROJECT.glob('*.kicad_sch')}, 'results': results,
          'release': 'NOT APPROVED. Subsystem models only; power sequencing risks remain open.'}
(OUT / 'summary.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps(results, indent=2))
