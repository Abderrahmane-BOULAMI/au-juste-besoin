"""Les données : un plan d'expériences de géométries calculées, et des cahiers des charges tirés au hasard."""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass

import numpy as np
from scipy.stats import qmc

from .fem import Geometrie, resoudre

TOLES = np.array([8, 10, 12, 15, 18, 20, 22, 25, 28, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 110, 120, 130, 150], float)
CORDONS = np.array([4, 5, 6, 8, 10, 12, 15, 18, 20, 25, 30], float)
BORNES = np.array([(0.04, 0.16), (1.2, 1.85), (0.045, 0.75), (0.35, 1.05)])  # t/ro, rb/ro, e/ro, w/t


@dataclass(frozen=True)
class Besoin:
    """Ce que l'étude reçoit : le tuyau, la place disponible, les charges et la matière."""

    ro: float
    t: float
    rb: float
    f: float
    p: float
    s: float

    def options(self):
        """Toutes les solutions fabricables : épaisseurs de tôle du commerce et cordons usuels."""
        toles = TOLES[(TOLES >= 0.05 * self.ro) & (TOLES <= 0.7 * self.ro)]
        cordons = CORDONS[(CORDONS >= 0.4 * self.t) & (CORDONS <= self.t) & (CORDONS <= 0.6 * (self.rb - self.ro))]
        if not len(cordons):
            cordons = CORDONS[[np.argmin(abs(CORDONS - 0.7 * self.t))]]
        return [Geometrie(self.ro, self.t, self.rb, float(e), float(w)) for e in toles for w in cordons]


def besoins(n, graine):
    """Des cahiers des charges plausibles : tuyaux de 120 à 520 mm de diamètre, 20 à 75 % de la pression admissible."""
    rng = np.random.default_rng(graine)
    liste = []
    for _ in range(n):
        ro = rng.uniform(60, 260)
        t = ro * rng.uniform(0.05, 0.14)
        rb = ro * (1 + rng.uniform(0.25, 0.8))
        s = rng.uniform(95, 140)
        p = rng.uniform(0.2, 0.75) * s * t / (ro - t / 2)
        f = rng.uniform(0.1, 0.55) * s * np.pi * (ro**2 - (ro - t) ** 2)
        liste.append(Besoin(*(float(round(v, 3)) for v in (ro, t, rb, f, p, s))))
    return liste


def plan(n, graine):
    """Hypercube latin sur les quatre rapports de forme ; le rayon n'a pas d'importance, il se déduit par similitude."""
    x = np.empty((0, 4))
    while len(x) < n:
        u = qmc.LatinHypercube(4, seed=graine).random(2 * n)
        graine += 1000
        lo, hi = BORNES[:, 0], BORNES[:, 1]
        v = lo + u * (hi - lo)
        v[:, 2] = np.exp(np.log(lo[2]) + u[:, 2] * np.log(hi[2] / lo[2]))
        x = np.vstack([x, v[v[:, 0] * v[:, 3] <= 0.6 * (v[:, 1] - 1)]])
    return x[:n]


def geometrie(rapports, ro=100.0):
    t, rb, e, w = rapports
    return Geometrie(ro, t * ro, rb * ro, e * ro, w * t * ro)


def calculer(geometries, coeurs=2):
    """Lance les éléments finis sur une liste de géométries."""
    if len(geometries) < 200 or coeurs == 1:
        return np.array([resoudre(g) for g in geometries])
    with ProcessPoolExecutor(coeurs) as pool:
        return np.array(list(pool.map(resoudre, geometries, chunksize=50)))
