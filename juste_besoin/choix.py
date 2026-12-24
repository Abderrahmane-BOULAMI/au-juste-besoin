"""Choisir la pièce la plus légère qui tient, avec plus ou moins de prudence."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .criteres import utilisation
from .fem import Geometrie, resoudre
from .formule import utilisation_formule


@dataclass(frozen=True)
class Choix:
    geometrie: Geometrie
    calculs: int = 0  # nombre de calculs par éléments finis demandés


def par_formule(besoin, options):
    """La pratique de départ : première tôle qui passe la formule, cordon de 0,7 fois l'épaisseur du tuyau."""
    w = min({g.w for g in options}, key=lambda v: abs(v - 0.7 * besoin.t))
    for g in sorted((g for g in options if g.w == w), key=lambda g: g.e):
        if utilisation_formule(besoin.ro, besoin.rb, g.e, besoin.f, besoin.s) <= 1:
            return Choix(g)
    return None


def par_modele(besoin, options, predit, marge=1.0):
    """La pièce la plus légère que le modèle juge acceptable."""
    bons = [(g.masse, i) for i, g in enumerate(options) if predit[i] * marge <= 1]
    return Choix(options[min(bons)[1]]) if bons else None


def avec_preuve(besoin, options, predit, calcul=None):
    """Le modèle propose, le calcul vérifie. En cas de refus, l'écart constaté corrige le modèle et on recommence."""
    calcul = calcul or (lambda g: float(utilisation(resoudre(g), besoin.f, besoin.p, besoin.s)))
    correction, refuses = 1.0, set()
    ordre = np.argsort([g.masse for g in options])
    for essais in range(1, len(options) + 1):
        i = next((i for i in ordre if i not in refuses and predit[i] * correction <= 1), None)
        if i is None:
            return None
        u = calcul(options[i])
        if u <= 1:
            return Choix(options[i], essais)
        refuses.add(i)
        correction = max(correction, u / predit[i])
    return None
