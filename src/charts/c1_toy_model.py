"""Toy logit model: how falling trust moves shoppers when the alternative is near or far."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import matplotlib.pyplot as plt
from style import BG, INK, INK2, INK3, LEAVE, LEAVE_L, STAY, STAY_L, note, save, tidy, title

# Illustrative parameters: utility per minute of travel, minutes to Coles and Woolworths, range penalty
BETA, T_BIG, ALT_PENALTY = 0.25, 5, 0.5
ALT_MINUTES = [3, 8, 15, 25]
shock = np.linspace(0, 3, 61)


def shares(drop_coles, drop_woolies, alt_min):
    """Logit choice shares for Coles, Woolworths and the alternative."""
    v = np.broadcast_arrays(-BETA * T_BIG - drop_coles, -BETA * T_BIG - drop_woolies, -ALT_PENALTY - BETA * alt_min)
    e = np.exp(np.stack(v).astype(float))
    return e / e.sum(axis=0)


fig = plt.figure(figsize=(11.5, 5.6))
a1, a2 = fig.add_axes([0.05, 0.15, 0.36, 0.58]), fig.add_axes([0.55, 0.15, 0.36, 0.58])

# Left: trust falls in both chains, for alternatives at four distances
for m, c in zip(ALT_MINUTES, [LEAVE, LEAVE_L, STAY_L, STAY]):
    duo = shares(shock, shock, m)[:2].sum(axis=0) * 100
    a1.plot(shock, duo, color=c, lw=2.4)
    a1.text(3.07, duo[-1], f"{m} min", color=INK, va="center", fontsize=10)
a1.text(3.07, 104, "Nearest\nalternative", color=INK3, fontsize=9, va="bottom")
a1.set_title("Combined Coles and Woolworths share\nas trust in both falls", loc="left", fontsize=11, color=INK, pad=10)
a1.set_xlabel("Fall in trust in Coles and Woolworths")

# Right: trust falls in Coles only, alternative 25 minutes away
s = shares(shock, 0 * shock, 25) * 100
for k, c in enumerate([STAY, INK, LEAVE]):
    a2.plot(shock, s[k], color=c, lw=2.4)
a2.text(3.07, s[0][-1], "Coles", color=INK, va="center", fontsize=10)
a2.text(3.07, s[1][-1], "Woolworths", color=INK, va="center", fontsize=10)
a2.text(1.5, s[2][30] + 2.5, "Alternative, 25 minutes away", color=INK, va="bottom", ha="center", fontsize=10)
a2.set_title("Shares as trust in Coles alone falls,\nwith the alternative 25 minutes away", loc="left", fontsize=11, color=INK, pad=10)
a2.set_xlabel("Fall in trust in Coles")

# Shared axis formatting
for ax in (a1, a2):
    tidy(ax)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, 102)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xticks([0, 1.5, 3])
    ax.set_xticklabels(["None", "Some", "A lot"])

title(fig, "In the model, falling trust only moves shoppers when an alternative is close",
      "Simulated households choosing between Coles, Woolworths (both 5 minutes away) and one other supermarket")
note(fig, "Illustrative logit choice model. Utility falls 0.25 per minute of travel; the alternative starts 0.5 lower for its smaller range. "
          "Parameters chosen for illustration.", y=0.0)
save(fig, "exit_voice_toy.png")
