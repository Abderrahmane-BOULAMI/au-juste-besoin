"""Des contraintes linéarisées à un seul chiffre : le taux d'utilisation, qui doit rester sous 1.

La logique est celle des codes d'équipements sous pression : on sépare ce qui tient la pièce (membrane, flexion
primaire) de ce qui vient du raccordement entre deux pièces (flexion locale du tuyau), et on n'accepte pas les mêmes
niveaux. Les seuils sont ceux de l'usage général ; ce n'est pas une vérification selon le RCC-M.
"""
from __future__ import annotations

import numpy as np

NOMS = ("cisaillement du flasque", "flexion du flasque", "membrane du tuyau", "flexion du tuyau")
SEUILS = np.array([1.0, 1.5, 1.5, 3.0])  # en multiples de la contrainte admissible S


def von_mises(rr, tt, zz, rz):
    return np.sqrt(0.5 * ((rr - tt) ** 2 + (tt - zz) ** 2 + (zz - rr) ** 2) + 3 * rz**2)


def utilisations(sections, f, p, s):
    """Quatre taux d'utilisation. `sections` : (..., 3 coupes, 6 composantes, 2 chargements) ; f en N, p et s en MPa."""
    c = sections[..., 0] * np.asarray(f)[..., None, None] + sections[..., 1] * np.asarray(p)[..., None, None]
    m, fl = c[..., :4], c[..., 4:]
    membrane = von_mises(m[..., 0], m[..., 1], m[..., 2], m[..., 3])
    pire = np.zeros_like(membrane)
    for signe in (1, -1):
        rr = m[..., 0] + signe * fl[..., 0] * np.array([1, 0, 0])  # la flexion agit selon r dans le flasque
        zz = m[..., 2] + signe * fl[..., 0] * np.array([0, 1, 1])  # et selon z dans le tuyau
        pire = np.maximum(pire, von_mises(rr, m[..., 1] + signe * fl[..., 1], zz, m[..., 3]))
    u = np.stack([membrane[..., 0], pire[..., 0], membrane[..., 1:].max(-1), pire[..., 1:].max(-1)], -1)
    return u / (SEUILS * np.asarray(s)[..., None])


def utilisation(sections, f, p, s):
    return utilisations(sections, f, p, s).max(-1)
