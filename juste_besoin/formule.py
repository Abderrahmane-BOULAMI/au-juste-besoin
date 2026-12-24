"""Le calcul à la main : plaque annulaire mince, posée sur son bord extérieur, guidée par le tuyau au bord intérieur."""
from __future__ import annotations

import numpy as np

from .criteres import von_mises
from .fem import NU


def moment_au_pied(f, a, b):
    """Moment radial par unité de longueur au bord intérieur, pour un effort axial total f (théorie de Kirchhoff)."""
    k = f / (4 * np.pi)  # pente = c1 r + c2 / r + k r ln r, à la rigidité près
    # pente nulle en a : c2 = -(c1 + k ln a) a² ; moment nul en b : c1 (1 + nu) - c2 (1 - nu) / b² + k ((1 + nu) ln b + 1) = 0
    q = (1 - NU) * a**2 / b**2
    c1 = -k * ((1 + NU) * np.log(b) + 1 + q * np.log(a)) / (1 + NU + q)
    c2 = -(c1 + k * np.log(a)) * a**2
    return np.abs(c1 * (1 + NU) - c2 * (1 - NU) / a**2 + k * ((1 + NU) * np.log(a) + 1))


def utilisation_formule(ro, rb, e, f, s):
    tau = f / (2 * np.pi * ro * e)
    sigma = 6 * moment_au_pied(f, ro, rb) / e**2
    return np.maximum(von_mises(0, 0, 0, tau) / s, von_mises(sigma, NU * sigma, 0, tau) / (1.5 * s))
