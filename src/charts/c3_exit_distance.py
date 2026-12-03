"""Cumulative share of Australians by extra driving minutes to reach an Aldi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from config import DERIVED, RESULTS
from style import BG, INK, INK3, LEAVE, LEAVE_L, HEAD, STAY, note, save, tidy, title
from travel import trip_minutes

mb = pd.read_parquet(DERIVED / "cost_of_leaving.parquet")

# Extra one-way minutes to the nearest Aldi over the nearest Coles/Woolworths
extra = np.clip(trip_minutes(mb.d_aldi.values) - trip_minutes(mb.d_duo.values), 0, None)
pop, total = mb["pop"].values, mb["pop"].sum()
order = np.argsort(extra)
x, cum = extra[order], np.cumsum(pop[order]) / total * 100
share = lambda m: pop[extra <= m].sum() / total * 100
XMAX = 15
zero, tail = share(0.05), 100 - share(XMAX)
pd.Series({"share_aldi_as_close": zero, "share_within_2": share(2), "share_within_10": share(10),
           "share_beyond_15": tail}, name="value").to_csv(RESULTS / "exit_distance.csv")

# Curve up to 15 minutes
fig = plt.figure(figsize=(9.5, 5.8))
ax = fig.add_axes([0.08, 0.16, 0.70, 0.62])
m = x <= XMAX
ax.fill_between(x[m], 0, cum[m], color=LEAVE_L, alpha=0.35, lw=0)
ax.plot(x[m], cum[m], color=LEAVE, lw=2.6)
tidy(ax)
ax.set_xlim(0, XMAX)
ax.set_ylim(0, 100)
ax.set_yticks([0, 25, 50, 75, 100])
ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.set_xticks([0, 1, 2, 5, 10, 15])
ax.set_xticklabels(["0", "1", "2", "5", "10", "15 min"])
ax.set_xlabel("Extra drive to reach an Aldi instead of your nearest Coles or Woolworths (minutes, one way)", fontsize=10)

# Labels at zero, two and ten minutes
ax.text(0.35, zero + 1, f"{zero:.0f}% live as close to an Aldi as to a Coles or Woolworths", fontsize=10, color=INK, va="bottom")
for mins in [2, 10]:
    v = share(mins)
    ax.plot([mins, mins], [0, v], color=INK3, lw=0.9, ls=(0, (2, 2)))
    ax.plot(mins, v, "o", color=LEAVE, ms=6.5, mec=BG, mew=1.5, zorder=5)
    ax.text(mins + 0.35, v - 4, f"{v:.0f}% within {mins} extra minutes", fontsize=10, color=INK, va="top")

# The tail beyond 15 minutes as a red bar on the right edge
ax.plot([XMAX, XMAX], [share(XMAX), 100], color=STAY, lw=6, solid_capstyle="butt", clip_on=False)
fig.text(0.80, 0.62, f"{tail:.0f}%", fontsize=24, fontfamily=HEAD, fontweight=800, color=STAY, va="bottom")
fig.text(0.80, 0.615, "live more than 15 extra\nminutes away. This includes\nall of Tasmania and the NT,\nwhich have no Aldi stores.",
         fontsize=10, color=STAY, va="top", linespacing=1.35)
title(fig, f"{share(2):.0f}% of Australians live within two minutes' extra drive of an Aldi",
      "Extra one-way driving time to the nearest Aldi compared with the nearest Coles or Woolworths, cumulative share of population", y=0.97)
note(fig, "Driving times from road-distance ratios and speeds measured on a 2,000-neighbourhood routing sample (OSRM). "
          "Stores: OpenStreetMap (Dec 2026).\nPeople: ABS Census 2021, 280,000 mesh blocks.", y=0.0)
save(fig, "exit_distance.png")
