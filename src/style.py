"""House chart style: white background, IBM Plex Sans for text, Archivo ExtraBold for headlines."""
import logging
import matplotlib
import matplotlib.patches
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from config import ROOT

# Register the bundled fonts and silence weight-fallback messages
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
for f in (ROOT / "fonts").glob("*.ttf"):
    fm.fontManager.addfont(str(f))
SANS, SANS_BOLD, HEAD = "IBM Plex Sans", "IBM Plex Sans SemiBold", "Archivo SemiBold ExtraBold"
SIGNATURE = "Chart: Hayley Pring"   # byline printed bottom right of every chart

# Colours: surfaces, inks, and a cobalt-to-raspberry diverging scale (leave = blue, stay = red)
BG, LAND = "#ffffff", "#eceef1"
INK, INK2, INK3, GRID = "#111418", "#4a5058", "#868c95", "#e2e5e9"
LEAVE, LEAVE_L, STAY_L, STAY = "#1d4ea0", "#6a9be0", "#e47a9c", "#b0124a"
GREY = "#c9cdd3"

plt.rcParams.update({
    "font.family": SANS, "font.size": 10.5, "figure.facecolor": BG, "axes.facecolor": BG,
    "savefig.facecolor": BG, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK3, "ytick.color": INK2, "text.color": INK,
})


def title(fig, text, sub=None, y=0.975, x=0.03):
    """Accent bar, heavy sans headline and an optional subtitle."""
    fig.patches.append(matplotlib.patches.Rectangle((x, y + 0.012), 0.05, 0.007, transform=fig.transFigure,
                                                    color=LEAVE, clip_on=False))
    fig.text(x, y, text, fontsize=19, fontfamily=HEAD, fontweight=800, color=INK, ha="left", va="top")
    if sub:
        fig.text(x, y - 0.06, sub, fontsize=11, color=INK2, ha="left", va="top")


def note(fig, text, y=0.012, x=0.03):
    """Small grey source note, with the byline on the right."""
    fig.text(x, y, text, fontsize=8, color=INK3, ha="left", va="bottom", linespacing=1.5)
    fig.text(0.97, y, SIGNATURE, fontsize=8.5, color=INK, fontfamily=SANS_BOLD, ha="right", va="bottom")


def tidy(ax):
    """Remove the top and right spines and put a light grid behind the data."""
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def save(fig, name):
    """Save to charts/ at print resolution and close."""
    from config import CHARTS
    CHARTS.mkdir(exist_ok=True)
    fig.savefig(CHARTS / name, dpi=220, bbox_inches="tight", pad_inches=0.25, facecolor=BG)
    plt.close(fig)
