"""Le modèle appris et la règle de choix font-ils ce que la page raconte ?"""
import numpy as np
import pytest

from juste_besoin.base import Besoin, besoins, calculer
from juste_besoin.choix import avec_preuve, par_formule, par_modele
from juste_besoin.criteres import utilisation, von_mises
from juste_besoin.etudes import charges, experiences, predire
from juste_besoin.fem import Geometrie, resoudre
from juste_besoin.modele import PhysiqueDabord


@pytest.fixture(scope="module")
def modele():
    geos, sections = experiences(400, 1)
    return PhysiqueDabord().apprendre(geos[:50], sections[:50])


def test_von_mises_traction_et_cisaillement():
    assert von_mises(100, 0, 0, 0) == pytest.approx(100)
    assert von_mises(0, 0, 0, 100) == pytest.approx(100 * np.sqrt(3))


def test_cinquante_calculs_suffisent_pour_un_ecart_median_sous_deux_pour_cent(modele):
    geos, sections = experiences(400, 7)
    f, p, s = charges(400, geos, 8)
    ecart = np.abs(modele.predire(geos, f, p, s) / utilisation(sections, f, p, s) - 1)
    assert np.median(ecart) < 0.02


def test_la_preuve_ne_laisse_passer_aucune_piece_non_conforme(modele):
    for b in besoins(15, 123):
        options = b.options()
        c = avec_preuve(b, options, predire(modele, b, options))
        assert c is not None and c.calculs >= 1
        assert utilisation(resoudre(c.geometrie), b.f, b.p, b.s) <= 1


def test_la_preuve_corrige_un_modele_trop_optimiste():
    b = Besoin(ro=150, t=12, rb=230, f=1.0e6, p=5.0, s=115)
    options = b.options()
    vrai = utilisation(calculer(options, 1), b.f, b.p, b.s)
    assert vrai[options.index(par_modele(b, options, vrai * 0.8).geometrie)] > 1
    c = avec_preuve(b, options, vrai * 0.8)
    assert c.calculs == 2 and c.geometrie == par_modele(b, options, vrai).geometrie


def test_sans_solution_on_le_dit():
    b = Besoin(ro=150, t=12, rb=230, f=1.0e8, p=5.0, s=115)
    options = b.options()
    assert par_formule(b, options) is None
    assert avec_preuve(b, options, np.full(len(options), 9.0)) is None


def test_masse_d_une_plaque_connue():
    g = Geometrie(ro=100, t=10, rb=200, e=10, w=1e-9)
    assert g.masse == pytest.approx(np.pi * (0.2**2 - 0.1**2) * 0.01 * 7900, rel=1e-6)
