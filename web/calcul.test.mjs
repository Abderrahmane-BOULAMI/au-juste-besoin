// Le JavaScript de la page et le Python donnent-ils les mêmes chiffres ?
import test from "node:test"; import assert from "node:assert/strict"; import { readFileSync } from "node:fs";
import * as C from "./calcul.js";
const M = JSON.parse(readFileSync(new URL("./modele.json", import.meta.url)));
test("mêmes résultats que la version Python", () => {
  for (const c of M.controle) {
    const [ro, t, rb, f, p, s] = c.besoin, b = { ro, t, rb, f, p, s }, g = { ro, t, rb, e: c.piece[0], w: c.piece[1] };
    C.utilisations(C.resoudre(g).sections, b).forEach((u, i) => assert.ok(Math.abs(u - c.ef[i]) < 1e-6, `éléments finis ${u} ${c.ef[i]}`));
    C.predire(g, b, M).forEach((u, i) => assert.ok(Math.abs(u - c.ia[i]) < 1e-4, `modèle ${u} ${c.ia[i]}`));
    const o = C.options(b, M), k = C.parFormule(b, o); assert.deepEqual(k && [k.e, k.w], c.formule);
    const v = C.avecPreuve(b, o, o.map(g => Math.max(...C.predire(g, b, M)))); assert.deepEqual([v.g.e, v.g.w, v.calculs], [...c.piece, c.calculs]);
    assert.ok(Math.abs(C.masse(g) - c.masse) < 1e-9);
  }
  const g = { ro: 150, t: 12, rb: 230, e: 30, w: 8 }; for (let i = 0; i < 10; i++) C.resoudre(g); const t0 = performance.now(); for (let i = 0; i < 20; i++) C.resoudre(g); console.log("un calcul :", ((performance.now() - t0) / 20).toFixed(1), "ms, demi-bande", C.maillage.bande);
});
