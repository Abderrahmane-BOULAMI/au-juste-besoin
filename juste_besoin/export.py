"""Prépare la page web : le modèle appris, et des valeurs de contrôle pour vérifier que le JavaScript calcule pareil."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .base import CORDONS, TOLES, besoins
from .choix import avec_preuve, par_formule
from .criteres import utilisations
from .etudes import experiences, predire
from .fem import resoudre
from .modele import PhysiqueDabord


def exporter(chemin: Path, n=100):
    geos, sections = experiences(400, 1)
    m = PhysiqueDabord().apprendre(geos[:n], sections[:n])
    gp = m.gp
    noyau = gp.kernel_.k1
    x = gp.X_train_
    controle = []
    for b in besoins(6, 2027):
        options = b.options()
        c, f = avec_preuve(b, options, predire(m, b, options)), par_formule(b, options)
        g = c.geometrie
        controle.append({"besoin": [b.ro, b.t, b.rb, b.f, b.p, b.s], "piece": [g.e, g.w], "masse": g.masse, "calculs": c.calculs,
                         "ef": utilisations(resoudre(g), b.f, b.p, b.s).tolist(), "ia": m.detail([g], b.f, b.p, b.s)[0].tolist(),
                         "formule": [f.geometrie.e, f.geometrie.w] if f else None})
    donnees = {"toles": TOLES.tolist(), "cordons": CORDONS.tolist(), "mx": m.mx.tolist(), "sx": m.sx.tolist(), "fond": m.fond.tolist(),
               "utiles": np.flatnonzero(m.utiles).tolist(), "c": noyau.k1.constant_value, "l": noyau.k2.length_scale.tolist(),
               "x": np.round(x, 9).tolist(), "a": [[float(f"{v:.10g}") for v in ligne] for ligne in gp.alpha_],
               "ym": gp._y_train_mean.tolist(), "ys": gp._y_train_std.tolist(), "controle": controle}
    chemin.write_text(json.dumps(donnees, separators=(",", ":")))
    return donnees
