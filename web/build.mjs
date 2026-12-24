// Une seule page autonome : calcul, modèle appris, affichage 3D et résultats dans un seul fichier.
import { build } from "esbuild"; import { readFileSync as rd, writeFileSync } from "node:fs";
const js = (await build({ entryPoints: ["main.js"], bundle: true, minify: true, format: "esm", target: "es2022", write: false, logLevel: "error" })).outputFiles[0].text.replaceAll("</script", "<\\/script");
const face = (nom, dir, w) => `@font-face{font-family:"${nom}";font-weight:${w};src:url(data:font/woff2;base64,${rd(`node_modules/@fontsource/${dir}/files/${dir}-latin-${w}-normal.woff2`).toString("base64")}) format("woff2")}`;
const res = JSON.parse(rd("../donnees/resultats.json", "utf8"));
const put = { FONTS: [face("Archivo", "archivo", 400), face("Archivo", "archivo", 600), face("Archivo Narrow", "archivo-narrow", 700)].join("\n"), DATA: JSON.stringify({ ...JSON.parse(rd("modele.json", "utf8")), controle: undefined, res }).replaceAll("</", "<\\/"), JS: js };
writeFileSync("../docs/index.html", rd("index.src.html", "utf8").replace(/__([A-Z]+)__/g, (_, k) => put[k])); console.log("docs/index.html");
