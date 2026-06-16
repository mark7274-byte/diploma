import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyArrowPatch, Rectangle, Circle, FancyBboxPatch
import matplotlib.font_manager as fm

font_path = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
font_bold_path = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
fm.fontManager.addfont(font_path)
fm.fontManager.addfont(font_bold_path)
plt.rcParams['font.family'] = 'Liberation Serif'

fig, ax = plt.subplots(figsize=(9, 6.5), dpi=150)

NAVY = '#1A5276'
BLUE = '#5B9BD5'
LIGHT = '#D6EAF8'
GRAY = '#7F8C8D'
DARK = '#2C3E50'

# ---- Floor line ----
ax.plot([0, 14], [0, 0], color=DARK, linewidth=1.5)

# ---- Desk ----
desk_h = 4.6   # ~ scaled height for 725 mm
desk_top_y = desk_h
desk_x0, desk_x1 = 5.0, 11.5
ax.add_patch(Rectangle((desk_x0, desk_top_y - 0.12), desk_x1 - desk_x0, 0.12,
                        facecolor=NAVY, edgecolor='none', zorder=3))
# desk legs
for lx in [desk_x0 + 0.15, desk_x1 - 0.15]:
    ax.plot([lx, lx], [0, desk_top_y - 0.12], color=NAVY, linewidth=3)

# ---- Monitor ----
mon_x0, mon_w = 8.6, 2.0
mon_h = 2.3
ax.add_patch(Rectangle((mon_x0, desk_top_y), mon_w, mon_h,
                        facecolor=LIGHT, edgecolor=NAVY, linewidth=1.8, zorder=4))
# monitor stand
ax.add_patch(Rectangle((mon_x0 + mon_w/2 - 0.08, desk_top_y - 0.0), 0.16, 0.0,
                        facecolor=NAVY, zorder=4))
ax.text(mon_x0 + mon_w/2, desk_top_y + mon_h/2, 'Монитор',
        ha='center', va='center', fontsize=10, color=NAVY, fontweight='bold', zorder=5)

# ---- Keyboard ----
kb_x0, kb_w = 6.3, 1.6
ax.add_patch(Rectangle((kb_x0, desk_top_y), kb_w, 0.16,
                        facecolor=BLUE, edgecolor=NAVY, linewidth=1, zorder=4))
ax.text(kb_x0 + kb_w/2, desk_top_y + 0.45, 'Клавиатура',
        ha='center', va='bottom', fontsize=9, color=DARK, zorder=5)

# ---- Chair ----
seat_h = 2.3
seat_x0, seat_w = 2.6, 1.6
ax.add_patch(FancyBboxPatch((seat_x0, seat_h - 0.12), seat_w, 0.18,
                              boxstyle="round,pad=0.02", facecolor=GRAY, edgecolor='none', zorder=3))
# chair leg / pedestal
ax.plot([seat_x0 + seat_w/2, seat_x0 + seat_w/2], [0, seat_h - 0.12], color=GRAY, linewidth=4, zorder=2)
# backrest
ax.add_patch(FancyBboxPatch((seat_x0 - 0.18, seat_h - 0.05), 0.22, 1.9,
                              boxstyle="round,pad=0.02", facecolor=GRAY, edgecolor='none', zorder=3))

# ---- Person (simplified side silhouette) ----
hip_x, hip_y = seat_x0 + seat_w/2 + 0.15, seat_h + 0.05
# torso
ax.plot([hip_x, hip_x + 0.25], [hip_y, hip_y + 2.0], color=DARK, linewidth=4, solid_capstyle='round', zorder=6)
shoulder = (hip_x + 0.25, hip_y + 2.0)
# head
head_center = (shoulder[0] + 0.25, shoulder[1] + 0.55)
ax.add_patch(Circle(head_center, 0.32, facecolor=LIGHT, edgecolor=DARK, linewidth=2, zorder=7))
# eye marker
eye = (head_center[0] + 0.22, head_center[1])
ax.plot(eye[0], eye[1], 'o', color=NAVY, markersize=4, zorder=8)
# upper leg (thigh) - horizontal
ax.plot([hip_x, hip_x + 1.3], [hip_y, hip_y], color=DARK, linewidth=4, solid_capstyle='round', zorder=6)
# lower leg
ax.plot([hip_x + 1.3, hip_x + 1.3], [hip_y, 0], color=DARK, linewidth=4, solid_capstyle='round', zorder=6)
# foot
ax.plot([hip_x + 1.3, hip_x + 1.75], [0, 0], color=DARK, linewidth=4, solid_capstyle='round', zorder=6)
# arm to keyboard
arm_start = (shoulder[0] - 0.05, shoulder[1] - 0.1)
ax.plot([arm_start[0], kb_x0 + kb_w/2], [arm_start[1], desk_top_y + 0.16],
        color=DARK, linewidth=3, solid_capstyle='round', zorder=6)

# ---- Eye-to-monitor line of sight ----
mon_top_center = (mon_x0 + mon_w/2, desk_top_y + mon_h * 0.85)
ax.plot([eye[0], mon_top_center[0]], [eye[1], mon_top_center[1]],
        color=GRAY, linewidth=1, linestyle='--', zorder=2)

# =========================================================
# DIMENSION ANNOTATIONS
# =========================================================

def dim_arrow(ax, p1, p2, text, offset=0.0, fontsize=9.5, color=NAVY):
    ax.annotate('', xy=p2, xytext=p1,
                 arrowprops=dict(arrowstyle='<->', color=color, lw=1.3))
    mx, my = (p1[0]+p2[0])/2 + offset, (p1[1]+p2[1])/2
    ax.text(mx, my, text, ha='center', va='center', fontsize=fontsize,
            color=color, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.15', facecolor='white', edgecolor='none', alpha=0.85))

# Desk height: 680-800 mm
dim_arrow(ax, (4.3, 0), (4.3, desk_top_y), '680\u2013800 мм\n(высота стола)', offset=-0.05)

# Seat height (adjustable): 400-500 mm
dim_arrow(ax, (1.9, 0), (1.9, seat_h), '400\u2013500 мм\n(высота сиденья,\nрегулируемая)', offset=-0.05)

# Monitor distance from eyes: 500-700 mm
dim_arrow(ax, (eye[0], eye[1]+0.55), (mon_top_center[0], eye[1]+0.55),
          '500\u2013700 мм (расстояние\nот глаз до экрана)', offset=0, fontsize=9.5)

# Keyboard distance from desk edge: 100-300 mm
dim_arrow(ax, (desk_x1 - 0.05, desk_top_y + 0.6), (desk_x1 - 0.05, desk_top_y + 0.6 - 0.0), '', )
ax.annotate('', xy=(kb_x0+kb_w, desk_top_y+0.05), xytext=(desk_x1, desk_top_y+0.05),
            arrowprops=dict(arrowstyle='<->', color=NAVY, lw=1.3))
ax.text((kb_x0+kb_w+desk_x1)/2, desk_top_y+0.30, '100\u2013300 мм',
        ha='center', va='center', fontsize=9.5, color=NAVY, fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.15', facecolor='white', edgecolor='none', alpha=0.85))

# Monitor top at eye level note
ax.text(mon_top_center[0], desk_top_y + mon_h + 0.25,
        'Верхний край экрана \u2014\nна уровне глаз или ниже',
        ha='center', va='bottom', fontsize=9, color=DARK)

# Floor label
ax.text(13.7, -0.25, 'Пол', fontsize=9, color=GRAY, ha='right', va='top')

# Title
ax.text(7, 7.3, 'Схема организации рабочего места пользователя ПК',
        ha='center', va='top', fontsize=13, fontweight='bold', color=DARK)

ax.set_xlim(0, 14.2)
ax.set_ylim(-0.6, 7.6)
ax.set_aspect('equal')
ax.axis('off')

plt.tight_layout()
plt.savefig('/home/claude/fig_4_1_workplace_scheme.png', dpi=150, bbox_inches='tight', facecolor='white')
print("Saved")