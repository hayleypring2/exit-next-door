"""Appendix: synthetic-control gaps for packaged groceries and fresh produce after Aldi's entry."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import matplotlib.pyplot as plt
import pandas as pd
from config import RESULTS
from style import GREY, INK, INK2, INK3, LEAVE, STAY, note, save, tidy, title

gaps = pd.read_csv(RESULTS / "aldi_entry_gaps.csv", header=[0, 1], index_col=0, parse_dates=True)
ENTRY = {"Adelaide": "2016-03-01", "Perth": "2016-06-01"}
PANELS = [("packaged", "Adelaide"), ("packaged", "Perth"), ("fresh", "Adelaide"), ("fresh", "Perth")]
NAMES = {"packaged": "Packaged groceries", "fresh": "Fruit and vegetables"}

fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), sharex=True)
plt.subplots_adjust(top=0.80, bottom=0.12, hspace=0.32, wspace=0.18)
for ax, (series, city) in zip(axes.flat, PANELS):
    # Placebo cities in grey, the treated city on top
    for col in [c for c in gaps.columns if c[0] == series and c[1].startswith(f"placebo_{city}_")]:
        ax.plot(gaps.index, gaps[col], color=GREY, lw=1)
    ax.plot(gaps.index, gaps[(series, city)], color=STAY if series == "fresh" else LEAVE, lw=2.4)
    ax.axhline(0, color=INK3, lw=0.8)
    ax.axvline(pd.Timestamp(ENTRY[city]), color=INK, lw=0.9, ls=(0, (2, 2)))
    ax.text(pd.Timestamp(ENTRY[city]), ax.get_ylim()[1], " Aldi opens", fontsize=9, color=INK2, va="top")
    ax.set_title(f"{NAMES[series]}: {city}", loc="left", fontsize=11.5, color=INK)
    tidy(ax)
for ax in axes[:, 0]:
    ax.set_ylabel("Gap from synthetic city (index points)")

title(fig, "Packaged grocery prices in Adelaide and Perth tracked other capitals after Aldi opened",
      "Gap between each city's price index and a weighted blend of other capitals. Grey: other capitals tested with the same date.")
note(fig, "Synthetic control on ABS CPI by capital city (table 6401.0.9), quarterly, 2009 to 2019. Packaged groceries: equal-weight average of bread and cereals,\n"
          "meat and seafood, dairy, food n.e.c. and non-alcoholic drinks. Donor pool: Sydney, Melbourne, Brisbane, Hobart, Darwin, Canberra.", y=0.0)
save(fig, "appendix_aldi_entry.png")
