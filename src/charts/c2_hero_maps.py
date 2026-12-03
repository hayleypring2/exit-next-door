"""National and capital-city maps of the weekly cost of leaving Coles and Woolworths."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.pyplot as plt
from hexmap import FOOT, LEGEND, aus, draw, hexes, mb, to_albers
from style import BG, INK, HEAD, note, save, title


# National map, cropped to the mainland and Tasmania
captive = mb.loc[mb.cost_leave > 0, "pop"].sum()
fig = plt.figure(figsize=(9, 8.4))
ax = fig.add_axes([0.0, 0.16, 1.0, 0.70])
draw(ax, hexes(5), aus)
ax.set_xlim(-1.95e6, 2.30e6)
ax.set_ylim(-4.85e6, -1.05e6)
LAB = {"Perth": (115.86, -31.95), "Adelaide": (138.6, -34.93), "Melbourne": (144.96, -37.81), "Sydney": (151.21, -33.87),
       "Brisbane": (153.03, -27.47), "Hobart": (147.33, -42.88), "Darwin": (130.84, -12.46), "Cairns": (145.77, -16.92)}
for (name, _), p in zip(LAB.items(), to_albers(LAB)):
    ax.plot(p.x, p.y, "o", ms=3.5, color=INK, mec=BG, mew=0.8, zorder=5)
    dx = -60000 if name == "Perth" else 55000
    ax.text(p.x + dx, p.y, name, fontsize=10, color=INK, va="center", ha="right" if dx < 0 else "left", zorder=5)
title(fig, f"Leaving Coles and Woolworths costs money for {captive / 1e6:.1f} million Australians",
      "Weekly cost of moving the shop to the cheapest alternative, after travel. Population-weighted average per hexagon.")
fig.legend(handles=LEGEND, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.075), frameon=False, fontsize=10)
note(fig, FOOT, y=0.0)
save(fig, "hero_national.png")

# Six capitals at finer resolution, each panel centred on the city
fine = hexes(7)
CITIES = {"Sydney": ((151.05, -33.85), 50000), "Melbourne": ((145.05, -37.83), 50000), "Brisbane": ((153.02, -27.5), 45000),
          "Perth": ((115.87, -31.95), 45000), "Adelaide": ((138.6, -34.92), 35000), "Hobart": ((147.3, -42.86), 25000)}
fig, axes = plt.subplots(2, 3, figsize=(11, 8.6))
plt.subplots_adjust(top=0.82, bottom=0.12, wspace=0.05, hspace=0.14)
for ax, (name, (_, r)), p in zip(axes.flat, CITIES.items(), to_albers({k: v[0] for k, v in CITIES.items()})):
    x0, y0, x1, y1 = p.x - r, p.y - r, p.x + r, p.y + r
    draw(ax, fine.cx[x0:x1, y0:y1], aus.cx[x0:x1, y0:y1])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_title(name, loc="left", fontsize=12.5, color=INK, fontfamily=HEAD, fontweight=800)
title(fig, "Hobart is the only capital where every alternative costs more",
      "Weekly cost of moving the shop to the cheapest alternative, after travel. Tasmania has no Aldi stores.")
fig.legend(handles=LEGEND, loc="lower center", ncol=4, bbox_to_anchor=(0.5, 0.055), frameon=False, fontsize=9.5)
note(fig, FOOT, y=0.0)
save(fig, "hero_cities.png")
