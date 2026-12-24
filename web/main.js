import * as T from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import * as C from "./calcul.js";

const M = JSON.parse(document.getElementById("data").textContent), $ = id => document.getElementById(id);
const fr = (v, d = 0) => v.toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d });
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;

/* état : le besoin, puis la pièce */
const etat = { diam: 300, t: 12, larg: 80, f: 1000, p: 60, s: 115, e: 45, w: 8 };
const besoin = () => ({ ro: etat.diam / 2, t: etat.t, rb: etat.diam / 2 + etat.larg, f: etat.f * 1000, p: etat.p / 10, s: etat.s });
const piece = b => ({ ro: b.ro, t: b.t, rb: b.rb, e: etat.e, w: etat.w });

/* scène */
const toile = document.querySelector("#scene canvas"), rendu = new T.WebGLRenderer({ canvas: toile, antialias: true, alpha: true, preserveDrawingBuffer: true });
rendu.setPixelRatio(Math.min(devicePixelRatio, 2)); rendu.toneMapping = T.NeutralToneMapping; rendu.shadowMap.enabled = true; rendu.shadowMap.type = T.PCFSoftShadowMap;
const scene = new T.Scene(), cam = new T.PerspectiveCamera(30, 1, 0.1, 100); cam.position.set(3.3, 2.5, 6.0);
scene.environment = new T.PMREMGenerator(rendu).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.75;
const soleil = new T.DirectionalLight(0xffffff, 1.7); soleil.position.set(3, 6, 4); soleil.castShadow = true; soleil.shadow.mapSize.set(2048, 2048); soleil.shadow.radius = 6; soleil.shadow.normalBias = 0.02;
Object.assign(soleil.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4 }); scene.add(soleil);
const ctl = new OrbitControls(cam, toile); Object.assign(ctl, { enableDamping: true, enablePan: false, enableZoom: false, minPolarAngle: 0.45, maxPolarAngle: 1.9 });

// métal froid, puis de plus en plus chaud à mesure qu'on approche de la limite
const PAL = [[0, "#8fa3ad"], [0.22, "#b9c6ca"], [0.45, "#ecdfa9"], [0.7, "#f2b43c"], [1, "#e2622a"], [1.4, "#a81f2d"], [2, "#4a0f2b"]].map(([v, c]) => [v, new T.Color(c)]);
const teinte = (v, c) => { let k = 1; while (k < PAL.length - 1 && v > PAL[k][0]) k++; const [a, ca] = PAL[k - 1], [b, cb] = PAL[k]; return c.lerpColors(ca, cb, Math.min(1, Math.max(0, (v - a) / (b - a)))); };
document.querySelector("#echelle i").style.background = `linear-gradient(90deg,${PAL.map(([v, c]) => `#${c.getHexString()} ${v * 50}%`).join(",")})`;

const top = C.maillage, NA = 112, A0 = 0.56 * Math.PI, A1 = 2.03 * Math.PI;
const contour = (() => { const l = [], { ip, ni, nj, j0, j1 } = top;
  for (let i = 0; i <= ip; i++) l.push([i, 0]); for (let j = 1; j <= j0; j++) l.push([ip, j]); for (let i = ip + 1; i <= ni; i++) l.push([i, j0]); for (let j = j0 + 1; j <= j1; j++) l.push([ni, j]);
  for (let i = ni - 1; i >= ip; i--) l.push([i, j1]); for (let j = j1 + 1; j <= nj; j++) l.push([ip, j]); for (let i = ip - 1; i >= 0; i--) l.push([i, nj]); for (let j = nj - 1; j >= 0; j--) l.push([0, j]);
  return l.map(([i, j]) => top.at(i, j)); })();
const NS = contour.length - 1, mat = new T.MeshStandardMaterial({ vertexColors: true, metalness: 0.12, roughness: 0.38 }), matCoupe = new T.MeshStandardMaterial({ vertexColors: true, metalness: 0, roughness: 0.85, side: T.DoubleSide });
const attr = (g, n) => { for (const k of ["position", "normal", "color"]) g.setAttribute(k, new T.BufferAttribute(new Float32Array(3 * n), 3).setUsage(T.DynamicDrawUsage)); return g; };
// chaque segment du contour a ses propres sommets, pour que les arêtes restent vives
const peau = attr(new T.BufferGeometry(), NS * 2 * (NA + 1)), ip = []; for (let s = 0; s < NS; s++) for (let a = 0; a < NA; a++) { const k = (s * (NA + 1) + a) * 2; ip.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } peau.setIndex(ip);
const coupe = attr(new T.BufferGeometry(), top.n * 2), ic = []; for (const [a, b, c, d, e, f, g, h] of top.el) for (const o of [0, top.n]) for (const [i, j, k] of [[a, e, h], [e, b, f], [f, c, g], [g, d, h], [e, f, h], [f, g, h]]) ic.push(i + o, j + o, k + o); coupe.setIndex(ic);
const objet = new T.Group(); for (const [g, m] of [[peau, mat], [coupe, matCoupe]]) { const o = new T.Mesh(g, m); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; objet.add(o); }
const trait = new T.LineSegments(new T.BufferGeometry().setAttribute("position", new T.BufferAttribute(new Float32Array(12 * NS), 3)), new T.LineBasicMaterial({ color: 0x13232c })); trait.frustumCulled = false; objet.add(trait); scene.add(objet);
// la structure qui porte le flasque : un anneau sous son bord
const appui = new T.Mesh(new T.BufferGeometry(), new T.MeshStandardMaterial({ color: 0x33454f, roughness: 0.8, metalness: 0.1, side: T.DoubleSide })); appui.receiveShadow = appui.castShadow = true; scene.add(appui);
const bouts = new T.Mesh(new T.BufferGeometry(), new T.MeshStandardMaterial({ color: 0x4a606c, roughness: 0.9, side: T.DoubleSide })); scene.add(bouts);
const fleche = new T.Group(), mf = new T.MeshStandardMaterial({ color: 0xc8321e, roughness: 0.5 }); { const c = new T.Mesh(new T.CylinderGeometry(0.035, 0.035, 0.42, 24), mf), p = new T.Mesh(new T.ConeGeometry(0.1, 0.22, 32), mf); c.position.y = 0.21; p.position.y = 0.53; fleche.add(c, p); } scene.add(fleche);

let sol = null, tension = null, lim = 115, ech = 1, ampli = 0;
function dessiner(k) { // k : part de la déformée affichée, de 0 à 1
  if (!sol) return; const b = sol.b, P = new Float32Array(2 * top.n), c = new T.Color(), cols = new Float32Array(3 * top.n);
  for (let i = 0; i < top.n; i++) { for (let q = 0; q < 2; q++) P[2 * i + q] = ech * (sol.x[2 * i + q] + k * ampli * (sol.U[0][2 * i + q] * b.f + sol.U[1][2 * i + q] * b.p)); teinte(tension[i] / lim, c); cols.set([c.r, c.g, c.b], 3 * i); }
  const pos = peau.attributes.position.array, nor = peau.attributes.normal.array, col = peau.attributes.color.array; let v = 0;
  for (let s = 0; s < NS; s++) {
    const i = contour[s], j = contour[s + 1], dr = P[2 * j] - P[2 * i], dz = P[2 * j + 1] - P[2 * i + 1], l = Math.hypot(dr, dz) || 1, nr = dz / l, nz = -dr / l;
    for (let a = 0; a <= NA; a++) { const an = A0 + (A1 - A0) * a / NA, ca = Math.cos(an), sa = Math.sin(an); for (const n of [i, j]) { pos[v] = P[2 * n] * ca; pos[v + 1] = P[2 * n + 1]; pos[v + 2] = P[2 * n] * sa; nor[v] = nr * ca; nor[v + 1] = nz; nor[v + 2] = nr * sa; col[v] = cols[3 * n]; col[v + 1] = cols[3 * n + 1]; col[v + 2] = cols[3 * n + 2]; v += 3; } }
  }
  const p2 = coupe.attributes.position.array, n2 = coupe.attributes.normal.array, c2 = coupe.attributes.color.array, li = trait.geometry.attributes.position.array;
  [A0, A1].forEach((an, f) => { const ca = Math.cos(an), sa = Math.sin(an), sg = f ? 1 : -1;
    for (let i = 0; i < top.n; i++) { const q = 3 * (i + f * top.n); p2[q] = P[2 * i] * ca; p2[q + 1] = P[2 * i + 1]; p2[q + 2] = P[2 * i] * sa; n2[q] = -sa * sg; n2[q + 1] = 0; n2[q + 2] = ca * sg; c2.set(cols.subarray(3 * i, 3 * i + 3), q); }
    for (let s = 0; s < NS; s++) [contour[s], contour[s + 1]].forEach((n, m) => { const q = 6 * (s + f * NS) + 3 * m, d = 0.003 * sg; li[q] = P[2 * n] * ca - sa * d; li[q + 1] = P[2 * n + 1]; li[q + 2] = P[2 * n] * sa + ca * d; }); });
  for (const g of [peau, coupe]) for (const q of Object.values(g.attributes)) q.needsUpdate = true; trait.geometry.attributes.position.needsUpdate = true;
  fleche.position.y = P[2 * top.at(0, top.nj) + 1] + 0.06;
}

/* panneau */
const champs = {
  besoin: [["diam", "Diamètre du tuyau", 120, 520, 5, "mm"], ["t", "Épaisseur du tuyau", 4, 34, 0.5, "mm"], ["larg", "Largeur du flasque", 20, 200, 2, "mm"], ["f", "Effort le long du tuyau", 50, 4000, 10, "kN"], ["p", "Pression", 5, 250, 1, "bar"], ["s", "Contrainte admissible", 95, 140, 1, "MPa"]],
  piece: [["e", "Tôle", 0, M.toles.length - 1, 1, "mm"], ["w", "Cordon de soudure", 0, M.cordons.length - 1, 1, "mm"]],
};
const liste = { e: M.toles, w: M.cordons }, curs = {};
for (const [zone, l] of Object.entries(champs)) for (const [k, nom, a, b, pas] of l) { const lab = document.createElement("label"); lab.innerHTML = `${nom}<output></output><input type="range" min="${a}" max="${b}" step="${pas}">`; $(zone).append(lab); curs[k] = lab; lab.lastChild.oninput = ev => { const v = +ev.target.value; etat[k] = liste[k] ? liste[k][v] : v; $("verdict").textContent = ""; maj(zone === "besoin"); }; }
$("jauges").innerHTML = C.NOMS.map(n => `<div class="jauge"><span>${n}</span><b></b><div><i></i></div></div>`).join("");

let opts = [], pred = [];
function bornes() { // on garde un problème qui a un sens : proportions couvertes par l'apprentissage
  const ro = etat.diam / 2, q = (v, a, b) => Math.min(b, Math.max(a, v)); etat.t = q(etat.t, Math.ceil(0.045 * ro * 2) / 2, Math.floor(0.155 * ro * 2) / 2); etat.larg = q(etat.larg, Math.ceil(0.22 * ro), Math.floor(0.84 * ro));
  const S = Math.PI * (ro ** 2 - (ro - etat.t) ** 2) * etat.s; etat.f = q(etat.f, 50, Math.round(0.6 * S / 1e4) * 10); etat.p = q(etat.p, 5, Math.floor(8 * etat.s * etat.t / (ro - etat.t / 2)));
}
function proche() { const E = [...new Set(opts.map(g => g.e))], W = [...new Set(opts.map(g => g.w))], m = (l, v) => l.reduce((a, x) => Math.abs(x - v) < Math.abs(a - v) ? x : a); etat.e = m(E, etat.e); etat.w = m(W, etat.w); }
function maj(nouveau) {
  bornes(); const b = besoin();
  if (nouveau || !opts.length) { opts = C.options(b, M); pred = opts.map(g => Math.max(...C.predire(g, b, M))); }
  proche(); const g = piece(b); if (nouveau || !$("carte").children.length) carte();
  sol = { ...C.resoudre(g), b }; tension = C.mises(sol, b); lim = b.s; const u = C.utilisations(sol.sections, b), k = u.indexOf(Math.max(...u));
  ech = 1.42 / Math.max(b.rb, 0.62 * (b.ro + 4 * Math.sqrt(b.ro * b.t) + 40)); let dm = 0; for (let i = 0; i < 2 * top.n; i++) dm = Math.max(dm, Math.abs(sol.U[0][i] * b.f + sol.U[1][i] * b.p)); ampli = 0.085 / (ech * dm);
  const y = (g.e / 2) * ech + 0.004, r1 = b.rb * ech, prof = [[r1 - 0.04, y], [r1 - 0.04, y + 0.2], [r1 + 0.16, y + 0.2], [r1 + 0.16, -y - 0.1], [r1 + 0.02, -y - 0.1], [r1 + 0.02, y], [r1 - 0.04, y]].map(p => new T.Vector2(...p));
  appui.geometry.dispose(); appui.geometry = new T.LatheGeometry(prof, 140, Math.PI / 2 - A1, A1 - A0).toNonIndexed(); appui.geometry.computeVertexNormals();
  const tri = T.ShapeUtils.triangulateShape(prof.slice(0, -1), []), q3 = [A0, A1].flatMap(a => tri.flat().flatMap(i => [prof[i].x * Math.cos(a), prof[i].y, prof[i].x * Math.sin(a)]));
  bouts.geometry.dispose(); bouts.geometry = new T.BufferGeometry().setAttribute("position", new T.Float32BufferAttribute(q3, 3)); bouts.geometry.computeVertexNormals();
  for (const [z, l] of Object.entries(champs)) for (const [q, , , , pas, un] of l) { const lab = curs[q]; lab.lastChild.value = liste[q] ? liste[q].indexOf(etat[q]) : etat[q]; lab.children[0].textContent = `${fr(etat[q], pas === 0.5 && etat[q] % 1 ? 1 : 0)} ${un}`; }
  $("m").innerHTML = `${fr(C.masse(g), 1)}<small>kg</small>`; $("u").innerHTML = `${fr(100 * u[k])}<small>%</small>`; $("u").style.color = u[k] > 1 ? "var(--rouge)" : "var(--vert)"; $("qui").textContent = `${C.NOMS[k]}, part utilisée`;
  [...$("jauges").children].forEach((d, i) => { const n = d.children[1]; n.textContent = `${fr(100 * u[i])} %`; n.className = u[i] > 1 ? "non" : ""; d.querySelector("i").style.width = `${Math.min(100, u[i] / 1.5 * 100)}%`; });
  [...$("carte").querySelectorAll("button")].forEach(x => { const ici = +x.dataset.e === g.e && +x.dataset.w === g.w; x.classList.toggle("ici", ici); });
  return Math.max(...u);
}
function carte() {
  const E = [...new Set(opts.map(g => g.e))], W = [...new Set(opts.map(g => g.w))]; $("titrecarte").textContent = `${opts.length} pièces fabricables`;
  const c = $("carte"); c.style.gridTemplateColumns = `26px repeat(${E.length},1fr)`; c.innerHTML = "";
  for (const w of W) { c.insertAdjacentHTML("beforeend", `<span>${w}</span>`); for (const e of E) { const i = opts.findIndex(g => g.e === e && g.w === w), b = document.createElement("button"), u = pred[i]; b.dataset.e = e; b.dataset.w = w; b.title = `Tôle ${e} mm, cordon ${w} mm : ${fr(C.masse(opts[i]), 1)} kg, ${fr(100 * u)} % utilisés`; b.setAttribute("aria-label", b.title); b.style.background = u <= 1 ? `rgba(11,117,101,${0.25 + 0.75 * u ** 2})` : `rgba(200,50,30,${Math.min(0.75, 0.16 + 0.22 * (u - 1))})`; b.onclick = () => { etat.e = e; etat.w = w; $("verdict").textContent = ""; maj(); }; c.append(b); } }
  c.insertAdjacentHTML("beforeend", `<span></span>${E.map((e, i) => `<span style="text-align:center">${i % Math.ceil(E.length / 7) ? "" : e}</span>`).join("")}`);
}
const main = () => { const b = besoin(), g = C.parFormule(b, opts); if (!g) return void ($("verdict").textContent = "Aucune tôle disponible ne passe la formule."); etat.e = g.e; etat.w = g.w; const u = maj(); $("verdict").textContent = u > 1 ? `La formule choisit une tôle de ${g.e} mm. Le calcul la refuse, à cause de ce critère : ${C.NOMS[C.utilisations(sol.sections, b).indexOf(u)].toLowerCase()}.` : `La formule choisit une tôle de ${g.e} mm. Elle tient, avec ${fr(100 * (1 - u))} % de réserve.`; };
const ia = () => { const b = besoin(), t0 = performance.now(), r = C.avecPreuve(b, opts, pred), ms = performance.now() - t0; if (!r) return void ($("verdict").textContent = "Aucune pièce disponible ne tient. Il faut plus de place, ou un tuyau plus épais."); const h = C.parFormule(b, opts), uh = h && Math.max(...C.utilisations(C.resoudre(h).sections, b)); etat.e = r.g.e; etat.w = r.g.w; maj(); const d = h && C.masse(h) / C.masse(r.g) - 1;
  $("verdict").textContent = `Le modèle a trié ${opts.length} pièces, puis ${r.calculs > 1 ? `${r.calculs} calculs ont` : "un calcul a"} vérifié la meilleure, en ${fr(ms)} ms.` + (!h ? "" : uh > 1 ? " La formule, elle, donnait une pièce qui ne tient pas." : d > 0.005 ? ` La formule donnait ${fr(100 * d)} % de masse en plus.` : " La formule tombe ici sur la même masse."); };
$("main").onclick = main; $("ia").onclick = ia;

/* résultats mesurés */
const R = M.res.concours, pc = (v, d = 0) => `${fr(100 * v, d)} %`; $("r1").textContent = pc(R.formule.surmasse_conformes); $("r2").textContent = pc(R.formule.non_conformes);
$("tab").innerHTML = [["Formule à la main", R.formule, "aucun"], ["Modèle seul", R["50"].seul, "aucun"], ["Modèle avec une marge à 95 %", R["50"].marge95, "aucun"], ["Modèle puis calcul de contrôle", R["50"].preuve, fr(R["50"].preuve.calculs_moyens, 2)], ["Référence : tout calculer", { non_conformes: 0, surmasse_conformes: 0, optimum_exact: 1 }, fr(R.options_moyennes)]]
  .map(([n, r, c], i) => `<tr${i === 3 ? ' class="nous"' : ""}><td>${n}</td><td>${pc(r.non_conformes, r.non_conformes && r.non_conformes < 0.01 ? 1 : 0)}</td><td>${pc(r.surmasse_conformes, r.surmasse_conformes && r.surmasse_conformes < 0.01 ? 1 : 0)}</td><td>${pc(r.optimum_exact)}</td><td>${c}</td></tr>`).join("");

function taille() { const r = toile.parentElement.getBoundingClientRect(); rendu.setSize(r.width, r.height, false); cam.aspect = r.width / r.height; cam.fov = r.width < 620 ? 60 : cam.aspect < 1.15 ? 40 : 31; const dx = r.width > 700 ? -0.055 * r.width : 0, dy = r.width > 700 ? -0.045 * r.height : -0.03 * r.height; cam.setViewOffset(r.width, r.height, dx, dy, r.width, r.height); cam.updateProjectionMatrix(); }
addEventListener("resize", taille); taille(); ctl.target.set(0, -0.12, 0);
maj(true); ia();
const t0 = performance.now(); (function image(t) { requestAnimationFrame(image); if (document.hidden || toile.getBoundingClientRect().bottom < 0) return; const k = calme ? 1 : (1 - Math.cos((t - t0) / 900)) / 2; dessiner(k); fleche.scale.setScalar(0.75 + 0.35 * Math.sqrt(etat.f / 4000) + 0.05 * k); ctl.update(); rendu.render(scene, cam); })(t0);
window.__jb = { etat, maj, cam, ctl, ia, main };
