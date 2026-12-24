"""Les deux figures de la page et du README."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

ENCRE, GRIS, ROUGE, VERT, FOND = "#13232c", "#566771", "#c8321e", "#0b7565", "#e3e9ec"


def _style():
    connues = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams.update({"font.family": next(p for p in ("Archivo", "Liberation Sans", "Arial", "DejaVu Sans") if p in connues), "font.size": 13, "text.color": ENCRE, "axes.edgecolor": GRIS,
                         "axes.labelcolor": GRIS, "xtick.color": GRIS, "ytick.color": GRIS, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": FOND, "axes.facecolor": FOND, "savefig.facecolor": FOND, "axes.titleweight": "bold", "axes.titlelocation": "left"})


def apprentissage(courbes, dossier: Path):
    fig, ax = plt.subplots(figsize=(8, 5.4))
    for (nom, c), coul in zip(courbes.items(), ("#8c9aa2", "#4b7f97", ENCRE)):
        n, y = [int(k) for k in c], [100 * v["mediane"] for v in c.values()]
        ax.plot(n, y, "-o", color=coul, lw=2.6 if coul == ENCRE else 2, ms=7)
        ax.annotate(nom.capitalize(), (n[-1], y[-1]), xytext=(12, 0), textcoords="offset points", va="center", color=coul, weight="bold")
    ax.set(xscale="log", yscale="log", xlabel="Calculs par éléments finis utilisés pour apprendre", xlim=(22, 420))
    ax.set_title("Erreur médiane sur 400 pièces jamais vues", pad=16)
    ax.set_xticks(n, [str(v) for v in n])
    ax.set_yticks([0.01, 0.1, 1, 10, 50], ["0,01 %", "0,1 %", "1 %", "10 %", "50 %"])
    ax.minorticks_off()
    ax.grid(axis="y", color="#c6d1d6", lw=0.8)
    fig.subplots_adjust(left=0.1, right=0.76, top=0.88, bottom=0.13)
    fig.savefig(dossier / "apprentissage.png", dpi=200)
    plt.close(fig)


def formule(carte, dossier: Path):
    _, t, _, u = carte
    fig, ax = plt.subplots(figsize=(8, 5.4))
    ax.axhspan(1, 1.6, color=ROUGE, alpha=0.08, lw=0)
    ax.axhline(1, color=ENCRE, lw=1.5)
    for masque, coul in ((u <= 1, VERT), (u > 1, ROUGE)):
        ax.scatter(100 * t[masque], 100 * u[masque] / 100, s=34, color=coul, alpha=0.8, lw=0)
    ax.text(14.1, 1.03, "limite dépassée", ha="right", color=ROUGE, weight="bold")
    ax.text(4.95, 0.47, "matière en trop", ha="left", va="bottom", color=VERT, weight="bold")
    ax.set(xlabel="Épaisseur du tuyau, en part de son rayon", ylim=(0.45, 1.6), xlim=(4.8, 14.2))
    ax.set_title("Part utilisée des pièces choisies par la formule", pad=16)
    ax.set_xticks([5, 8, 11, 14], ["5 %", "8 %", "11 %", "14 %"])
    ax.set_yticks([0.5, 0.75, 1, 1.25, 1.5], ["50 %", "75 %", "100 %", "125 %", "150 %"])
    fig.subplots_adjust(left=0.11, right=0.97, top=0.88, bottom=0.13)
    fig.savefig(dossier / "formule.png", dpi=200)
    plt.close(fig)


def tout(sortie, points, dossier: Path):
    _style()
    dossier.mkdir(exist_ok=True)
    apprentissage(sortie["apprentissage"], dossier)
    formule([np.asarray(v) for v in points["carte"]], dossier)
