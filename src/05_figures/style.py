"""Shared figure style for the Python exhibits (matched by style.R for the R exhibits).

Okabe–Ito colour-blind-safe palette, one sans-serif font, 9 pt base size. Every figure is saved as a 300 dpi PNG and a
vector PDF with the same name in results/figures/."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OKABE_ITO = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73", "yellow": "#F0E442",
             "blue": "#0072B2", "vermillion": "#D55E00", "purple": "#CC79A7", "grey": "#999999"}
REJECT, NOT_REJECT = OKABE_ITO["blue"], OKABE_ITO["orange"]

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 9,
    "axes.titlesize": 10, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False, "pdf.fonttype": 42,
    "figure.dpi": 100, "savefig.bbox": "tight",
})


def save(fig, figs_dir, name):
    """Write <name>.png (300 dpi) and <name>.pdf."""
    fig.savefig(figs_dir / f"{name}.png", dpi=300)
    fig.savefig(figs_dir / f"{name}.pdf")
    plt.close(fig)
    print(f"OK figure {name}")
