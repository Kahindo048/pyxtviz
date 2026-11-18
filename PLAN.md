# Plan de conception : `pyxtviz`

Paquet Python de **visualisation de données de panel**, compagnon de `pyxtpanel` (la fondation de gestion, de description et de tests de panel, publiée sur PyPI : version 0.0.1 le 18/11/2026). Objectif : couvrir la visualisation des panels de bout en bout, **de 50 à 100 graphiques utiles** (86 prévus, voir [CATALOGUE.md](CATALOGUE.md)), chacun **en une ligne** pour un résultat abouti (à la manière de `pairplot` de seaborn), avec **toutes les options importantes réglables** et **le contrôle total** du graphique obtenu (l'utilisateur reçoit des objets matplotlib). `pyxtviz` ne contient ni estimation de modèle, ni gestion de données : il lit un panel déclaré par `pyxtpanel` et dessine.

Blocs A à L → points 1, 2, 3… → sous-points 1.1, 1.2… Une référence peut viser un bloc (**D**), un point (**D.2**) ou un sous-point (**D.2.1**). L'historique de la décision (pourquoi un paquet séparé) est dans [CONTEXTE.md](CONTEXTE.md) ; la **structure, les règles de dépendance et de codage** sont dans [ARCHITECTURE.md](ARCHITECTURE.md) ; ce que `pyxtviz` attend de `pyxtpanel` est dans [docs/CONTRAT_PYXTPANEL.md](docs/CONTRAT_PYXTPANEL.md).

**Quatre contraintes non négociables**
* **Une ligne pour un graphique abouti** : `pyxtviz.pairplot(panel, ["gdp", "invest"])` doit donner un graphique lisible, avec des valeurs par défaut intelligentes (choix des variables, échantillon d'unités, légendes, langue). Tout se règle ensuite par options, avec le même vocabulaire d'un graphique à l'autre.
* **Contrôle total pour l'utilisateur** : chaque fonction renvoie des objets matplotlib (`Axes` ou `Figure`) et accepte `ax=` pour dessiner dans les axes de l'utilisateur. Aucune option cachée, aucun état global modifié.
* **Exactitude des données tracées** : chaque graphique a une fonction de calcul pure et testée (`pyxtviz.data.<nom>`), comparée à `pyxtpanel`, à pandas ou à Stata quand un équivalent existe ; le dessin est vérifié par la structure (éléments tracés, étiquettes, limites), jamais par comparaison de pixels.
* **La fondation reste légère** : `pyxtpanel` n'importe jamais matplotlib ; `pyxtviz` s'appuie sur l'API **publique** de `pyxtpanel` seulement (bloc B). `import pyxtviz` reste rapide.

<!-- AVANCEMENT:DEBUT -->
## Avancement

Calculé à partir des cases cochées (`python -m tools.avancement --write`). « En attente » : sous-points non faits qui attendent un élément extérieur (étiquette `attend :`).

| Bloc | Fait | Total | Avancement | En attente |
|---|---:|---:|---|---:|
| A. Gouvernance, dépôt et outils | 5 | 10 | `█████░░░░░` 50 % | 4 |
| B. Prérequis dans `pyxtpanel` | 1 | 7 | `█░░░░░░░░░` 14 % | 0 |
| C. Noyau de `pyxtviz` | 1 | 18 | `█░░░░░░░░░` 6 % | 0 |
| D. Migration des figures existantes depuis `pyxtpanel` | 1 | 5 | `██░░░░░░░░` 20 % | 0 |
| E. Structure et qualité des données | 0 | 8 | `░░░░░░░░░░` 0 % | 0 |
| F. Distributions et variation | 0 | 11 | `░░░░░░░░░░` 0 % | 0 |
| G. Relations entre variables | 0 | 13 | `░░░░░░░░░░` 0 % | 0 |
| H. Dynamique dans le temps | 0 | 12 | `░░░░░░░░░░` 0 % | 0 |
| I. Hétérogénéité entre unités | 0 | 12 | `░░░░░░░░░░` 0 % | 0 |
| J. Événements et traitement | 0 | 10 | `░░░░░░░░░░` 0 % | 0 |
| K. Diagnostics et tests | 0 | 12 | `░░░░░░░░░░` 0 % | 0 |
| L. Validation, documentation et publication | 0 | 14 | `░░░░░░░░░░` 0 % | 1 |
| **Ensemble du plan** | **8** | **132** | `█░░░░░░░░░` **6 %** | **5** |
| Hors attentes extérieures | 8 | 127 | `█░░░░░░░░░` 6 % | — |

<!-- AVANCEMENT:FIN -->

## Décisions prises et propositions

| Sujet | Décision | Statut |
|---|---|---|
| Un paquet séparé | `pyxtviz` est distinct de `pyxtpanel` : la fondation reste légère, validée, à versions rares ; la visualisation évolue vite et pèse lourd (matplotlib, tests visuels, galerie) | **Décidé** par l'utilisateur le 18/11/2026 |
| Nom | `pyxtviz` (libre sur PyPI le 18/11/2026) ; dossier créé par l'utilisateur sur le Bureau | **Décidé** |
| Branches | Tout le code sur une branche `dev/x.y.z`, puis pull request et fusion ; tag sur `main` | **Décidé** le 18/11/2026 |
| Branche `pyxtpanel` | Le contrat d'extension (bloc B) se fait dans `pyxtpanel`, branche `dev/0.0.2` | Proposé |
| Thèmes visuels | 4 thèmes de base (`paper`, `screen`, `slides`, `dark`) + 6 thèmes supplémentaires : `mono`, `accessible`, `poster`, `minimal`, `press`, `ggplot` ; réalisation en C.3.6 | **Décidé** par l'utilisateur le 18/11/2026 (recommandation de l'assistant retenue) |
| Moteur | matplotlib d'abord (contrôle total) ; moteur interactif (plotly) à envisager après la 0.3 | Proposé, décision en A.2.3 |
| Valeur de retour | `Axes` (niveau axes, accepte `ax=`) ou `Figure` (niveau figure), comme seaborn ; les données par `pyxtviz.data.<nom>` | Proposé, à figer en C.2.2 |
| Dépendances | `pyxtpanel`, `numpy`, `pandas`, `scipy`, `matplotlib` obligatoires ; pas de seaborn (le style est le nôtre ; l'utilisateur peut mélanger les deux, car les fonctions renvoient des `Axes`) | Proposé |
| Intégration avec `pyxtpanel` | Points d'entrée `pyxtpanel.plot_kinds` ; l'extra `plot` de `pyxtpanel` installe `pyxtviz`, donc `PanelData.plot(...)` et `pip install pyxtpanel[plot]` continuent de marcher | Proposé |
| Calcul et dessin | Chaque graphique = une fonction de calcul pure (sans matplotlib) + une fonction de dessin | Proposé |
| Versions | 0.1.0 = noyau + 8 figures migrées ; 0.2.0, 0.3.0, 0.4.0 = vagues 1, 2, 3 ; 1.0 sur décision de l'utilisateur | Proposé |
| Langue | Messages, libellés et rapports en français et en anglais (`lang=`), comme `pyxtpanel` | Décidé (règle du projet) |

## Lecture des dépendances

| Étiquette | Signification |
|---|---|
| `libre` | Aucun prérequis : peut commencer tout de suite |
| `après X · Y` | Commencer quand X **et** Y sont terminés |
| `progressif : X` | Avance morceau par morceau, à mesure que chaque élément de X est terminé |
| `attend : …` | Besoin d'un élément extérieur au code : décision, création d'un compte ou d'un dépôt |

Seules les dépendances **directes** sont indiquées. Un point ou un bloc cité est terminé quand tous ses sous-points sont cochés.

### Départs immédiats (`libre`)


### Éléments attendus de l'extérieur
* **A.1.2** : création du dépôt GitHub `pyxtviz` et protection de `main` (par l'utilisateur).
* **A.1.5** : configuration PyPI du *trusted publishing* pour `pyxtviz` (par l'utilisateur ; même procédure que pour `pyxtpanel`, voir `docs/RELEASING.md`).
* **A.2.2** : relecture et validation d'ARCHITECTURE.md par l'utilisateur.
* **A.2.3** : décision sur un moteur interactif.
* **L.2.4** : décision de publier la 1.0.

---

## A. Gouvernance, dépôt et outils

### 1. Dépôt et qualité du code
- [x] **1.1** Dossier du projet, squelette `src/pyxtviz` (version, `py.typed`, import léger), `pyproject.toml` (Python ≥ 3.10 ; `pyxtpanel`, `numpy`, `pandas`, `scipy`, `matplotlib`), licence MIT, `.gitignore`, `.gitattributes` (fins de ligne LF, leçon de `pyxtpanel`) ; fait le 18/11/2026 `libre`
- [ ] **1.2** Dépôt GitHub `Kahindo048/pyxtviz` créé (branche `main`), puis protection : fusion seulement par pull request dont les contrôles de la CI sont verts `attend : création du dépôt par l'utilisateur`
- [x] **1.3** ruff, mypy strict, import-linter, pytest et pre-commit (hooks locaux) configurés et verts sur le squelette ; fait le 18/11/2026 `après A.1.1`
- [ ] **1.4** CI GitHub Actions copiée de `pyxtpanel` (où elle est verte depuis le 18/11/2026) : qualité, 10 jobs de tests (Linux et Windows × Python 3.10 à 3.13, pandas 2.x, versions minimales), couverture, construction et installation du wheel ; **écrite, pas encore exécutée** `après A.1.2 · A.1.3`
- [ ] **1.5** Publication automatique : `release.yml` écrit ; reste l'éditeur de confiance PyPI (*pending publisher* du projet `pyxtviz`, environnement `pypi`) et l'environnement GitHub `pypi`, mode d'emploi dans `docs/RELEASING.md` `attend : configuration PyPI par l'utilisateur`

### 2. Règles de travail
- [x] **2.1** Flux de travail : tout le code sur une branche `dev/x.y.z`, pull request, CI verte, fusion, puis tag sur `main` ; l'assistant ne commite jamais (décision de l'utilisateur, 18/11/2026) ; consigné dans CLAUDE.md et CONTRIBUTING.md `libre`
- [ ] **2.2** ARCHITECTURE.md relue et validée par l'utilisateur (nom, moteur, valeur de retour, mécanisme de plugin, découpage calcul et dessin) `attend : validation de l'utilisateur`
- [ ] **2.3** Décision sur un moteur interactif (plotly) à envisager après la 0.3 `attend : décision de l'utilisateur`

### 3. Gouvernance du plan
- [x] **3.1** `tools/avancement.py` : recalcul du tableau d'avancement et contrôle des références du plan (repris de `pyxtpanel`) ; fait le 18/11/2026 `libre`
- [x] **3.2** État des lieux des outils existants complété et vérifié (seaborn, plotnine, panelView, xtline, missingno, ggridges…) : fait le 18/11/2026 (PyPI et documentation officielle lues, chaque ligne de ETAT_DES_LIEUX.md dit comment elle est établie ; rien installé ni exécuté) ; **résultat important : `expdpy` couvre déjà une partie des graphiques de base, l'hypothèse « personne ne le fait » est corrigée** ; reste non vérifié et signalé : `xtdescribe`/`tsreport`, types exacts de `missingno`, essai réel de `expdpy` `libre`

## B. Prérequis dans `pyxtpanel`

Travail à faire dans le dépôt `pyxtpanel` (dossier voisin `pyxt/pyxtpanel`), sur sa branche `dev/0.0.2`, avant ou pendant le bloc C. Le détail de ce que `pyxtviz` attend est dans [docs/CONTRAT_PYXTPANEL.md](docs/CONTRAT_PYXTPANEL.md).

### 1. Contrat d'extension
- [x] **1.1** Audit de ce que le module `pyxtpanel/plot/` lit de `PanelData` et du reste de la fondation (attributs privés, `_registry`, `_i18n`, `_config`, `_errors`) ; liste de ce qui doit devenir public ; résultat consigné dans `docs/CONTRAT_PYXTPANEL.md` ; fait le 18/11/2026 par lecture du code (rien exécuté ni modifié dans `pyxtpanel`) : seuls 7 éléments manquent (calendrier public, lecteur de termes triés, `Registry`, messages fr/en, types, messages d'appel mal formé, version du contrat) ; index, offsets et rangs sont déjà couverts par `panel.arrays` `libre`
- [ ] **1.2** API publique d'extension dans `pyxtpanel` : les 7 éléments du bilan de `docs/CONTRAT_PYXTPANEL.md` (section 3.1) : `panel.calendar`, `panel.term_arrays`, module `pyxtpanel.extend` (`Registry`, messages français et anglais, types, messages d'appel mal formé, `EXTEND_VERSION`) ; contrat versionné et photographié (photographie à étendre : elle ne relève pas les propriétés) ; **forme validée par l'utilisateur le 18/11/2026** (`docs/CONTRAT_PYXTPANEL.md`, section 3.2) ; le code n'est pas commencé : l'arbre de travail de `pyxtpanel` contient des modifications non commitées d'un autre chantier `après B.1.1`
- [ ] **1.3** Découverte des figures par points d'entrée (`pyxtpanel.plot_kinds`) : `PanelData.plot(kind)` et `pyxtpanel.plot.plot` cherchent le type de figure dans les paquets installés ; le message d'erreur nomme `pyxtviz` si rien n'est trouvé `après B.1.2`
- [ ] **1.4** L'extra `plot` de `pyxtpanel` installe `pyxtviz` ; les 8 types actuels restent disponibles sous les mêmes noms et avec les mêmes arguments `après B.1.3 · D.2.1`
- [ ] **1.5** Alias de compatibilité : `pyxtpanel.plot.kinds.*` renvoie vers `pyxtviz` avec un avertissement de dépréciation, retiré dans une version ultérieure `après B.1.4`
- [ ] **1.6** Tests croisés : la CI de `pyxtviz` installe `pyxtpanel` (version minimale, dernière, branche en cours) ; un job de `pyxtpanel` installe `pyxtviz` et dessine un graphique `après B.1.3`

### 2. Publication
- [ ] **2.1** `pyxtpanel` publiée avec le contrat d'extension (0.0.2 ou suivante) `après B.1.5 · B.1.6`

## C. Noyau de `pyxtviz`

### 1. Registre et dispatcher
- [ ] **1.1** `VizSpec` (famille, question, fonction de calcul, équivalents, vague) et registre `KINDS` (décorateur `@register_kind`), construit sur le `Registry` public de `pyxtpanel` ; **conception validée par l'utilisateur le 18/11/2026 (`docs/CONCEPTION_NOYAU.md`)** : chargement paresseux par listage de dossiers, vérification de l'appel à la signature, `VizError` dérivée de `SpecificationError` ; le code attend B.1.2 `après A.1.3 · B.1.2`
- [ ] **1.2** Dispatcher `plot(panel, kind, **options)` et fonctions de premier niveau `pyxtviz.<nom>(panel, ...)` chargées à la demande (PEP 562) ; `list_kinds()` filtrable par famille `après C.1.1`
- [ ] **1.3** Déclaration du point d'entrée `pyxtpanel.plot_kinds` dans `pyproject.toml` `après C.1.2 · B.1.3`

### 2. Conventions d'API
- [ ] **2.1** Vocabulaire commun des options (`variable`, `by`, `units`, `highlight`, `sample`, `seed`, `time`, `ax`, `lang`, `theme`, `palette`, `title`, `figsize`) et fonction unique de résolution et de validation, avec un message clair pour tout argument manquant ou inconnu (leçon du `TypeError` brut de `plot("states")` sans variable) ; **conception validée par l'utilisateur le 18/11/2026 (`docs/CONCEPTION_NOYAU.md`)** : quatre résolveurs par groupe et par couche, `open_canvas`, signatures explicites vérifiées par méta-test `après C.1.1`
- [ ] **2.2** Valeur de retour : `Axes` (niveau axes, accepte `ax=`) ou `Figure` (niveau figure) ; accès aux données calculées par `pyxtviz.data.<nom>(panel, ...)` ; décision consignée dans ARCHITECTURE.md `après A.2.2`
- [ ] **2.3** Sélection des unités affichées : échantillon reproductible (`seed`), extrêmes, plus fortes variances, liste explicite, `highlight=` ; seuils par défaut documentés (reprend `n_units`, `units`, `seed` et `highlight` de `lines`) `après C.2.1`
- [ ] **2.4** Choix automatique des variables quand l'utilisateur n'en donne pas (numériques, variables dans le temps, plafond) `après C.2.1`
- [ ] **2.5** Grands panels : agrégation, échantillonnage ou rastérisation automatiques au-delà de seuils ; garde de temps à 100 000 unités × 10 périodes `après C.2.3`

### 3. Style et thèmes
- [ ] **3.1** Thème « paper » repris de `pyxtpanel.plot.style` (polices Latin Modern, 6,27 pouces, marques fines, étiquettes directes, grille légère), plus « screen », « slides » et « dark » ; `set_theme` et gestionnaire de contexte `theme(...)` ; rien ne fuit dans `rcParams` `après A.1.3`
- [ ] **3.2** Palettes catégorielles, séquentielles et divergentes lisibles par les daltoniens, avec contrôle automatique `après C.3.1`
- [ ] **3.3** Libellés français et anglais, virgule décimale en français, catalogue de messages enregistré dans l'i18n de `pyxtpanel` `après B.1.2 · C.3.1`
- [ ] **3.4** Export `save_figure` (png, pdf, svg) et formats de page (colonne, pleine largeur, diapositive) `après C.3.1`
- [x] **3.5** Choix, avec l'utilisateur, de thèmes visuels supplémentaires (en plus de `paper`, `screen`, `slides` et `dark`) ; fait le 18/11/2026 : l'assistant a proposé 9 candidats, l'utilisateur a retenu la recommandation, **6 thèmes** : `mono`, `accessible`, `poster`, `minimal`, `press`, `ggplot` (10 thèmes au total avec les 4 de base) ; écartés pour l'instant : `high_contrast` (fusionné dans `accessible`, traits plus épais), `notebook`, `stata` (à reprendre si besoin, après vérification de la palette) ; consigné dans ARCHITECTURE.md section 7 `libre`
- [ ] **3.6** Réalisation des 6 thèmes choisis en C.3.5 : un fichier par thème dans `style/themes/`, enregistré dans `THEMES` ; `mono` : niveaux de gris distingués par style de trait, marqueurs et hachures ; `accessible` : palette Okabe-Ito (couleurs à vérifier à la source avant de coder), marqueurs redondants avec la couleur ; `poster` : polices et marques agrandies ; `minimal` : sans grille, étiquettes directes, une couleur d'accent ; `press` : grille horizontale seule, titre à gauche ; `ggplot` : fond gris et grille blanche ; polices de repli (aucune police livrée) ; chaque thème passe le contrôle de contraste et de daltonisme (L.3.5) et le méta-test de rendu (L.3.1) ; un exemple par thème dans la galerie `après C.3.1 · C.3.2 · C.3.5`

### 4. Calcul et dessin
- [ ] **4.1** Couche `data/` : dataclasses gelées, fonctions pures sans matplotlib (contrat import-linter qui l'interdit) ; chaque graphique a sa fonction de calcul `après C.1.1`
- [ ] **4.2** Primitives de dessin : étiquettes directes, grille de petits multiples, bandes d'incertitude, annotations, axes de temps (dates et entiers), couleurs par groupe `après C.4.1 · C.3.1`
- [ ] **4.3** Générateur `python -m tools.nouveau graphique NOM --famille F` : crée le module `kinds/<famille>/NOM.py`, sa fonction de calcul, son test et sa ligne de galerie sans modifier aucun fichier existant `après C.4.2`

### 5. Erreurs
- [ ] **5.1** `VizError` dérivée de `PyxtpanelError`, erreurs bilingues qui nomment la variable, l'option ou l'unité en cause `après C.1.1`

## D. Migration des figures existantes depuis `pyxtpanel`

Les 8 types existants (`attrition`, `balance_cost`, `distribution`, `lines`, `participation`, `scatter`, `states`, `transition`) viennent de `pyxtpanel/src/pyxtpanel/plot/` ; l'inventaire détaillé est dans [docs/MIGRATION_DEPUIS_PYXTPANEL.md](docs/MIGRATION_DEPUIS_PYXTPANEL.md).

### 1. Reprise
- [x] **1.1** Inventaire des 8 types : fichiers, signatures, tests, galerie ; table dans `docs/MIGRATION_DEPUIS_PYXTPANEL.md` ; fait le 18/11/2026 `libre`
- [ ] **1.2** Reprise du code (`_data.py` et `kinds/*`) sur l'API publique de `pyxtpanel`, avec les noms, les arguments et la charte inchangés `après D.1.1 · C.1.2 · C.4.2 · B.1.2`
- [ ] **1.3** Reprise des tests : les courbes tracées restent comparées aux tables de `pyxtpanel` `après D.1.2`
- [ ] **1.4** Reprise du générateur de galerie `tools/galerie.py` et de la galerie `après D.1.2`

### 2. Publication
- [ ] **2.1** `pyxtviz` 0.1.0 : noyau et 8 figures migrées, README, exemples, documentation minimale `après D.1.3 · D.1.4 · A.1.5 · L.1.3`

## E. Structure et qualité des données

Famille `structure` du [catalogue](CATALOGUE.md) : 12 types, dont 4 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `gap_types` : Quelles unités ont des trous, une entrée tardive, une sortie précoce ? Entrées : panel. S'appuie sur : `gap_types`. `après C.4.2 · D.1.2`
- [ ] **1.2** `t_distribution` : Combien de périodes observe-t-on par unité, et à quelle distance du cylindré ? Entrées : panel. S'appuie sur : `xtdescribe`, `unbalancedness`. `après C.4.2 · D.1.2`
- [ ] **1.3** `missing_heatmap` : Où manquent les valeurs, par variable et par période ou par unité ? Entrées : panel, variables. S'appuie sur : `missing_report`. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `missing_pattern` : Quelles combinaisons de variables manquent ensemble, et combien de fois ? Entrées : panel, variables. S'appuie sur : `missing_report`. `après L.2.1`
- [ ] **2.2** `coverage_by_group` : Le nombre d'unités observées par groupe change-t-il dans le temps ? Entrées : panel, by. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.3** `equations_usable` : Combien d'équations reste-t-il à un estimateur dynamique, par période, en différences premières et en FOD ? Entrées : panel, variable, lags. S'appuie sur : `usable_equations`. `après L.2.1`
- [ ] **2.4** `entry_exit_cohorts` : Quand les unités entrent-elles et sortent-elles (cohortes d'entrée) ? Entrées : panel. S'appuie sur : `attrition`, `gap_types`. `après L.2.1`
- [ ] **2.5** `units_timeline` : Quelle est la durée de vie observée de chaque unité (diagramme de Gantt) ? Entrées : panel. S'appuie sur : index trié. `après L.2.1`

## F. Distributions et variation

Famille `distribution` du [catalogue](CATALOGUE.md) : 12 types, dont 1 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `variance_decomposition` : Quelle part de la variance est entre les unités, quelle part au sein ? Entrées : panel, variables. S'appuie sur : `xtsum`, `variation`. `après C.4.2 · D.1.2`
- [ ] **1.2** `variation_scatter` : Quelles variables varient assez au sein des unités pour qu'un effet fixe les identifie ? Entrées : panel, variables. S'appuie sur : `xtsum`, `residual_variation`. `après C.4.2 · D.1.2`
- [ ] **1.3** `violin_by_period` : Comment la distribution d'une variable évolue-t-elle, période après période ? Entrées : panel, variable. S'appuie sur : calcul propre. `après C.4.2 · D.1.2`
- [ ] **1.4** `boxplot_by_unit` : Quelles unités s'écartent des autres, et quelle est la dispersion dans chacune ? Entrées : panel, variable. S'appuie sur : calcul propre. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `ridgeline_time` : Comment la distribution se déforme-t-elle au fil du temps (crêtes superposées) ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.2** `ecdf_by_group` : Deux groupes ou deux périodes ont-ils la même distribution (fonctions de répartition) ? Entrées : panel, variable, by. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.3** `qq_between_within` : Les moyennes par unité et les écarts au sein sont-ils normaux ? Entrées : panel, variable. S'appuie sur : `between`, `within`. `après L.2.1`
- [ ] **2.4** `outliers_map` : Quelles observations sont atypiques au sein de leur unité ? Entrées : panel, variable. S'appuie sur : `within_outliers`. `après L.2.1`
- [ ] **2.5** `time_effects` : Quel est l'effet moyen de chaque période, avec son incertitude ? Entrées : panel, variable. S'appuie sur : `group_mean(by="time")`. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `density_compare` : Une distribution a-t-elle changé entre deux périodes ou deux groupes (densités superposées) ? Entrées : panel, variable, by ou periods. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.2** `level_shifts` : Où la médiane d'une unité saute-t-elle, et quelles unités dominent la variation au sein ? Entrées : panel, variable. S'appuie sur : `level_shifts`. `après L.2.2`

## G. Relations entre variables

Famille `relations` du [catalogue](CATALOGUE.md) : 14 types, dont 1 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `pairplot` : Comment toutes les variables se relient-elles deux à deux : globalement, entre les unités, au sein des unités ? Entrées : panel, variables. S'appuie sur : `between`, `within`, `xtcorr`. `après C.4.2 · D.1.2`
- [ ] **1.2** `corr_heatmap` : Quelles sont les corrélations globale, between et within, côte à côte ? Entrées : panel, variables. S'appuie sur : `xtcorr`. `après C.4.2 · D.1.2`
- [ ] **1.3** `scatter_by_unit` : La relation x-y est-elle la même pour chaque unité (nuage coloré, droite par unité) ? Entrées : panel, x, y. S'appuie sur : calcul propre. `après C.4.2 · D.1.2`
- [ ] **1.4** `lag_scatter` : Une variable est-elle persistante (x contre son retard), globalement et au sein des unités ? Entrées : panel, variable, lag. S'appuie sur : `lag`, `within`. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `within_scatter_binned` : Quelle est la relation x-y nette des effets d'unité (nuage binné) ? Entrées : panel, x, y. S'appuie sur : `within`. `après L.2.1`
- [ ] **2.2** `slope_by_unit` : Comment les pentes unitaires de y sur x se distribuent-elles ? Entrées : panel, x, y. S'appuie sur : calcul propre (MCO par unité, descriptif). `après L.2.1`
- [ ] **2.3** `simpson_check` : La pente poolée et la pente within ont-elles le même signe (paradoxe de Simpson) ? Entrées : panel, x, y. S'appuie sur : `between`, `within`. `après L.2.1`
- [ ] **2.4** `hexbin_big` : Comment voir un nuage de millions de points ? Entrées : panel, x, y. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.5** `corr_over_time` : La corrélation entre deux variables change-t-elle d'une période à l'autre ? Entrées : panel, x, y. S'appuie sur : calcul propre. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `cross_corr` : À quel retard x anticipe-t-il y (corrélation croisée, globale et within) ? Entrées : panel, x, y, max_lag. S'appuie sur : `lag`. `après L.2.2`
- [ ] **3.2** `bubble_periods` : Comment le nuage x-y, avec une taille et une couleur, évolue-t-il (petits multiples par période) ? Entrées : panel, x, y, size, color. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.3** `parallel_coordinates` : Quel profil multivarié ont les unités ? Entrées : panel, variables. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.4** `partial_regression` : Quelle relation x-y après contrôle d'autres variables (graphique de régression partielle) ? Entrées : panel, y, x, controls. S'appuie sur : `within`. `après L.2.2`

## H. Dynamique dans le temps

Famille `dynamics` du [catalogue](CATALOGUE.md) : 14 types, dont 2 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `spaghetti` : Que font toutes les unités, avec quelques unités mises en avant et une bande médiane ? Entrées : panel, variable, highlight. S'appuie sur : `group_mean`. `après C.4.2 · D.1.2`
- [ ] **1.2** `small_multiples` : Que fait chaque unité (un panneau par unité, axes communs) ? Entrées : panel, variable, units. S'appuie sur : calcul propre. `après C.4.2 · D.1.2`
- [ ] **1.3** `period_summary` : Quelle est la tendance centrale et la dispersion (moyenne, médiane, quantiles) par période ? Entrées : panel, variable. S'appuie sur : `group_mean`. `après C.4.2 · D.1.2`
- [ ] **1.4** `heatmap_unit_time` : Quelle forme générale a la variable sur toute la grille unités × périodes ? Entrées : panel, variable. S'appuie sur : calcul propre. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `index_rebased` : Comment les unités évoluent-elles par rapport à une période de base (base 100) ? Entrées : panel, variable, base. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.2** `growth_distribution` : Comment se distribuent les taux de croissance, période après période ? Entrées : panel, variable. S'appuie sur : `growth`. `après L.2.1`
- [ ] **2.3** `acf_by_unit` : Quelle est l'autocorrélation d'une variable, globale et unité par unité ? Entrées : panel, variable, max_lag. S'appuie sur : `autocorr`. `après L.2.1`
- [ ] **2.4** `bump_rank` : Comment les rangs des unités évoluent-ils dans le temps ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.5** `dispersion_over_time` : La dispersion entre les unités augmente-t-elle ou diminue-t-elle (convergence sigma) ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `convergence` : Les unités initialement basses croissent-elles plus vite (convergence bêta) ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.2** `seasonality` : Y a-t-il une saisonnalité (sous-séries par mois ou trimestre) ? Entrées : panel, variable. S'appuie sur : `seasonal`. `après L.2.2`
- [ ] **3.3** `lorenz_periods` : L'inégalité entre les unités change-t-elle (courbes de Lorenz par période) ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.2`

## I. Hétérogénéité entre unités

Famille `heterogeneity` du [catalogue](CATALOGUE.md) : 12 types, dont 0 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `caterpillar_units` : Quelles unités sont au-dessus ou en dessous des autres, avec leur incertitude (classement des moyennes) ? Entrées : panel, variable. S'appuie sur : `between`. `après C.4.2 · D.1.2`
- [ ] **1.2** `group_comparison` : Comment des groupes (régions, traitement) se comparent-ils, en distribution et en trajectoire ? Entrées : panel, variable, by. S'appuie sur : `group_mean`. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `composition_stacked` : Comment la composition par groupe évolue-t-elle (aires empilées) ? Entrées : panel, variable, by. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.2** `sorted_dot_plot` : Comment les unités ont-elles bougé entre deux périodes (haltères) ? Entrées : panel, variable, periods. S'appuie sur : calcul propre. `après L.2.1`
- [ ] **2.3** `top_bottom` : Quelles sont les unités de tête et de queue, période par période ? Entrées : panel, variable, n. S'appuie sur : calcul propre. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `slope_estimates` : Les pentes unitaires diffèrent-elles de la pente commune (descriptif, ce n'est pas un test) ? Entrées : panel, y, x. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.2** `unit_dendrogram` : Quelles unités ont des trajectoires voisines (dendrogramme) ? Entrées : panel, variable. S'appuie sur : calcul propre (`scipy.cluster`). `après L.2.2`
- [ ] **3.3** `trajectory_clusters` : Quels grands types de trajectoires existent ? Entrées : panel, variable, k. S'appuie sur : calcul propre (`scipy.cluster`). `après L.2.2`
- [ ] **3.4** `unit_radar` : Comment comparer quelques unités sur plusieurs variables (radar) ? Entrées : panel, variables, units. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.5** `rank_stability` : Les rangs des unités sont-ils stables d'une période à l'autre (corrélation de rang) ? Entrées : panel, variable. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.6** `unit_card` : Fiche d'une unité : trajectoire, position dans la distribution, valeurs manquantes. Entrées : panel, unit, variables. S'appuie sur : `audit`, `xtsum`. `après L.2.2`
- [ ] **3.7** `treemap_share` : Quel poids pèsent les unités ou les groupes dans le total à une période (treemap) ? Entrées : panel, variable, period. S'appuie sur : calcul propre. `après L.2.2`

## J. Événements et traitement

Famille `events` du [catalogue](CATALOGUE.md) : 10 types, dont 0 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `treatment_rollout` : Dans quel ordre les unités sont-elles traitées (déploiement échelonné) ? Entrées : panel, indicator. S'appuie sur : `spells`, `event_time`. `après C.4.2 · D.1.2`
- [ ] **1.2** `event_window_lines` : Que fait la variable autour de l'événement, unité par unité et en moyenne ? Entrées : panel, variable, indicator ou event_period. S'appuie sur : `event_time`. `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `cohort_means` : Les cohortes d'adoption suivent-elles des trajectoires différentes ? Entrées : panel, variable, indicator. S'appuie sur : `event_time`. `après L.2.1`
- [ ] **2.2** `event_heatmap` : Carte unités × temps relatif à l'événement. Entrées : panel, variable, indicator. S'appuie sur : `event_time`. `après L.2.1`
- [ ] **2.3** `spells_gantt` : Quand chaque unité est-elle dans un état donné (épisodes) ? Entrées : panel, indicator. S'appuie sur : `spells`. `après L.2.1`
- [ ] **2.4** `pretrend_check` : Les groupes traités et témoins suivaient-ils les mêmes tendances avant l'événement (descriptif) ? Entrées : panel, variable, indicator. S'appuie sur : `event_time`. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `event_coverage` : Quelle fenêtre de temps relatif est observée pour toutes les unités ? Entrées : panel, indicator. S'appuie sur : `event_time`. `après L.2.2`
- [ ] **3.2** `duration_hist` : Quelle est la durée des épisodes, et leur survie ? Entrées : panel, indicator. S'appuie sur : `spells`. `après L.2.2`
- [ ] **3.3** `hazard_by_period` : Quelle proportion d'unités entre ou sort à chaque période ? Entrées : panel. S'appuie sur : `attrition`. `après L.2.2`
- [ ] **3.4** `balance_pre_post` : Les covariables sont-elles équilibrées entre traités et témoins (graphique d'équilibre) ? Entrées : panel, variables, indicator. S'appuie sur : calcul propre. `après L.2.2`

## K. Diagnostics et tests

Famille `diagnostics` du [catalogue](CATALOGUE.md) : 12 types, dont 0 existants (bloc D). Chaque point ci-dessous = fonction de calcul `pyxtviz.data.<nom>` testée, dessin, test de structure, entrée de galerie et ligne dans la table « quelle question, quel graphique ».

### 1. Vague 1
- [ ] **1.1** `cd_heatmap` : Quelles unités sont corrélées entre elles (dépendance transversale) ? Entrées : panel, variable. S'appuie sur : `xtcorr`, test `pesaran_cd`. `après C.4.2 · D.1.2`
- [ ] **1.2** `unitroot_by_unit` : Quelles unités rejettent la racine unitaire (statistique ADF par unité, valeurs critiques) ? Entrées : panel, variable. S'appuie sur : test `fisher` ou `im_pesaran_shin`, `details`. `après C.4.2 · D.1.2`
- [ ] **1.3** `residual_qq` : Les résidus sont-ils normaux (graphique quantile-quantile, global et within) ? Entrées : residuals, offsets. S'appuie sur : tests de normalité (catégorie B). `après C.4.2 · D.1.2`

### 2. Vague 2
- [ ] **2.1** `cd_histogram` : Comment se distribuent les corrélations par paire d'unités (statistique CD de Pesaran) ? Entrées : panel, variable. S'appuie sur : test `pesaran_cd`. `après L.2.1`
- [ ] **2.2** `residual_by_unit` : La variance des résidus diffère-t-elle selon les unités (hétéroscédasticité groupée) ? Entrées : residuals, offsets. S'appuie sur : test `wald_groupwise`. `après L.2.1`
- [ ] **2.3** `test_pvalues` : Que disent plusieurs tests à la fois (tableau de bord des p-valeurs) ? Entrées : panel, variable, tests. S'appuie sur : `run_test`, `list_tests`. `après L.2.1`

### 3. Vague 3
- [ ] **3.1** `residual_acf` : Les résidus sont-ils autocorrélés au sein des unités ? Entrées : residuals, offsets. S'appuie sur : test `wooldridge`, `autocorr`. `après L.2.2`
- [ ] **3.2** `residual_vs_fitted` : Les résidus ont-ils une structure (résidus contre valeurs ajustées, lissage binné) ? Entrées : residuals, fitted. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.3** `influence_units` : Une statistique dépend-elle d'une seule unité (retrait d'une unité à la fois) ? Entrées : panel, statistique. S'appuie sur : calcul propre. `après L.2.2`
- [ ] **3.4** `rejection_rates` : Quelle est la taille et la puissance d'un test (taux de rejet par simulation) ? Entrées : résultats de simulation. S'appuie sur : journal `docs/size_power` de pyxtpanel. `après L.2.2`
- [ ] **3.5** `instrument_count` : Y a-t-il trop d'instruments par rapport aux unités (prolifération) ? Entrées : panel, variable, lags. S'appuie sur : `usable_equations`, test `hansen`. `après L.2.2`
- [ ] **3.6** `residual_heatmap` : Où sont les grands résidus dans la grille unités × périodes ? Entrées : residuals, panel. S'appuie sur : `within`. `après L.2.2`
## L. Validation, documentation et publication

### 1. Documentation
- [ ] **1.1** Document unique `docs/documentation.md` (comme celui de `pyxtpanel`) : démarrage, options communes, thèmes, un chapitre par famille, annexes générées depuis le registre ; chaque bloc Python exécuté par la suite de tests `progressif : D à K`
- [ ] **1.2** Table « quelle question, quel graphique » générée depuis `VizSpec.question` (comme le guide des tests de `pyxtpanel`) `progressif : D à K`
- [ ] **1.3** README court (une image, une ligne de code) et exemples exécutables dans `examples/` (panel pays × année simulé, données de Hansen 1999 comme dans `pyxtpanel`), testés `après C.1.2`
- [ ] **1.4** Galerie générée (`docs/gallery/` : une image et une ligne de code par graphique), publiée avec la documentation `progressif : D à K`

### 2. Publications
- [ ] **2.1** Publication de la 0.2.0 : vague 1 (22 nouveaux graphiques, 30 au total) `après E.1 · F.1 · G.1 · H.1 · I.1 · J.1 · K.1 · D.2.1`
- [ ] **2.2** Publication de la 0.3.0 : vague 2 (30 nouveaux, 60 au total) `après E.2 · F.2 · G.2 · H.2 · I.2 · J.2 · K.2 · L.2.1`
- [ ] **2.3** Publication de la 0.4.0 : vague 3 (26 nouveaux, 86 au total) `après F.3 · G.3 · H.3 · I.3 · J.3 · K.3 · L.2.2`
- [ ] **2.4** Décision de publier la 1.0 (API gelée après usage par les trois paquets d'estimation) `attend : décision de l'utilisateur`

### 3. Tests de résistance
- [ ] **3.1** Méta-test : chaque type enregistré est dessiné sur trois panels (cylindré, déséquilibré avec trous, grand), en français et en anglais, avec `ax=` fourni, sans erreur ni fenêtre `progressif : D à K`
- [ ] **3.2** Contrôle de structure de chaque figure (nombre d'éléments tracés, étiquettes, titres, limites des axes), sans comparaison de pixels `progressif : D à K`
- [ ] **3.3** Gardes de performance : 100 000 unités × 10 périodes (1 million de lignes) pour chaque type qui peut les recevoir ; temps de référence `après C.2.5`
- [ ] **3.4** Matrice de versions : matplotlib (minimum 3.7, dernière), pandas 2.x et 3.x, `pyxtpanel` (minimum, dernière), Python 3.10 à 3.13 `après A.1.4`
- [ ] **3.5** Accessibilité : palettes simulées en daltonisme, contraste, taille du texte `après C.3.2`
- [ ] **3.6** Couverture de 90 % lignes et branches `progressif : C à K`
