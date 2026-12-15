"""Render the final extracted motor coupon and caster mesh for review."""
from pathlib import Path
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

P = Path(__file__).parent
fig = plt.figure(figsize=(14, 7), facecolor='#f6f8fb')
items = [
    ('fit_trials/M08_MOTOR_right_fit_coupon.stl', 'Integral motor saddle',
     'Outer fixed hooks + accessible inner snap fingers', '#dfab68'),
    ('stl_print_oriented/03_CASTER_20mm_low_saddle.stl', '20 mm caster saddle',
     'Mounting plane lowered 4 mm; roof printed against the bed', '#9fb8cb'),
]
for i, (path, title, subtitle, color) in enumerate(items, 1):
    mesh = trimesh.load_mesh(P/path)
    ax = fig.add_subplot(1, 2, i, projection='3d')
    ax.set_facecolor('#f6f8fb')
    light = np.array([.3, -.5, 1]); light /= np.linalg.norm(light)
    rgba = np.tile(to_rgba(color), (len(mesh.faces), 1))
    rgba[:, :3] *= (.55 + .45*np.abs(mesh.face_normals @ light))[:, None]
    ax.add_collection3d(Poly3DCollection(mesh.triangles, facecolors=rgba, edgecolors='none'))
    lo, hi = mesh.bounds
    for j, setter in enumerate([ax.set_xlim, ax.set_ylim, ax.set_zlim]):
        setter(lo[j]-3, hi[j]+3)
    ax.set_box_aspect(mesh.extents+6)
    ax.view_init(32, -62)
    ax.set_proj_type('ortho'); ax.set_axis_off()
    ax.set_title(title+'\n'+subtitle, fontsize=13, color='#21384c')
fig.suptitle('M08 | actual exported geometry', fontsize=23, fontweight='bold', color='#21384c')
fig.text(.06, .035, 'Motor fit coupons: verify insertion, removal and retention before a full-base reprint.', fontsize=12, color='#52697b')
plt.subplots_adjust(left=0, right=1, bottom=.08, top=.84)
fig.savefig(P/'review_mount_details.png', dpi=150)
