"""Éléments finis axisymétriques, élasticité linéaire, quadrilatères à 8 nœuds.

Le maillage a toujours la même topologie : seules les coordonnées changent d'une géométrie à l'autre.
La structure de la matrice est donc calculée une fois pour toutes, ce qui rend chaque calcul très rapide.

Unités : millimètre, newton, mégapascal.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.sparse import csc_matrix
from scipy.sparse.linalg import splu

E, NU = 176_000.0, 0.3  # acier austénitique à chaud ; sans effet sur les contraintes, seulement sur les déplacements
G = 1 / np.sqrt(3)
GAUSS = np.array([(-G, -G), (G, -G), (G, G), (-G, G)])
COINS = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])


@dataclass(frozen=True)
class Geometrie:
    """Tuyau de rayon extérieur `ro` et d'épaisseur `t`, flasque jusqu'au rayon `rb`, d'épaisseur `e`, soudé avec une gorge à 45° de côté `w`."""

    ro: float
    t: float
    rb: float
    e: float
    w: float

    @property
    def ri(self) -> float:
        return self.ro - self.t

    @property
    def masse(self) -> float:
        """Masse du flasque et de ses deux cordons, en kg (acier, 7 900 kg/m³)."""
        plaque = np.pi * (self.rb**2 - self.ro**2) * self.e
        cordon = 2 * np.pi * (self.ro + self.w / 3) * self.w**2 / 2
        return float((plaque + 2 * cordon) * 7.9e-6)


@dataclass(frozen=True)
class Finesse:
    paroi: int = 3  # éléments dans l'épaisseur du tuyau
    ame: int = 4  # dans l'épaisseur du flasque
    cordon: int = 2  # sur la largeur du cordon de soudure
    voile: int = 12  # entre le cordon et le bord extérieur
    tube: int = 12  # sur chaque longueur libre du tuyau


def formes(xi, eta):
    """Fonctions de forme de l'élément à 8 nœuds (4 coins puis 4 milieux) et leurs dérivées."""
    a, b = COINS[:, 0], COINS[:, 1]
    n, dx, dy = np.empty(8), np.empty(8), np.empty(8)
    n[:4] = (1 + a * xi) * (1 + b * eta) * (a * xi + b * eta - 1) / 4
    dx[:4] = a * (1 + b * eta) * (2 * a * xi + b * eta) / 4
    dy[:4] = b * (1 + a * xi) * (a * xi + 2 * b * eta) / 4
    n[4:] = (1 - xi**2) * (1 - eta) / 2, (1 + xi) * (1 - eta**2) / 2, (1 - xi**2) * (1 + eta) / 2, (1 - xi) * (1 - eta**2) / 2
    dx[4:] = -xi * (1 - eta), (1 - eta**2) / 2, -xi * (1 + eta), -(1 - eta**2) / 2
    dy[4:] = -(1 - xi**2) / 2, -(1 + xi) * eta, (1 - xi**2) / 2, -(1 - xi) * eta
    return n, dx, dy


def _gradue(n, raison):
    """n intervalles sur [0, 1], de plus en plus grands quand raison > 1."""
    pas = raison ** np.arange(n)
    return np.concatenate([[0], np.cumsum(pas) / pas.sum()])


class Topologie:
    """Numérotation des nœuds, valable pour toutes les géométries d'une même finesse."""

    def __init__(self, f: Finesse):
        self.f = f
        index: dict[tuple[int, int], int] = {}

        def noeud(i, j):
            return index.setdefault((i, j), len(index))

        # grille en demi-pas : i dans le sens radial (0 = peau interne), j dans le sens axial (0 = bas du tuyau)
        self.nj = 2 * (2 * f.tube + f.ame)
        self.j0, self.j1 = 2 * f.tube, 2 * (f.tube + f.ame)
        self.ip = 2 * f.paroi
        self.ni = self.ip + 2 * (f.cordon + f.voile)
        cases = [(i, j) for j in range(0, self.nj, 2) for i in range(0, self.ip, 2)]
        cases += [(i, j) for i in range(self.ip, self.ni, 2) for j in range(self.j0, self.j1, 2)]
        self.cases = cases
        self.elements = np.array([[noeud(i, j), noeud(i + 2, j), noeud(i + 2, j + 2), noeud(i, j + 2),
                                   noeud(i + 1, j), noeud(i + 2, j + 1), noeud(i + 1, j + 2), noeud(i, j + 1)] for i, j in cases])
        self.index, self.n = index, len(index)
        self.ij = np.array(list(index))
        ddl = np.stack([2 * self.elements, 2 * self.elements + 1], -1).reshape(len(cases), 16)
        self.ddl = ddl
        self.bloques = np.array([2 * index[self.ni, j] + 1 for j in range(self.j0, self.j1 + 1)])
        self.libres = np.setdiff1d(np.arange(2 * self.n), self.bloques)
        place = np.full(2 * self.n, -1)
        place[self.libres] = np.arange(len(self.libres))
        lignes, colonnes = place[np.repeat(ddl, 16, 1).ravel()], place[np.tile(ddl, (1, 16)).ravel()]
        self.garde = (lignes >= 0) & (colonnes >= 0)
        self.lignes, self.colonnes = lignes[self.garde], colonnes[self.garde]
        self.formes = [formes(*g) for g in GAUSS]

    def coordonnees(self, g: Geometrie):
        f = self.f
        longueur = 4 * np.sqrt((g.ro - g.t / 2) * g.t)  # au-delà, l'effet du flasque sur le tuyau est amorti
        demi = g.e / 2 + g.w
        s = _gradue(f.tube, 1.18)
        z_tube = np.concatenate([-(demi + longueur * s[::-1]), demi + longueur * s])
        z_coin = np.concatenate([z_tube[: f.tube], np.linspace(-demi, demi, f.ame + 1), z_tube[f.tube + 2:]])
        r_coin = np.concatenate([np.linspace(g.ri, g.ro, f.paroi + 1), g.ro + g.w * np.arange(1, f.cordon + 1) / f.cordon,
                                 g.ro + g.w + (g.rb - g.ro - g.w) * _gradue(f.voile, 1.12)[1:]])
        r_demi = np.interp(np.arange(self.ni + 1) / 2, np.arange(len(r_coin)), r_coin)
        z_demi = np.interp(np.arange(self.nj + 1) / 2, np.arange(len(z_coin)), z_coin)
        r = r_demi[self.ij[:, 0]]
        z = z_demi[self.ij[:, 1]].copy()
        dans_flasque = self.ij[:, 0] > self.ip
        z[dans_flasque] *= (g.e / 2 + np.maximum(0, g.ro + g.w - r[dans_flasque])) / demi  # le cordon s'affine à 45°
        return np.column_stack([r, z])


@lru_cache(maxsize=8)
def topologie(f: Finesse) -> Topologie:
    return Topologie(f)


def _elasticite():
    c = E / ((1 + NU) * (1 - 2 * NU))
    d = np.full((4, 4), 0.0)
    d[:3, :3] = c * NU
    d[range(3), range(3)] = c * (1 - NU)
    d[3, 3] = E / (2 * (1 + NU))
    return d


D = _elasticite()  # ordre : rr, tt, zz, rz


def _cinematique(xy, forme):
    """Matrice déformation-déplacement, jacobien et rayon, pour tous les éléments à la fois."""
    n, dx, dy = forme
    j11, j12 = xy[:, :, 0] @ dx, xy[:, :, 1] @ dx
    j21, j22 = xy[:, :, 0] @ dy, xy[:, :, 1] @ dy
    det = j11 * j22 - j12 * j21
    dr = (j22[:, None] * dx - j12[:, None] * dy) / det[:, None]
    dz = (-j21[:, None] * dx + j11[:, None] * dy) / det[:, None]
    rayon = xy[:, :, 0] @ n
    b = np.zeros((len(xy), 4, 16))
    b[:, 0, 0::2] = dr
    b[:, 1, 0::2] = n / rayon[:, None]
    b[:, 2, 1::2] = dz
    b[:, 3, 0::2], b[:, 3, 1::2] = dz, dr
    return b, det, rayon


SIMPSON = np.array([1, 4, 1]) / 6  # force nodale exacte pour une charge linéaire en r sur un bord droit


class Solution:
    """Réponse à deux chargements unitaires : effort axial de 1 N (colonne 0) et pression interne de 1 MPa (colonne 1)."""

    def __init__(self, g: Geometrie, f: Finesse = Finesse()):
        top = topologie(f)
        self.g, self.top = g, top
        self.x = top.coordonnees(g)
        xy = self.x[top.elements]
        k = np.zeros((len(xy), 16, 16))
        for forme in top.formes:
            b, det, rayon = _cinematique(xy, forme)
            k += np.einsum("eki,kl,elj,e->eij", b, D, b, 2 * np.pi * det * rayon, optimize=True)
        n = len(top.libres)
        self.k = csc_matrix((k.ravel()[top.garde], (top.lignes, top.colonnes)), shape=(n, n))
        self.charges = self._charges()
        self.u = np.zeros((2 * top.n, 2))
        self.u[top.libres] = splu(self.k, permc_spec="MMD_AT_PLUS_A", options={"SymmetricMode": True}, diag_pivot_thresh=0.0).solve(self.charges[top.libres])
        self.k_complet = k

    def _charges(self):
        top, g, x = self.top, self.g, self.x
        p = np.zeros((2 * top.n, 2))
        section = np.pi * (g.ro**2 - g.ri**2)
        fond = np.pi * g.ri**2 / section  # traction axiale due à la pression sur les fonds, par MPa
        for j, signe, axial in ((top.nj, 1, 1 / section), (0, -1, 0.0)):
            for i in range(0, top.ip, 2):
                ids = [top.index[i + a, j] for a in range(3)]
                r = x[ids, 0]
                poids = 2 * np.pi * r * (r[2] - r[0]) * SIMPSON
                p[2 * np.array(ids) + 1] += np.outer(poids, [axial, signe * fond])
        for j in range(0, top.nj, 2):
            ids = [top.index[0, j + a] for a in range(3)]
            p[2 * np.array(ids), 1] += 2 * np.pi * g.ri * (x[ids[2], 1] - x[ids[0], 1]) * SIMPSON
        return p

    def contraintes_gauss(self):
        """Contraintes (élément, point, composante, chargement) aux points d'intégration, où elles sont les plus justes."""
        top = self.top
        ue = self.u[top.ddl]
        return np.stack([np.einsum("kl,elj,ejc->ekc", D, _cinematique(self.x[top.elements], f)[0], ue, optimize=True) for f in top.formes], 1)

    def contraintes_noeuds(self):
        """Contraintes extrapolées aux nœuds puis moyennées entre éléments voisins."""
        top, s = self.top, self.contraintes_gauss()
        local = np.vstack([COINS, [(0, -1), (1, 0), (0, 1), (-1, 0)]]) * np.sqrt(3)
        a = np.array([[(1 + q[0] * c[0]) * (1 + q[1] * c[1]) / 4 for c in COINS] for q in local])
        au = np.einsum("np,epkc->enkc", a, s)
        somme, compte = np.zeros((top.n, 4, 2)), np.zeros(top.n)
        np.add.at(somme, top.elements, au)
        np.add.at(compte, top.elements, 1)
        return somme / compte[:, None, None]

    def sections(self):
        """Contraintes linéarisées sur trois coupes : pied du flasque, tuyau au-dessus et au-dessous du cordon.

        Renvoie un tableau (coupe, 6 composantes, chargement) : membrane rr, tt, zz, rz, puis flexion dans le sens
        de la coupe et flexion circonférentielle. Tout vient des efforts nodaux ou des points d'intégration voisins.
        """
        f, s = self.top.f, self.contraintes_gauss()
        nb = f.paroi * (2 * f.tube + f.ame)
        paroi = s[:nb].reshape(2 * f.tube + f.ame, f.paroi, 4, 4, 2)
        ame = s[nb:].reshape(f.cordon + f.voile, f.ame, 4, 4, 2)

        def lineariser(profil, sens):
            """profil : (points, composante, chargement) aux points de Gauss de n éléments égaux dans l'épaisseur."""
            n = len(profil) // 2
            y = np.array([(2 * i + 1 + q * G) / n - 1 for i in range(n) for q in (-1, 1)])  # de -1 à 1
            m = profil.mean(0)
            fl = 3 * (profil * y[:, None, None]).mean(0) / np.mean(3 * y * y)
            return np.vstack([m, fl[[sens, 1]]])

        a = f.cordon  # le pied du flasque est au début du premier élément après le cordon
        pied = self._extrapole(ame[a], ame[a + 1], self._pas_radial(a), axe=0)
        haut = f.tube + f.ame
        dessus = self._extrapole(paroi[haut], paroi[haut + 1], self._pas_axial(haut), axe=1)
        dessous = self._extrapole(paroi[f.tube - 1], paroi[f.tube - 2], self._pas_axial(f.tube - 1), axe=1, renverse=True)
        return np.stack([lineariser(pied, 0), lineariser(dessus, 2), lineariser(dessous, 2)])

    def _pas_radial(self, colonne):
        top = self.top
        r = [self.x[top.index[top.ip + 2 * (colonne + k), top.j0], 0] for k in range(3)]
        return r[1] - r[0], r[2] - r[1]

    def _pas_axial(self, rangee):
        top = self.top
        sens = 1 if rangee >= top.f.tube + top.f.ame else -1
        base = rangee if sens > 0 else rangee + 1
        z = [self.x[top.index[0, 2 * (base + sens * k)], 1] for k in range(3)]
        return abs(z[1] - z[0]), abs(z[2] - z[1])

    @staticmethod
    def _extrapole(premier, second, pas, axe, renverse=False):
        """Prolonge jusqu'à la coupe, par une parabole, les valeurs des trois rangées de points de Gauss les plus proches."""
        pres, loin = ([0, 3], [1, 2]) if axe == 0 else ([0, 1], [3, 2])
        if renverse:
            pres, loin = loin, pres
        n = len(premier)
        rang = [premier[:, pres].reshape(2 * n, 4, 2), premier[:, loin].reshape(2 * n, 4, 2), second[:, pres].reshape(2 * n, 4, 2)]
        h1, h2 = pas
        d = np.array([h1 * (1 - G) / 2, h1 * (1 + G) / 2, h1 + h2 * (1 - G) / 2])
        c = [np.prod([d[j] / (d[j] - d[i]) for j in range(3) if j != i]) for i in range(3)]
        return sum(ci * r for ci, r in zip(c, rang))


def resoudre(g: Geometrie, f: Finesse = Finesse()) -> np.ndarray:
    return Solution(g, f).sections()
