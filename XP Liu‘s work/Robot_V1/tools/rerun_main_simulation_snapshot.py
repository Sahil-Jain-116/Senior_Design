"""Rerun the reviewed behavioral simulation against fresh isolated netlist data."""
from pathlib import Path
R=Path(__file__).resolve().parents[1]
source=R/'tools/verify_v04_functional.py'
code=source.read_text(encoding='utf-8')
old="R=Path(__file__).resolve().parents[1]/'v0.4'"
assert code.count(old)==1
code=code.replace(old,"R=Path("+repr(str(R/'verification_2026-10-29/main'))+")")
code=code.replace('2026-10-22','2026-10-29')
target=R/'verification_2026-10-29/Rerun_Main_Simulation.py'
target.write_text(code,encoding='utf-8')
exec(compile(code,str(target),'exec'),{'__name__':'__main__','__file__':str(target)})
