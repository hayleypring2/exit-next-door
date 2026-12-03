"""Portrait 1080 x 1350 hero image for LinkedIn: the national map with three headline numbers."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from config import CHARTS, RESULTS
from hexmap import COLS, aus, draw, hexes, mb, to_albers
from style import BG, GRID, HEAD, INK, INK2, INK3, LEAVE, SANS_BOLD, SIGNATURE, STAY

# Headline numbers straight from the results files
captive = mb.loc[mb.cost_leave > 0, "pop"].sum()
within2 = pd.read_csv(RESULTS / "exit_distance.csv", index_col=0).value["share_within_2"]
door = pd.read_csv(RESULTS / "narrow_door_table.csv").set_index("aldi_share").weekly_saving[0.2]
twenty = pd.read_csv(RESULTS / "twenty_aldis_summary.csv", index_col=0).value

fig = plt.figure(figsize=(7.2, 9.0), dpi=150)

# Kicker and headline
fig.text(0.06, 0.955, "EXIT, VOICE AND LOYALTY CARDS", fontsize=9.5, color=LEAVE, fontfamily=SANS_BOLD, va="top")
fig.text(0.06, 0.925, f"For {captive / 1e6:.1f} million Australians,\nevery alternative to Coles and\nWoolworths costs more",
         fontsize=23, fontfamily=HEAD, fontweight=800, color=INK, va="top", linespacing=1.0)

# Map, cropped to the mainland and Tasmania
ax = fig.add_axes([0.02, 0.29, 0.96, 0.49])
draw(ax, hexes(5), aus)
ax.set_xlim(-1.95e6, 2.30e6)
ax.set_ylim(-4.85e6, -1.05e6)
LAB = {"Perth": (115.86, -31.95), "Sydney": (151.21, -33.87), "Melbourne": (144.96, -37.81),
       "Hobart": (147.33, -42.88), "Darwin": (130.84, -12.46)}
for (name, _), p in zip(LAB.items(), to_albers(LAB)):
    ax.plot(p.x, p.y, "o", ms=3, color=INK, mec=BG, mew=0.8, zorder=5)
    dx = -60000 if name == "Perth" else 60000
    ax.text(p.x + dx, p.y, name, fontsize=8.5, color=INK, va="center", ha="right" if dx < 0 else "left", zorder=6,
            fontfamily=SANS_BOLD, path_effects=[pe.withStroke(linewidth=3, foreground=BG)])

# Legend in two plain phrases
fig.legend(handles=[Patch(color=COLS[0], label="Moving the weekly shop to Aldi or an independent saves money"),
                    Patch(color=COLS[3], label="Every alternative costs more")],
           loc="upper left", bbox_to_anchor=(0.05, 0.30), frameon=False, fontsize=8.5, ncol=1, handlelength=1.2)

# Three numbers across the bottom, separated by thin rules
STATS = [(f"{within2:.0f}%", LEAVE, "of Australians live within\ntwo minutes' extra drive\nof an Aldi"),
         (f"${door:.0f}", INK, "weekly saving if Aldi\nsupplies a fifth of a\n\\$200 shop"),
         (f"{twenty.people_freed_near_dc / 1e3:.0f}k", STAY, f"people who would gain a\ncheaper option from 20 new\nAldis near Aldi's warehouses")]
fig.add_artist(plt.Line2D([0.06, 0.94], [0.225, 0.225], color=GRID, lw=1))
for i, (num, colour, text) in enumerate(STATS):
    x = 0.06 + i * 0.30
    fig.text(x, 0.212, num.replace("$", "\\$"), fontsize=26, fontfamily=HEAD, fontweight=800, color=colour, va="top")
    fig.text(x, 0.148, text, fontsize=8.6, color=INK2, va="top", linespacing=1.35)
    if i:
        fig.add_artist(plt.Line2D([x - 0.02, x - 0.02], [0.085, 0.212], color=GRID, lw=1))

# Source line
fig.text(0.06, 0.025, "Weekly cost of moving your shop after travel, 280,000 neighbourhoods. Data: OpenStreetMap (Dec 2026),\n"
                      "ABS Census 2021, CHOICE (June 2026), OSRM. My own views, not my employer's.",
         fontsize=6.8, color=INK3, va="bottom", linespacing=1.4)
fig.text(0.94, 0.025, SIGNATURE, fontsize=8.5, color=INK, fontfamily=SANS_BOLD, ha="right", va="bottom")
fig.savefig(CHARTS / "linkedin_hero.png", dpi=150, facecolor=BG)
