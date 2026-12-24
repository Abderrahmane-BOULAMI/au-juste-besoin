"""Trois façons de poser la même question au même algorithme (un processus gaussien).

- `BoiteNoire` : les dimensions et les charges en entrée, le taux d'utilisation en sortie.
- `SansDimension` : la même chose, avec des rapports sans dimension.
- `PhysiqueDabord` : le modèle n'apprend que la forme des contraintes sous deux charges unitaires. L'addition des
  charges, les critères et l'effet d'échelle sont calculés exactement, puisqu'on les connaît.
"""
from __future__ import annotations

import numpy as np
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel

from .criteres import utilisation, utilisations


def _gp(d, graine=0):
    noyau = ConstantKernel(10.0, (1e-1, 1e5)) * RBF(np.full(d, 2.0), (1e-1, 1e2)) + WhiteKernel(1e-5, (1e-9, 1e-1))
    return GaussianProcessRegressor(noyau, normalize_y=True, random_state=graine)


def dims(geos):
    return np.array([(g.ro, g.t, g.rb, g.e, g.w) for g in geos])


def rapports(geos):
    ro, t, rb, e, w = dims(geos).T
    return np.column_stack([np.log(t / ro), np.log(rb / ro - 1), np.log(e / ro), np.log(w / t)])


def echelles(geos):
    """Ordres de grandeur connus, pour que le modèle n'ait à apprendre que des nombres proches de l'unité."""
    ro, t, _, e, _ = dims(geos).T
    ech = np.empty((len(ro), 3, 6, 2))
    ech[:, 0, :4, 0] = (1 / (2 * np.pi * ro * e))[:, None]
    ech[:, 0, 4:, 0] = (1 / (2 * np.pi * e**2))[:, None]
    ech[:, 1:, :, 0] = (1 / (2 * np.pi * ro * t))[:, None, None]
    ech[:, 0, :, 1] = 1.0
    ech[:, 1:, :, 1] = (ro / t)[:, None, None]
    return ech


class _Standard:
    def _prepare(self, x):
        self.mx, self.sx = x.mean(0), x.std(0)
        return (x - self.mx) / self.sx


class BoiteNoire(_Standard):
    nom = "boîte noire"

    def entrees(self, geos, f, p, s):
        return np.column_stack([dims(geos), f, p, s])

    def apprendre(self, geos, sections, f, p, s):
        x = self._prepare(self.entrees(geos, f, p, s))
        self.gp = _gp(x.shape[1]).fit(x, np.log(utilisation(sections, f, p, s)))
        return self

    def predire(self, geos, f, p, s):
        return np.exp(self.gp.predict((self.entrees(geos, f, p, s) - self.mx) / self.sx))


class SansDimension(BoiteNoire):
    nom = "sans dimension"

    def entrees(self, geos, f, p, s):
        ro, t = dims(geos)[:, :2].T
        return np.column_stack([rapports(geos), np.log(f / (2 * np.pi * ro * t * s)), np.log(p * ro / (t * s))])


class PhysiqueDabord(_Standard):
    nom = "physique d'abord"

    def apprendre(self, geos, sections, *_):
        x = self._prepare(rapports(geos))
        y = (sections / echelles(geos)).reshape(len(geos), -1)
        self.utiles = y.std(0) > 1e-6  # certaines contraintes sont nulles par symétrie
        self.fond = y.mean(0)
        self.gp = _gp(4).fit(x, y[:, self.utiles])
        return self

    def sections(self, geos):
        y = np.tile(self.fond, (len(geos), 1))
        y[:, self.utiles] = self.gp.predict((rapports(geos) - self.mx) / self.sx)
        return y.reshape(-1, 3, 6, 2) * echelles(geos)

    def predire(self, geos, f, p, s):
        return utilisation(self.sections(geos), f, p, s)

    def detail(self, geos, f, p, s):
        return utilisations(self.sections(geos), f, p, s)
