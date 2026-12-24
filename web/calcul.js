// Le même calcul qu'en Python : éléments finis axisymétriques, critères, formule et modèle appris.
export const E = 176000, NU = 0.3, SEUILS = [1, 1.5, 1.5, 3];
export const NOMS = ["Cisaillement du flasque", "Flexion du flasque", "Membrane du tuyau", "Flexion du tuyau"];
const G = 1 / Math.sqrt(3), GAUSS = [[-G, -G], [G, -G], [G, G], [-G, G]], COINS = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
const PAROI = 3, AME = 4, CORDON = 2, VOILE = 12, TUBE = 12;

function formes(x, y) {
  const n = [], dx = [], dy = [];
  for (const [a, b] of COINS) { n.push((1 + a * x) * (1 + b * y) * (a * x + b * y - 1) / 4); dx.push(a * (1 + b * y) * (2 * a * x + b * y) / 4); dy.push(b * (1 + a * x) * (a * x + 2 * b * y) / 4); }
  n.push((1 - x * x) * (1 - y) / 2, (1 + x) * (1 - y * y) / 2, (1 - x * x) * (1 + y) / 2, (1 - x) * (1 - y * y) / 2);
  dx.push(-x * (1 - y), (1 - y * y) / 2, -x * (1 + y), -(1 - y * y) / 2); dy.push(-(1 - x * x) / 2, -(1 + x) * y, (1 - x * x) / 2, -(1 - x) * y);
  return [n, dx, dy];
}
const FORMES = GAUSS.map(g => formes(...g));
const gradue = (n, q) => { const p = Array.from({ length: n }, (_, i) => q ** i), s = p.reduce((a, b) => a + b); let c = 0; return [0, ...p.map(v => (c += v) / s)]; };

// numérotation des nœuds, commune à toutes les géométries
const top = (() => {
  const index = new Map(), ij = [], nj = 2 * (2 * TUBE + AME), j0 = 2 * TUBE, j1 = j0 + 2 * AME, ip = 2 * PAROI, ni = ip + 2 * (CORDON + VOILE);
  const nd = (i, j) => { const k = i * 1000 + j; if (!index.has(k)) { index.set(k, ij.length); ij.push([i, j]); } return index.get(k); };
  const cases = [];
  for (let j = 0; j < nj; j += 2) for (let i = 0; i < ip; i += 2) cases.push([i, j]);
  for (let i = ip; i < ni; i += 2) for (let j = j0; j < j1; j += 2) cases.push([i, j]);
  const el = cases.map(([i, j]) => [nd(i, j), nd(i + 2, j), nd(i + 2, j + 2), nd(i, j + 2), nd(i + 1, j), nd(i + 2, j + 1), nd(i + 1, j + 2), nd(i, j + 1)]);
  const at = (i, j) => index.get(i * 1000 + j), n = ij.length;
  // renumérotation de Cuthill-McKee : les nœuds voisins restent proches, la matrice est une bande étroite
  const vois = Array.from({ length: n }, () => new Set()); for (const e of el) for (const a of e) for (const b of e) if (a !== b) vois[a].add(b);
  let ordre = [at(0, 0)]; const vu = new Set(ordre);
  for (let k = 0; k < ordre.length; k++) for (const v of [...vois[ordre[k]]].sort((a, b) => vois[a].size - vois[b].size)) if (!vu.has(v)) { vu.add(v); ordre.push(v); }
  const rang = new Int32Array(n); ordre.reverse().forEach((v, k) => rang[v] = k);
  let bande = 0; for (const e of el) for (const a of e) for (const b of e) bande = Math.max(bande, 2 * Math.abs(rang[a] - rang[b]) + 1);
  const bloques = []; for (let j = j0; j <= j1; j++) bloques.push(2 * rang[at(ni, j)] + 1);
  return { at, ij, nj, j0, j1, ip, ni, el, n, rang, bande, bloques };
})();
export const maillage = top;

function coordonnees(g) {
  const L = 4 * Math.sqrt((g.ro - g.t / 2) * g.t), h = g.e / 2 + g.w, s = gradue(TUBE, 1.18), v = gradue(VOILE, 1.12);
  const z = [...s.slice().reverse().map(a => -(h + L * a)), ...Array.from({ length: AME - 1 }, (_, k) => -h + 2 * h * (k + 1) / AME), ...s.map(a => h + L * a)];
  const r = [...Array.from({ length: PAROI + 1 }, (_, k) => g.ro - g.t + g.t * k / PAROI), ...Array.from({ length: CORDON }, (_, k) => g.ro + g.w * (k + 1) / CORDON), ...v.slice(1).map(a => g.ro + g.w + (g.rb - g.ro - g.w) * a)];
  const demi = (t, k) => k % 2 ? (t[(k - 1) / 2] + t[(k + 1) / 2]) / 2 : t[k / 2];
  const x = new Float64Array(2 * top.n);
  top.ij.forEach(([i, j], k) => { const R = demi(r, i); let Z = demi(z, j); if (i > top.ip) Z *= (g.e / 2 + Math.max(0, g.ro + g.w - R)) / h; x[2 * k] = R; x[2 * k + 1] = Z; });
  return x;
}

function cinematique(x, el, [n, dx, dy]) {
  let a = 0, b = 0, c = 0, d = 0, R = 0;
  for (let k = 0; k < 8; k++) { const r = x[2 * el[k]], z = x[2 * el[k] + 1]; a += dx[k] * r; b += dx[k] * z; c += dy[k] * r; d += dy[k] * z; R += n[k] * r; }
  const det = a * d - b * c, dr = [], dz = [], nr = [];
  for (let k = 0; k < 8; k++) { dr.push((d * dx[k] - b * dy[k]) / det); dz.push((-c * dx[k] + a * dy[k]) / det); nr.push(n[k] / R); }
  return { det, R, dr, dz, nr };
}
const C0 = E / ((1 + NU) * (1 - 2 * NU)), D1 = C0 * (1 - NU), D2 = C0 * NU, D3 = E / (2 * (1 + NU));

/** Réponse à 1 N d'effort axial et à 1 MPa de pression interne. */
export function resoudre(g) {
  const x = coordonnees(g), N = 2 * top.n, B = top.bande + 1, K = new Float64Array(N * B), rang = top.rang, dofs = new Int32Array(16);
  for (const el of top.el) {
    const ke = new Float64Array(256);
    for (const f of FORMES) {
      const { det, R, dr, dz, nr } = cinematique(x, el, f), w = 2 * Math.PI * det * R;
      for (let a = 0; a < 8; a++) for (let b = 0; b < 8; b++) {
        ke[32 * a + 2 * b] += w * (dr[a] * (D1 * dr[b] + D2 * nr[b]) + nr[a] * (D2 * dr[b] + D1 * nr[b]) + dz[a] * D3 * dz[b]);
        ke[32 * a + 2 * b + 1] += w * ((dr[a] + nr[a]) * D2 * dz[b] + dz[a] * D3 * dr[b]);
        ke[32 * a + 16 + 2 * b] += w * (dz[a] * D2 * (dr[b] + nr[b]) + dr[a] * D3 * dz[b]);
        ke[32 * a + 16 + 2 * b + 1] += w * (dz[a] * D1 * dz[b] + dr[a] * D3 * dr[b]);
      }
    }
    for (let k = 0; k < 8; k++) { dofs[2 * k] = 2 * rang[el[k]]; dofs[2 * k + 1] = 2 * rang[el[k]] + 1; }
    for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) if (dofs[a] >= dofs[b]) K[dofs[a] * B + (dofs[b] - dofs[a] + B - 1)] += ke[16 * a + b];
  }
  const P = [new Float64Array(N), new Float64Array(N)], ri = g.ro - g.t, S = Math.PI * (g.ro ** 2 - ri ** 2), fond = Math.PI * ri ** 2 / S, sim = [1 / 6, 4 / 6, 1 / 6];
  for (const [j, signe, ax] of [[top.nj, 1, 1 / S], [0, -1, 0]]) for (let i = 0; i < top.ip; i += 2) {
    const id = [0, 1, 2].map(a => top.at(i + a, j)), dR = x[2 * id[2]] - x[2 * id[0]];
    id.forEach((k, a) => { const w = 2 * Math.PI * x[2 * k] * dR * sim[a]; P[0][2 * rang[k] + 1] += w * ax; P[1][2 * rang[k] + 1] += w * signe * fond; });
  }
  for (let j = 0; j < top.nj; j += 2) { const id = [0, 1, 2].map(a => top.at(0, j + a)), h = x[2 * id[2] + 1] - x[2 * id[0] + 1]; id.forEach((k, a) => P[1][2 * rang[k]] += 2 * Math.PI * ri * h * sim[a]); }
  for (const d of top.bloques) { for (let c = Math.max(0, d - B + 1); c < d; c++) K[d * B + c - d + B - 1] = 0; for (let r = d + 1; r < Math.min(N, d + B); r++) K[r * B + d - r + B - 1] = 0; K[d * B + B - 1] = 1; P[0][d] = P[1][d] = 0; }
  // Cholesky en bande
  for (let i = 0; i < N; i++) {
    const li = i * B + B - 1 - i, i0 = Math.max(0, i - B + 1);
    for (let j = i0; j <= i; j++) {
      const lj = j * B + B - 1 - j; let s = K[li + j];
      for (let k = Math.max(i0, j - B + 1); k < j; k++) s -= K[li + k] * K[lj + k];
      K[li + j] = i === j ? Math.sqrt(s) : s / K[lj + j];
    }
  }
  const U = P.map(p => {
    for (let i = 0; i < N; i++) { const l = i * B + B - 1 - i; let s = p[i]; for (let k = Math.max(0, i - B + 1); k < i; k++) s -= K[l + k] * p[k]; p[i] = s / K[l + i]; }
    for (let i = N - 1; i >= 0; i--) { const l = i * B + B - 1 - i, v = p[i] /= K[l + i]; for (let k = Math.max(0, i - B + 1); k < i; k++) p[k] -= K[l + k] * v; }
    const u = new Float64Array(N); for (let k = 0; k < top.n; k++) { u[2 * k] = p[2 * rang[k]]; u[2 * k + 1] = p[2 * rang[k] + 1]; } return u;
  });
  // contraintes aux points de Gauss : [élément][point][composante][chargement]
  const sig = top.el.map(el => FORMES.map(f => {
    const { dr, dz, nr } = cinematique(x, el, f), out = [[0, 0], [0, 0], [0, 0], [0, 0]];
    for (let c = 0; c < 2; c++) {
      let er = 0, et = 0, ez = 0, gz = 0;
      for (let k = 0; k < 8; k++) { const a = U[c][2 * el[k]], b = U[c][2 * el[k] + 1]; er += dr[k] * a; et += nr[k] * a; ez += dz[k] * b; gz += dz[k] * a + dr[k] * b; }
      out[0][c] = D1 * er + D2 * (et + ez); out[1][c] = D1 * et + D2 * (er + ez); out[2][c] = D1 * ez + D2 * (er + et); out[3][c] = D3 * gz;
    }
    return out;
  }));
  return { x, U, sig, sections: sections(x, sig) };
}

function sections(x, sig) {
  const nb = PAROI * (2 * TUBE + AME), rangee = j => sig.slice(j * PAROI, (j + 1) * PAROI), col = i => sig.slice(nb + i * AME, nb + (i + 1) * AME);
  const extr = (a, b, h1, h2, pres, loin) => {
    const d = [h1 * (1 - G) / 2, h1 * (1 + G) / 2, h1 + h2 * (1 - G) / 2], c = d.map((di, i) => d.reduce((p, dj, j) => j === i ? p : p * dj / (dj - di), 1));
    const prof = []; for (let e = 0; e < a.length; e++) for (let q = 0; q < 2; q++) prof.push([0, 1, 2, 3].map(k => [0, 1].map(l => c[0] * a[e][pres[q]][k][l] + c[1] * a[e][loin[q]][k][l] + c[2] * b[e][pres[q]][k][l])));
    return prof;
  };
  const lin = (p, sens) => {
    const n = p.length / 2, y = p.map((_, i) => (2 * (i >> 1) + 1 + (i % 2 ? G : -G)) / n - 1), y2 = y.reduce((s, v) => s + v * v, 0);
    const m = [0, 1, 2, 3].map(k => [0, 1].map(l => p.reduce((s, v) => s + v[k][l], 0) / p.length)), f = k => [0, 1].map(l => p.reduce((s, v, i) => s + v[k][l] * y[i], 0) / y2);
    return [...m, f(sens), f(1)];
  };
  const R = k => x[2 * top.at(top.ip + 2 * (CORDON + k), top.j0)], Z = j => x[2 * top.at(0, 2 * j) + 1], h = TUBE + AME;
  return [lin(extr(col(CORDON), col(CORDON + 1), R(1) - R(0), R(2) - R(1), [0, 3], [1, 2]), 0),
    lin(extr(rangee(h), rangee(h + 1), Z(h + 1) - Z(h), Z(h + 2) - Z(h + 1), [0, 1], [3, 2]), 2),
    lin(extr(rangee(TUBE - 1), rangee(TUBE - 2), Z(TUBE) - Z(TUBE - 1), Z(TUBE - 1) - Z(TUBE - 2), [3, 2], [0, 1]), 2)];
}

export const vm = (r, t, z, s) => Math.sqrt(((r - t) ** 2 + (t - z) ** 2 + (z - r) ** 2) / 2 + 3 * s * s);

export function utilisations(sec, b) {
  const v = sec.map((c, k) => {
    const [rr, tt, zz, rz, f1, f2] = c.map(q => q[0] * b.f + q[1] * b.p), a = k ? 0 : 1;
    return [vm(rr, tt, zz, rz), Math.max(...[1, -1].map(s => vm(rr + s * f1 * a, tt + s * f2, zz + s * f1 * (1 - a), rz)))];
  });
  return [v[0][0], v[0][1], Math.max(v[1][0], v[2][0]), Math.max(v[1][1], v[2][1])].map((u, i) => u / (SEUILS[i] * b.s));
}

/** Contrainte de von Mises extrapolée aux nœuds, en MPa. */
export function mises(sol, b) {
  const s = new Float64Array(4 * top.n), n = new Float64Array(top.n), q3 = Math.sqrt(3), loc = [...COINS, [0, -1], [1, 0], [0, 1], [-1, 0]];
  top.el.forEach((el, e) => el.forEach((nd, k) => {
    n[nd]++; COINS.forEach((c, g) => { const w = (1 + loc[k][0] * q3 * c[0]) * (1 + loc[k][1] * q3 * c[1]) / 4; for (let m = 0; m < 4; m++) s[4 * nd + m] += w * (sol.sig[e][g][m][0] * b.f + sol.sig[e][g][m][1] * b.p); });
  }));
  return Float32Array.from(n, (c, i) => vm(s[4 * i] / c, s[4 * i + 1] / c, s[4 * i + 2] / c, s[4 * i + 3] / c));
}

export const masse = g => (Math.PI * (g.rb ** 2 - g.ro ** 2) * g.e + 2 * 2 * Math.PI * (g.ro + g.w / 3) * g.w ** 2 / 2) * 7.9e-6;

export function utilisationFormule(b, e) {
  const a = b.ro, k = b.f / (4 * Math.PI), q = (1 - NU) * a * a / b.rb ** 2, la = Math.log(a);
  const c1 = -k * ((1 + NU) * Math.log(b.rb) + 1 + q * la) / (1 + NU + q), c2 = -(c1 + k * la) * a * a;
  const m = Math.abs(c1 * (1 + NU) - c2 * (1 - NU) / a ** 2 + k * ((1 + NU) * la + 1)), tau = b.f / (2 * Math.PI * a * e), s = 6 * m / e ** 2;
  return Math.max(vm(0, 0, 0, tau) / b.s, vm(s, NU * s, 0, tau) / (1.5 * b.s));
}

export function options(b, M) {
  const T = M.toles.filter(e => e >= 0.05 * b.ro && e <= 0.7 * b.ro); let W = M.cordons.filter(w => w >= 0.4 * b.t && w <= b.t && w <= 0.6 * (b.rb - b.ro));
  if (!W.length) W = [M.cordons.reduce((m, w) => Math.abs(w - 0.7 * b.t) < Math.abs(m - 0.7 * b.t) ? w : m)];
  return T.flatMap(e => W.map(w => ({ ro: b.ro, t: b.t, rb: b.rb, e, w })));
}

/** Le modèle appris : contraintes linéarisées en une fraction de milliseconde. */
export function predire(g, b, M) {
  const x = [Math.log(g.t / g.ro), Math.log(g.rb / g.ro - 1), Math.log(g.e / g.ro), Math.log(g.w / g.t)].map((v, i) => (v - M.mx[i]) / M.sx[i]), y = M.ym.map(() => 0);
  M.x.forEach((xi, i) => { let d = 0; for (let k = 0; k < 4; k++) d += ((x[k] - xi[k]) / M.l[k]) ** 2; const w = M.c * Math.exp(-d / 2); for (let k = 0; k < y.length; k++) y[k] += w * M.a[i][k]; });
  const tout = M.fond.slice(); M.utiles.forEach((u, k) => tout[u] = y[k] * M.ys[k] + M.ym[k]);
  const tp = 2 * Math.PI, ech = (c, m, l) => l ? (c ? g.ro / g.t : 1) : c ? 1 / (tp * g.ro * g.t) : m < 4 ? 1 / (tp * g.ro * g.e) : 1 / (tp * g.e ** 2);
  return utilisations([0, 1, 2].map(c => [0, 1, 2, 3, 4, 5].map(m => [0, 1].map(l => tout[c * 12 + m * 2 + l] * ech(c, m, l)))), b);
}

export function parFormule(b, opts) {
  const w = opts.reduce((m, g) => Math.abs(g.w - 0.7 * b.t) < Math.abs(m - 0.7 * b.t) ? g.w : m, opts[0].w);
  return opts.filter(g => g.w === w).find(g => utilisationFormule(b, g.e) <= 1) || null;
}

/** Le modèle propose, le calcul vérifie, l'écart corrige le modèle. */
export function avecPreuve(b, opts, pred) {
  const ordre = opts.map((_, i) => i).sort((i, j) => masse(opts[i]) - masse(opts[j])), non = new Set(); let corr = 1;
  for (let n = 1; n <= opts.length; n++) {
    const i = ordre.find(i => !non.has(i) && pred[i] * corr <= 1); if (i === undefined) return null;
    const u = Math.max(...utilisations(resoudre(opts[i]).sections, b)); if (u <= 1) return { g: opts[i], calculs: n };
    non.add(i); corr = Math.max(corr, u / pred[i]);
  }
  return null;
}
