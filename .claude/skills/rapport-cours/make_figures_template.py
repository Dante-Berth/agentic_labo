#!/usr/bin/env python3
"""Figures of a course-like report (skill rapport-cours). One function per figure, one call per figure at the bottom.

Rules: symbols and code names only inside the image (one figure set serves the French and English documents);
every word goes in the LaTeX caption. Synthetic data use a fixed seed and are said to be synthetic in the caption.

    ~/Documents/Git/PhysiCell/.venv/bin/python make_<topic>_figures.py
writes <OUT>/fig_<name>.{pdf,png}; look at every PNG before inserting it.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "<relative path to the report folder>")
BLUE, ORANGE, GREEN, RED, GREY, VIOLET = "#2f7ed8", "#ef6c3a", "#2e9e5b", "#d64545", "#8a8a8a", "#7b4fb0"
plt.rcParams.update({"font.size": 9, "mathtext.fontset": "cm", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9, "axes.titlelocation": "left",
                     "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6})
W = 6.5  # text width of cours.sty documents (A4, 2.2 cm margins), inches


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, f"fig_{name}.{ext}"), dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("wrote", f"fig_{name}.pdf")


def example():
    rng = np.random.default_rng(1)  # fixed seed: the figure is reproducible
    x = rng.normal(0, 1, 200)
    fig, ax = plt.subplots(figsize=(W * 0.5, 2.0))
    ax.scatter(x, x + rng.normal(0, 0.3, x.size), s=4, color=BLUE, alpha=0.5, lw=0)
    ax.set(xlabel="$x$", ylabel="$y$", title="(a)")
    fig.tight_layout()
    save(fig, "example")


if __name__ == "__main__":
    for f in (example,):
        f()
