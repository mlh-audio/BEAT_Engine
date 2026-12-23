"""Picture of the cloud test, field ratio 15 and 90 degrees: python bild.py FOLDER_WITH_WINNERS OUT.png"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from waveguide_opt.round_map import SHOWN, widths

INK, MUTED, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
WALLS = {"present": ("heutige Formel", "#257de0"), "rosse": ("R-OSSE", "#f47230"), "free": ("freie Kurve", "#00b894")}

if __name__ == "__main__":
    folder = Path(sys.argv[1])
    plt.rcParams |= {"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED}
    plt.rcParams |= {"xtick.color": MUTED, "ytick.color": MUTED, "axes.edgecolor": GRID}
    figure, (left, right) = plt.subplots(1, 2, figsize=(11, 4.4), width_ratios=(2, 1), facecolor=SURFACE)
    shown = (SHOWN >= 1000) & (SHOWN <= 8100)
    for name, (label, color) in WALLS.items():
        files = [np.load(folder / f"90_15_{name}_finder_{seed}.npz") for seed in (1, 2, 3)]
        curves = [f["flat"] if f["flat"].ndim == 1 else widths(f["flat"]) for f in files]
        left.plot(SHOWN[shown], np.median(curves, axis=0)[shown], color=color, lw=2, label=label)
        r, z = files[0]["wall"]
        right.plot(z - z[-1], r, color=color, lw=2, label=label)
    left.axhline(90, color=MUTED, lw=1, ls=(0, (4, 3)))
    left.text(8300, 90.8, "Ziel 90", color=MUTED, fontsize=9)
    left.set(
        xscale="log",
        xlim=(950, 9800),
        ylim=(60, 110),
        ylabel="Breite des Schallkegels in Grad (-6 dB)",
        xlabel="Frequenz in kHz",
    )
    left.set_xticks([1000, 2000, 4000, 8000], ["1", "2", "4", "8"])
    left.minorticks_off()
    left.annotate("Buckel", (4490, 103.5), (5200, 107), color=INK, arrowprops={"arrowstyle": "-", "color": MUTED})
    left.legend(frameon=False, loc="lower right")
    left.set_title("Wie breit das Horn abstrahlt", loc="left", color=INK)
    right.set(xlabel="Abstand von der Front in mm", ylabel="Halbmesser in mm", aspect="equal")
    right.set_title("Hornwand (Hals links)", loc="left", color=INK)
    for axis in (left, right):
        axis.set_facecolor(SURFACE)
        axis.grid(color=GRID, lw=0.8)
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    figure.savefig(sys.argv[2], dpi=160)
