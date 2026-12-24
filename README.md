<p align="center"><a href="https://abderrahmane-boulami.github.io/au-juste-besoin/"><img src="docs/hero.jpg" alt="Coupe d'un tuyau et de son flasque, colorée selon la contrainte, avec la masse et la part utilisée" width="100%"></a></p>

# Au juste besoin

**Un flasque retient un tuyau sous pression. Quelle est la pièce la plus légère qui tient ?**

**[Essaie toi-même](https://abderrahmane-boulami.github.io/au-juste-besoin/)** : la page lance le vrai calcul par éléments finis à chaque mouvement de curseur, en une dizaine de millisecondes, directement dans le navigateur.

[![tests](https://github.com/Abderrahmane-BOULAMI/au-juste-besoin/actions/workflows/tests.yml/badge.svg)](https://github.com/Abderrahmane-BOULAMI/au-juste-besoin/actions/workflows/tests.yml)

Un point fixe bloque une tuyauterie à un endroit choisi. Le flasque est l'anneau soudé au tuyau qui transmet l'effort à la structure. Une formule de plaque mince donne vite une première épaisseur. Ce projet la compare à un modèle appris, dont chaque proposition est vérifiée par un calcul.

## Résultats

300 cahiers des charges tirés au hasard : tuyaux de 120 à 520 mm de diamètre, sous pression, avec un effort axial. En moyenne, 86 pièces fabricables par cas (tôles du commerce et cordons usuels).

| | Pièces qui ne tiennent pas | Masse en trop, parmi celles qui tiennent | Pièce la plus légère trouvée | Calculs par étude |
|---|---:|---:|---:|---:|
| Formule à la main | 17 % | 17 % | 2 % | aucun |
| Modèle seul | 9 % | 0 % | 86 % | aucun |
| Modèle avec une marge à 95 % | 0,3 % | 0,5 % | 44 % | aucun |
| **Modèle, puis calcul de contrôle** | **0 %** | **0 %** | **94 %** | **1,09** |
| Référence : tout calculer | 0 % | 0 % | 100 % | 86 |

Masse en médiane. Le modèle a appris sur 50 calculs, une fois pour toutes.

**La formule est trop lourde, sauf quand elle est trop légère.** Elle dimensionne le flasque et oublie le tuyau. Dans tous les cas où sa pièce ne tient pas, c'est le tuyau qui dépasse la limite, juste à côté de la soudure. Les parois fines sont les plus exposées.

<p align="center"><img src="docs/formule.png" alt="Part utilisée des pièces choisies par la formule, selon l'épaisseur du tuyau" width="72%"></p>

**25 calculs bien posés valent mieux que 400 en vrac.** Le même algorithme, un processus gaussien, a reçu la question de trois façons. En boîte noire, avec 400 calculs, il se trompe encore de 7,6 % en médiane. Quand il n'apprend que la forme des contraintes, et que l'addition des charges, l'échelle et les critères sont calculés, il est à 1,8 % avec 25 calculs.

<p align="center"><img src="docs/apprentissage.png" alt="Erreur médiane des trois modèles selon le nombre de calculs" width="72%"></p>

**L'optimiseur va chercher les erreurs du modèle.** Avec 0,8 % d'erreur médiane, le modèle seul laisse quand même passer 9 % de pièces trop faibles : chercher la plus légère, c'est se placer exactement sur la limite. D'où le calcul de contrôle. S'il refuse la pièce, l'écart constaté corrige le modèle, et on recommence.

## Comment ça marche

```mermaid
flowchart LR
  A[Besoin<br/>tuyau, charges, place] --> B[Toutes les pièces<br/>fabricables]
  B --> C[Modèle appris<br/>trie en moins de 10 ms]
  C -- la plus légère --> D[Éléments finis<br/>vérifie]
  D -- refusée, l'écart corrige le modèle --> C
  D -- acceptée --> E[Pièce au juste besoin]
```

| Fichier | Rôle |
|---|---|
| `juste_besoin/fem.py` | éléments finis axisymétriques écrits de zéro, 5 ms par pièce, contraintes linéarisées dans l'épaisseur |
| `juste_besoin/criteres.py` | des contraintes au taux d'utilisation : membrane et flexion, primaire ou locale |
| `juste_besoin/formule.py` | la plaque annulaire de Kirchhoff, le calcul à la main |
| `juste_besoin/modele.py` | les trois façons de poser la question |
| `juste_besoin/choix.py` | la recherche de la pièce la plus légère, avec preuve |
| `web/` | le même calcul en JavaScript, comparé à la version Python par un test |

## Peut-on croire le calcul ?

| Vérification | Écart |
|---|---|
| Tuyau épais sous pression, solution exacte de Lamé | moins de 1 % |
| Effort transmis au pied du flasque, équilibre | moins de 0,1 % |
| Plaque mince, théorie de Kirchhoff | moins de 2 % |
| Maillage courant contre un maillage bien plus fin, sur 60 pièces | 0,5 % en médiane, 3,3 % au pire |
| JavaScript contre Python | moins d'un millionième |

## Utilisation

```bash
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -e ".[dev]"
pytest -q                                              # 11 tests, quelques secondes

python -m juste_besoin piece --diametre 300 --epaisseur 12 --largeur 80 --effort 750 --pression 60
python -m juste_besoin etudes                          # tous les chiffres et les figures de cette page
```

```text
Formule          tôle 45 mm, cordon 8 mm, 34.4 kg, flexion du tuyau à 114 % : NE TIENT PAS
Au juste besoin  tôle 50 mm, cordon 10 mm, 38.5 kg, flexion du tuyau à 95 % : tient
```

Les calculs de référence (25 791 pièces) sont enregistrés dans `donnees/`. Supprime les fichiers `.npz` pour tout recalculer, en deux minutes environ.

## Limites

- Ce n'est pas une justification réglementaire. Les seuils suivent l'usage général des appareils à pression, pas une application du RCC-M.
- La pièce et les charges ont une symétrie de révolution, et l'effort tire dans un seul sens. Un moment de flexion ou un support partiel demandent un calcul en trois dimensions.
- L'acier reste élastique, à température uniforme, sans fatigue ni séisme, et la soudure est supposée parfaite.
- Avec un maillage plus fin, un taux affiché à 99 % peut passer légèrement au-dessus de 100 %. Une vraie étude garderait une marge pour cela.
- Les cahiers des charges sont tirés au hasard dans des plages plausibles. Aucune donnée industrielle n'a servi.

Abderrahmane Boulami, 2026. Licence MIT.
