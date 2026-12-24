"""Le calcul est-il juste ? On le compare à des solutions exactes, à l'équilibre et à des maillages plus fins."""
import numpy as np
import pytest

from juste_besoin.base import besoins, geometrie, plan
from juste_besoin.criteres import utilisation
from juste_besoin.fem import Finesse, Geometrie, Solution, resoudre, topologie
from juste_besoin.formule import moment_au_pied

G = Geometrie(ro=150, t=12, rb=230, e=30, w=8)


def test_tuyau_epais_sous_pression_solution_de_lame():
    sol = Solution(G)
    n = topologie(Finesse()).f.paroi
    r = sol.x[sol.top.elements[:n]][:, :, 0]
    s = sol.contraintes_gauss()[:n, :, :, 1]  # rangée du bas, loin du flasque
    for el in range(n):
        for q, (n8, _, _) in enumerate(sol.top.formes):
            rayon = r[el] @ n8
            a, b = G.ri**2 / (G.ro**2 - G.ri**2), G.ro**2 / rayon**2
            assert s[el, q, 1] == pytest.approx(a * (1 + b), rel=0.01)  # contrainte circonférentielle
            assert s[el, q, 2] == pytest.approx(a, rel=0.03)  # contrainte axiale


def test_equilibre_l_effort_passe_entierement_par_le_flasque():
    sec = resoudre(G)
    pied = G.ro + G.w
    assert abs(sec[0, 3, 0]) == pytest.approx(1 / (2 * np.pi * pied * G.e), rel=1e-3)
    reaction = Solution(G)
    ku = np.zeros(2 * reaction.top.n)
    np.add.at(ku, reaction.top.ddl, np.einsum("eij,ej->ei", reaction.k_complet, reaction.u[reaction.top.ddl][..., 0]))
    assert ku[reaction.top.bloques].sum() == pytest.approx(-1, rel=1e-6)


def test_plaque_mince_la_formule_de_kirchhoff():
    g = Geometrie(ro=150, t=75, rb=260, e=8, w=1)
    flexion = abs(resoudre(g, Finesse(8, 6, 4, 40, 20))[0, 4, 0])
    assert flexion == pytest.approx(6 * moment_au_pied(1, 151, 260) / g.e**2, rel=0.02)


def test_similitude_doubler_la_piece_divise_les_contraintes_par_quatre():
    double = Geometrie(*(2 * v for v in (G.ro, G.t, G.rb, G.e, G.w)))
    a, b = resoudre(G), resoudre(double)
    assert np.allclose(a[..., 0], 4 * b[..., 0], rtol=1e-6, atol=1e-12)
    assert np.allclose(a[..., 1], b[..., 1], rtol=1e-6, atol=1e-9)


def test_le_maillage_courant_suffit():
    ecarts = []
    for x, b in zip(plan(12, 99), besoins(12, 98)):
        g = geometrie(x, b.ro)
        f, p = 0.3 * b.s * np.pi * (g.ro**2 - g.ri**2), 0.4 * b.s * g.t / g.ro
        ecarts.append(utilisation(resoudre(g), f, p, b.s) / utilisation(resoudre(g, Finesse(8, 16, 8, 40, 40)), f, p, b.s) - 1)
    assert np.abs(ecarts).max() < 0.03
