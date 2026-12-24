"""Toutes les mesures du projet, écrites dans donnees/resultats.json."""
from __future__ import annotations

import json
from itertools import pairwise
from pathlib import Path

import numpy as np

from .base import Besoin, besoins, calculer, geometrie, plan
from .choix import avec_preuve, par_formule, par_modele
from .criteres import NOMS, utilisation, utilisations
from .modele import BoiteNoire, PhysiqueDabord, SansDimension

DOSSIER = Path(__file__).resolve().parent.parent / "donnees"
TAILLES = (25, 50, 100, 200, 400)
N_ESSAI, N_BESOINS = 400, 300


def _cache(nom, produire):
    f = DOSSIER / f"{nom}.npz"
    if f.exists():
        return dict(np.load(f))
    r = produire()
    DOSSIER.mkdir(exist_ok=True)
    np.savez_compressed(f, **r)
    return r


def charges(n, geos, graine):
    """Des charges réalistes pour des géométries données, même loi que les cahiers des charges."""
    rng = np.random.default_rng(graine)
    s = rng.uniform(95, 140, n)
    p = np.array([a * si * g.t / (g.ro - g.t / 2) for a, si, g in zip(rng.uniform(0.2, 0.75, n), s, geos)])
    f = np.array([a * si * np.pi * (g.ro**2 - g.ri**2) for a, si, g in zip(rng.uniform(0.1, 0.55, n), s, geos)])
    return f, p, s


def experiences(n, graine):
    """Un plan d'expériences calculé : géométries à l'échelle réelle et contraintes sous charges unitaires."""
    rayons = np.random.default_rng(graine + 1).uniform(60, 260, n)
    geos = [geometrie(x, r) for x, r in zip(plan(n, graine), rayons)]
    s = _cache(f"plan_{n}_{graine}", lambda: {"sections": calculer(geos).astype(np.float32)})["sections"].astype(float)
    return geos, s


def verite(liste: list[Besoin]):
    """Le calcul par éléments finis de toutes les options de tous les cahiers des charges : la référence, trop chère en pratique."""
    options = [b.options() for b in liste]
    plat = [g for o in options for g in o]
    s = _cache(f"verite_{len(liste)}", lambda: {"sections": calculer(plat).astype(np.float32)})["sections"].astype(float)
    bornes = np.cumsum([0] + [len(o) for o in options])
    return options, [s[a:b] for a, b in pairwise(bornes)]


def predire(modele, besoin, options):
    n = np.ones(len(options))
    return modele.predire(options, besoin.f * n, besoin.p * n, besoin.s * n)


def apprentissage():
    essai, vrai = experiences(N_ESSAI, 7)
    f, p, s = charges(N_ESSAI, essai, 8)
    u = utilisation(vrai, f, p, s)
    sortie, modeles = {}, {}
    geos, sections = experiences(max(TAILLES), 1)
    connues = charges(max(TAILLES), geos, 2)
    for classe in (BoiteNoire, SansDimension, PhysiqueDabord):
        sortie[classe.nom] = {}
        for n in TAILLES:
            m = classe().apprendre(geos[:n], sections[:n], *(c[:n] for c in connues))
            ecart = np.abs(m.predire(essai, f, p, s) / u - 1)
            sortie[classe.nom][n] = {"mediane": float(np.median(ecart)), "p95": float(np.quantile(ecart, 0.95))}
            modeles[classe.nom, n] = m
    return sortie, modeles


def concours(modeles):
    liste = besoins(N_BESOINS, 3)
    options, sections = verite(liste)
    us = [utilisation(s, b.f, b.p, b.s) for b, s in zip(liste, sections)]
    optimum = [min((g.masse, i) for i, g in enumerate(o) if u[i] <= 1) if (u <= 1).any() else None for o, u in zip(options, us)]
    gardes = [k for k, m in enumerate(optimum) if m]
    cal, vrai = experiences(N_ESSAI, 7)
    f, p, s = charges(N_ESSAI, cal, 8)
    ucal = utilisation(vrai, f, p, s)

    def bilan(choisir):
        surmasse, taux, calculs, rates = [], [], [], 0
        for k in gardes:
            c = choisir(k)
            if c is None:
                rates += 1
                continue
            i = options[k].index(c.geometrie)
            taux.append(us[k][i])
            surmasse.append(c.geometrie.masse / optimum[k][0] - 1)
            calculs.append(c.calculs)
        surmasse, taux = np.array(surmasse), np.array(taux)
        return {"cas": len(taux), "sans_solution": rates, "non_conformes": float((taux > 1).mean()), "pire_taux": float(taux.max()),
                "surmasse_mediane": float(np.median(surmasse)), "surmasse_conformes": float(np.median(surmasse[taux <= 1])),
                "surmasse_p95": float(np.quantile(surmasse, 0.95)), "optimum_exact": float((np.abs(surmasse) < 1e-9).mean()),
                "calculs_moyens": float(np.mean(calculs)), "calculs_max": int(max(calculs))}, taux, surmasse

    res = {"besoins": N_BESOINS, "avec_solution": len(gardes), "options_moyennes": float(np.mean([len(options[k]) for k in gardes])),
           "calculs_reference": int(sum(len(o) for o in options))}
    points = {}
    res["formule"], *points["formule"] = bilan(lambda k: par_formule(liste[k], options[k]))
    for n in TAILLES:
        m = modeles["physique d'abord", n]
        pred = [predire(m, liste[k], options[k]) for k in range(len(liste))]
        marge = float(np.quantile(ucal / m.predire(cal, f, p, s), 0.95))
        r = {"marge": marge}
        r["seul"], *points[f"seul_{n}"] = bilan(lambda k, pred=pred: par_modele(liste[k], options[k], pred[k]))
        r["marge95"], *points[f"marge_{n}"] = bilan(lambda k, pred=pred, marge=marge: par_modele(liste[k], options[k], pred[k], marge))
        r["preuve"], *points[f"preuve_{n}"] = bilan(
            lambda k, pred=pred: avec_preuve(liste[k], options[k], pred[k], lambda g: us[k][options[k].index(g)]))
        res[str(n)] = r
    qui = [int(np.argmax(utilisations(sections[k], liste[k].f, liste[k].p, liste[k].s)[optimum[k][1]])) for k in gardes]
    res["critere_dimensionnant"] = {NOMS[i]: qui.count(i) for i in range(4)}
    epais = np.array([(liste[k].rb - liste[k].ro) / liste[k].ro for k in gardes]), np.array([liste[k].t / liste[k].ro for k in gardes])
    points["carte"] = [*epais, np.array(qui), points["formule"][0]]
    return res, points


def tout():
    courbes, modeles = apprentissage()
    res, points = concours(modeles)
    sortie = {"apprentissage": courbes, "concours": res}
    (DOSSIER / "resultats.json").write_text(json.dumps(sortie, indent=1, ensure_ascii=False), encoding="utf-8")
    return sortie, modeles, points
