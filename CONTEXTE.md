# Contexte du projet `pyxtviz` : à lire en premier

Document de reprise (écrit le 18/11/2026) : il contient tout ce qu'il faut pour continuer le projet dans une nouvelle conversation, sans l'historique de celle qui l'a lancé. **Lire ce fichier, puis [CLAUDE.md](CLAUDE.md), puis [PLAN.md](PLAN.md)** (le plan dit quoi faire et dans quel ordre).

## 1. L'utilisateur et le projet

* L'utilisateur, **Frederick Kahindo** (compte GitHub `Kahindo048`), développe sous **Windows 11** (PowerShell, VS Code) et valide ses paquets contre **Stata 17 MP**. Il écrit et lit en **français** : répondre en français. Les documents de conception (ce dossier) sont en français ; le code, la documentation du paquet et le README sont en anglais.
* Il a publié trois paquets d'estimation sur PyPI (`pyxtabond2`, `pyxthreg`, `pyxtdpthresh`) et, le 18/11/2026, la fondation **`pyxtpanel`** 0.0.1 (gestion de panels, description, exploration, 35 tests statistiques de panel, 8 types de figures ; 3 500 tests, CI verte sur 12 jobs).
* **`pyxtviz` est le nouveau paquet de visualisation de panel**, compagnon de `pyxtpanel`. L'idée vient de l'utilisateur : le module de figures de `pyxtpanel` est incomplet ; il veut couvrir la visualisation de données de panel avec **50 à 100 graphiques utiles, chacun en une ligne** pour un résultat abouti (comme `pairplot` de seaborn), **avec toutes les options importantes réglables et le contrôle total** du graphique obtenu.

## 2. Pourquoi un paquet séparé (décision du 18/11/2026)

L'utilisateur a hésité entre (a) un paquet à part et (b) agrandir le module `plot` de `pyxtpanel`. Recommandation retenue : **(a)**. Raisons : `pyxtpanel` est une fondation légère (numpy, pandas, scipy), validée contre Stata, à versions rares, dont quatre paquets dépendent ; la visualisation évolue vite, pèse lourd (10 000 lignes pour 100 graphiques, tests visuels, galerie, mises à jour de matplotlib) et pourra vouloir de vraies dépendances. Le confort de l'utilisateur est préservé par un **point d'entrée** : `panel.plot(...)` et `pip install "pyxtpanel[plot]"` continuent de marcher (l'extra installera `pyxtviz`). Détails dans [ARCHITECTURE.md](ARCHITECTURE.md).

## 3. Décisions prises, propositions, questions ouvertes

**Décidé par l'utilisateur**
* Paquet séparé, nommé **`pyxtviz`** (libre sur PyPI le 18/11/2026) ; dossier `C:\Users\Fred-derick\Desktop\pyxtviz`.
* **Tout le code sur une branche** (`dev/x.y.z`), puis pull request et fusion ; jamais directement sur `main`.
* **Ne rien commiter** : l'assistant écrit et vérifie les fichiers, l'utilisateur commite et pousse (règle constante depuis le début des travaux sur `pyxtpanel`).
* Les **migrations des paquets d'estimation** (`pyxtdpthresh`, `pyxtabond2`, `pyxthreg` vers la fondation) sont le **tout dernier point** à aborder, après la visualisation.
* La 0.0.2 de `pyxtpanel` (finition) est close le 18/11/2026 et ne contient pas le contrat d'extension : celui-ci (bloc B) se fait dans une 0.0.3, branche `dev/0.0.3` de `pyxtpanel`.

**Proposé par l'assistant, pas encore validé** (marqué « proposé » dans ARCHITECTURE.md et le plan)
* matplotlib d'abord ; moteur interactif (plotly) à décider plus tard (point A.2.3).
* Retour des fonctions : `Axes` ou `Figure` directement (deux niveaux comme seaborn), pas d'objet maison (point C.2.2).
* Calcul et dessin séparés : chaque graphique a une fonction de calcul pure `pyxtviz.data.<nom>` (testée) et une de dessin.
* Catalogue de 86 types en 7 familles et 3 vagues ([CATALOGUE.md](CATALOGUE.md)) ; une seule publication, la 0.0.1, avec les 86 types (décision du 19/11/2026).
* Pas de dépendance à seaborn.

**Questions ouvertes** : section 12 d'ARCHITECTURE.md (retour, plotly, seaborn, forme du point d'entrée, collisions de noms, polices).

## 4. État du dossier au 18/11/2026

**Fait** (vérifié : ruff, mypy strict, import-linter, pytest verts sur le squelette ; voir la section 8 pour le détail)
* Squelette du paquet : `src/pyxtviz` (version `0.0.1`, `py.typed`, import léger), `pyproject.toml`, licence MIT, `.gitignore`, `.gitattributes`, pre-commit.
* CI et publication : `.github/workflows/ci.yml` et `release.yml` (copiés de `pyxtpanel`, où ils sont verts) ; **écrits, jamais exécutés** ici (le dépôt GitHub n'existe pas encore).
* Documents de conception : ce fichier, `CLAUDE.md`, `ARCHITECTURE.md`, `PLAN.md` (130 points), `CATALOGUE.md`, `ETAT_DES_LIEUX.md`, `docs/CONTRAT_PYXTPANEL.md`, `docs/MIGRATION_DEPUIS_PYXTPANEL.md`, `docs/RELEASING.md`.
* Outils : `tools/avancement.py` (tableau d'avancement et contrôle du plan), `tools/smoke_install.py`.

**Pas fait**
* **Aucun graphique, aucun registre, aucune option commune** (blocs C à K du plan).
* Le **contrat d'extension dans `pyxtpanel`** (bloc B) : rien n'est modifié dans `pyxtpanel` ; sans lui, `pyxtviz` ne peut pas lire proprement un panel (il faudrait aller chercher des attributs privés).
* Le dépôt GitHub, la protection de `main`, l'éditeur de confiance PyPI (à faire par l'utilisateur : [docs/RELEASING.md](docs/RELEASING.md)).
* La validation d'ARCHITECTURE.md par l'utilisateur (point A.2.2).
* L'état des lieux est un premier jet : seules les versions et dépendances PyPI sont vérifiées ; le reste est « de mémoire, à vérifier ».

## 5. Comment travailler avec l'utilisateur (règles constantes)

1. **Répondre en français**, clairement, sans jargon inutile ; l'utilisateur lit en français et colle souvent des captures et des journaux.
2. **Proposer avant de coder** : toute structure ou conception nouvelle est d'abord proposée (avantages, inconvénients, recommandation) et validée. Ne pas créer de fichiers de code d'architecture sans accord.
3. **Ne rien commiter, ne rien pousser.** Dire quels fichiers ont changé et laisser l'utilisateur commiter.
4. **Ne jamais affirmer sans preuve** : cocher un point du plan seulement avec une preuve (un test qui passe, un résultat lisible) ; dire honnêtement ce qui est écrit mais jamais exécuté (par exemple la CI avant son premier passage).
5. **Données privées** : l'adresse e-mail et les détails personnels de l'utilisateur ne vont dans aucune requête vers un service extérieur, ni dans les fichiers du dépôt.
6. **Annoncer avant d'installer** une commande ou un outil qui modifie l'environnement de l'utilisateur ; préférer un environnement jetable.
7. La **catégorie d'un test ou d'un graphique suit son entrée** (comme dans `pyxtpanel` : catégorie A = panel et noms de variables, B = tableaux nus).

## 6. Environnement de développement

* Dossier du projet : `C:\Users\Fred-derick\Desktop\pyxtviz`. Dépôt voisin (la fondation) : `C:\Users\Fred-derick\Desktop\pyxt\pyxtpanel` (code), avec `C:\Users\Fred-derick\Desktop\pyxt\PLAN.md`, `ARCHITECTURE.md`, `ETAT_DES_LIEUX.md`, `ANALYSE_STATA.md`, `contexte.md` dans le dossier parent.
* Python installés : 3.12 (`C:\Users\Fred-derick\AppData\Local\Programs\Python\Python312\python.exe`) et 3.13. Pour tester 3.10 et 3.11 : **`uv`** (`pip install uv` dans un environnement jetable, puis `uv venv --python 3.10 chemin`) ; c'est ainsi que les échecs de la CI de `pyxtpanel` ont été reproduits.
* Environnement de ce projet : `.venv` à la racine (créé le 18/11/2026 : `pip install -e ".[dev]"`, donc `pyxtpanel` 0.0.1 depuis PyPI, matplotlib, numpy, pandas 3.1, scipy). Le recréer si besoin : `py -3.12 -m venv .venv`, puis `.venv\Scripts\python.exe -m pip install -e ".[dev]"`. Pour travailler contre la version de développement de la fondation : `pip install -e C:\Users\Fred-derick\Desktop\pyxt\pyxtpanel`.
* Commandes : `ruff check .` ; `ruff format .` (formate aussi les blocs Python des `.md`) ; `mypy` ; `lint-imports` ; `pytest` ; `python -m tools.avancement [--write|--check]`.
* Shell : PowerShell (Windows) ; l'outil Bash existe aussi. **Les scripts longs et les fichiers contenant des barres obliques inverses se créent avec l'outil d'écriture de fichiers**, jamais avec un « heredoc » : les `\n`, `\b`, `\t` y sont corrompus.
* L'outil `gh` (GitHub CLI) n'est **pas installé** ; l'API GitHub répond « Not Found » pour le dépôt `pyxtpanel` sans authentification (dépôt privé ou non listé). Pour lire les journaux d'une CI en échec, demander à l'utilisateur de coller l'étape rouge, ou d'installer `gh` (`winget install GitHub.cli`, puis `gh auth login`).
* Stata n'est **pas nécessaire** pour `pyxtviz` (ce paquet ne calcule pas de statistique nouvelle sans équivalent dans `pyxtpanel` ; quand un graphique en a, la comparaison se fait avec `pyxtpanel`, déjà validé contre Stata). Si besoin : Stata 17 MP, à lancer **depuis PowerShell uniquement** (`validation/run_stata.ps1` dans `pyxtpanel`).

## 7. Leçons de `pyxtpanel` à appliquer ici (la CI de `pyxtpanel` a été rouge au premier passage)

* **Messages d'erreur de la bibliothèque standard** : `inspect` écrit « missing a required argument » sous Python 3.10 et 3.11 et « missing a required keyword-only argument » sous 3.12 ; ne jamais comparer un message de la bibliothèque standard, normaliser ou construire le sien.
* **Fins de ligne** : un test qui transforme `\n` en `\r\n` doit d'abord normaliser (un dépôt récupéré sous Windows est déjà en CRLF) ; d'où `.gitattributes` avec `eol=lf`.
* **Hypothesis** : toujours `deadline=None` (déjà dans `tests/conftest.py`) ; une machine de CI lente fait échouer un test correct.
* **Anciennes versions** : `pd.DataFrame({"col": un_dict})` trie l'index par ordre alphabétique avant pandas 2.2 ; construire avec `pd.Series(dict)`. Tester sur les versions minimales (numpy 1.24, pandas 2.0, scipy 1.10, matplotlib 3.7), pas seulement les dernières.
* **Imports de Python ≥ 3.11** (`tomllib`, `StrEnum`, `Self`…) : interdits dans le code qui doit tourner en 3.10 ; `mypy` le voit pour `src/`, pas pour `tests/` et `tools/` (utiliser `pytest.importorskip`).
* **Matplotlib** : toujours le backend `Agg` en test (`tests/conftest.py` et `MPLBACKEND` dans la CI) ; ne jamais comparer des pixels.
* **Reproduire une CI en échec** : cloner le dépôt tel que GitHub le voit (seulement les fichiers suivis, fins de ligne Windows), installer la version de Python en cause avec `uv`, lancer `python -m pytest -q`.
* **Cocher un point du plan** seulement quand la preuve existe ; A.1.4 (CI) reste non cochée tant qu'elle n'a pas été verte sur GitHub.

## 8. Vérifications faites sur le squelette (18/11/2026)

Voir `CHANGELOG.md` ; résultat des commandes de la section 6 : ruff, mypy strict, import-linter, pytest (tests du paquet et de la cohérence des fichiers de publication), `tools.avancement --check`, construction du wheel et du sdist.

## 9. Prochaines étapes recommandées

1. **Utilisateur** : créer le dépôt GitHub `Kahindo048/pyxtviz` et pousser (le premier passage de la CI dira si le squelette est bon) ; relire et valider ARCHITECTURE.md (A.2.2) ; répondre aux décisions ouvertes (section 12 de l'architecture).
2. **Bloc B dans `pyxtpanel`** (branche `dev/0.0.3`) : B.1.1 (audit de ce que les figures lisent de la fondation), puis B.1.2 (API publique d'extension) et B.1.3 (points d'entrée). C'est le prérequis de tout le reste.
3. **Bloc C** (noyau de `pyxtviz`) : registre, options communes, thèmes, séparation calcul et dessin.
4. **Bloc D** : migration des 8 figures, puis publication de la 0.0.1.
5. **Blocs E à K** : les 78 nouveaux graphiques, par vagues, chacun avec sa fonction de calcul testée, son test de structure et sa galerie.
6. **Tout à la fin** : les migrations des paquets d'estimation vers la fondation (hors de ce projet).

## 10. Carte des fichiers

| Fichier | Contenu |
|---|---|
| [CLAUDE.md](CLAUDE.md) | Instructions pour l'assistant (chargé automatiquement par Claude Code) |
| [CONTEXTE.md](CONTEXTE.md) | Ce document |
| [PLAN.md](PLAN.md) | Plan de travail en blocs A à L, 130 points, tableau d'avancement calculé |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Structure, couches, API, tests (proposition à valider) |
| [CATALOGUE.md](CATALOGUE.md) | Les 86 graphiques, leur question, leur vague |
| [ETAT_DES_LIEUX.md](ETAT_DES_LIEUX.md) | Outils existants (partiellement vérifié) |
| [docs/CONTRAT_PYXTPANEL.md](docs/CONTRAT_PYXTPANEL.md) | Ce que `pyxtviz` attend de `pyxtpanel` |
| [docs/MIGRATION_DEPUIS_PYXTPANEL.md](docs/MIGRATION_DEPUIS_PYXTPANEL.md) | Inventaire des 8 figures existantes et plan de reprise |
| [docs/RELEASING.md](docs/RELEASING.md) | Publication sur PyPI par tag, configuration à faire |
| `src/pyxtviz/` | Le paquet (squelette) |
| `tests/` | `test_package.py`, `test_release_files.py`, `conftest.py` |
| `tools/` | `avancement.py`, `smoke_install.py` |
| `.github/` | CI, publication, dependabot |
