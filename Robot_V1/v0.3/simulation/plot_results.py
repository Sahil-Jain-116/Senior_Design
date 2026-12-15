"""Render recorded CSV results; requires matplotlib."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

out = Path(__file__).resolve().parent / 'results'
def read(name):
    with (out / name).open() as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]

fig, axes = plt.subplots(3, 1, figsize=(10, 9), constrained_layout=True)
for filename, label in [('battery_1_1.csv', 'Nominal'),
                         ('battery_0.99_1.01.csv', 'Upper 1% corner'),
                         ('battery_1.01_0.99.csv', 'Lower 1% corner')]:
    rows = read(filename)
    axes[0].plot([r['time']*1000 for r in rows], [r['v(vbat_sense)'] for r in rows], label=label)
axes[0].set(title='Battery divider: 8.4 V step, unloaded ADC approximation', ylabel='ADC input (V)', xlabel='Time (ms)')
axes[0].legend()
rows = read('current_filter.csv')
axes[1].plot([r['time']*1000 for r in rows], [r['v(current_l_adc)'] for r in rows])
axes[1].set(title='Current filter: 1.65 V step, unloaded ADC approximation', ylabel='ADC input (V)', xlabel='Time (ms)')
rows = [r for r in read('safety_events.csv') if r['timeout_s']==.2]
for offset, key in enumerate(['enable', 'arm', 'reset_ok', 'wdo_n', 'run']):
    axes[2].step([r['time_s'] for r in rows], [r[key]*.7+offset for r in rows], where='post', label=key)
axes[2].set(title='Safety: ideal event model; supplied watchdog stimulus, NOT IC timing simulation',
            xlabel='Time (s)', yticks=range(5), yticklabels=['Enable','ARM','Reset OK','WDO_N','Run'])
for ax in axes: ax.grid(alpha=.25)
fig.savefig(out / 'waveforms.png', dpi=160)
