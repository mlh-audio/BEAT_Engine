"""Figure for BERICHT.md from the files of auswerten.py.  python bild.py OUT.png DIR/KEY ..."""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, SOFT, GRID = "#1a1a19", "#6b6a63", "#e4e3dc"
BLUE, GREEN, PINK, YELLOW = "#2a78d6", "#008300", "#e87ba4", "#eda100"
data = [json.loads((Path(p) / "auswertung.json").read_text()) for p in sys.argv[2:]]
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": SOFT,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "axes.edgecolor": GRID,
    }
)
figure, (left, right) = plt.subplots(1, 2, figsize=(12, 4.6), facecolor="#fcfcfb")
for i, d in enumerate(data[::-1]):
    best = i == len(data) - 1
    s = [b["s"] / d["length"] * 100 for b in d["bumps"]]
    r = [max(b["+0.5"]["rms_db"], b["-0.5"]["rms_db"]) for b in d["bumps"]]
    left.plot(s, r, color=BLUE if best else "#b9b8b0", lw=2 if best else 1, label=["", "bestes Horn"][best] or None)
left.plot([], [], color="#b9b8b0", lw=1, label="11 andere Hörner")
left.set(
    xlim=(0, 104),
    ylim=(0, 0.32),
    xlabel="Stelle entlang der Hornwand in %  (0 = Hals, 100 = Mund)",
    ylabel="Pegeländerung in dB, Mittel 1 bis 16 kHz",
)
left.set_title("Wo eine Beule von 0,5 mm stört (25 mm breit)", loc="left", color=INK, fontsize=11)
left.legend(frameon=False, loc="lower left")
d = data[0]
hz = np.array(d["hz"])
worst = lambda e: np.max([d["errors"][e][k]["db_per_hz"] for k in ("+0.5", "-0.5")], axis=0)  # noqa: E731
side = d["errors"]["Treiber seitlich"]["0.5"]
for x, y, color, name in (
    (hz, d["random"]["0.5"]["db_per_hz"], BLUE, "zufällige Wandfehler (Mittel)"),
    (hz, worst("Wand überall"), GREEN, "Wand überall zu dick/dünn"),
    (side["hz"], side["db_per_hz"], PINK, "Treiber seitlich versetzt"),
    (hz, np.maximum(worst("Tiefe"), worst("Öffnung")), YELLOW, "Tiefe oder Öffnung"),
):
    right.plot(x, y, color=color, lw=2, label=name, marker="o" if len(x) < 20 else None, ms=5)
right.axhline(1, color=SOFT, lw=1, ls=(0, (4, 3)))
right.text(1020, 1.02, "Grenze 1 dB", color=SOFT, va="bottom")
right.set(
    xscale="log",
    xlim=(1000, 16500),
    ylim=(0, 1.2),
    xlabel="Frequenz in kHz",
    ylabel="größte Pegeländerung bis 45°, in dB",
)
right.set_xticks([1000, 2000, 4000, 8000, 16000], ["1", "2", "4", "8", "16"])
right.minorticks_off()
right.set_title("Ab welcher Tonhöhe 0,5 mm Fehler stören (bestes Horn)", loc="left", color=INK, fontsize=11)
right.legend(frameon=False, loc="upper left", bbox_to_anchor=(0, 0.82))
for axis in (left, right):
    axis.set_facecolor("#fcfcfb")
    axis.grid(axis="y", color=GRID, lw=0.8)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.tick_params(length=0)
figure.tight_layout()
figure.savefig(sys.argv[1], dpi=150)
