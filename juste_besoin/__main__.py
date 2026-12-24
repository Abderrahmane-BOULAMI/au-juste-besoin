"""python -m juste_besoin [etudes | piece | page]"""
from __future__ import annotations

import argparse
import warnings
from pathlib import Path

from sklearn.exceptions import ConvergenceWarning

from . import etudes, export, figures
from .base import Besoin
from .choix import avec_preuve, par_formule
from .criteres import NOMS, utilisations
from .fem import resoudre
from .modele import PhysiqueDabord

RACINE = Path(__file__).resolve().parent.parent


def piece(a):
    b = Besoin(a.diametre / 2, a.epaisseur, a.diametre / 2 + a.largeur, a.effort * 1e3, a.pression / 10, a.admissible)
    options = b.options()
    geos, sections = etudes.experiences(400, 1)
    modele = PhysiqueDabord().apprendre(geos[:100], sections[:100])
    for nom, c in (("Formule", par_formule(b, options)), ("Au juste besoin", avec_preuve(b, options, etudes.predire(modele, b, options)))):
        if c is None:
            print(f"{nom:16} aucune pièce disponible ne convient")
            continue
        g, u = c.geometrie, utilisations(resoudre(c.geometrie), b.f, b.p, b.s)
        i = int(u.argmax())
        print(f"{nom:16} tôle {g.e:.0f} mm, cordon {g.w:.0f} mm, {g.masse:.1f} kg, {NOMS[i]} à {100 * u[i]:.0f} % : {'tient' if u[i] <= 1 else 'NE TIENT PAS'}")


def main():
    warnings.simplefilter("ignore", ConvergenceWarning)
    p = argparse.ArgumentParser(prog="juste_besoin", description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    s.add_parser("etudes", help="refait toutes les mesures et les figures (environ deux minutes)")
    s.add_parser("page", help="prépare le modèle utilisé par la page web")
    q = s.add_parser("piece", help="choisit une pièce pour un besoin donné")
    for nom, defaut, aide in (("diametre", 300, "mm"), ("epaisseur", 12, "mm"), ("largeur", 80, "largeur du flasque, mm"), ("effort", 750, "kN"),
                              ("pression", 60, "bar"), ("admissible", 115, "contrainte admissible, MPa")):
        q.add_argument(f"--{nom}", type=float, default=defaut, help=aide)
    a = p.parse_args()
    if a.action == "piece":
        piece(a)
    elif a.action == "page":
        export.exporter(RACINE / "web" / "modele.json")
    else:
        sortie, _, points = etudes.tout()
        figures.tout(sortie, points, RACINE / "docs")


if __name__ == "__main__":
    main()
