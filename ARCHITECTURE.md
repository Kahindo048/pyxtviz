# Architecture du paquet `pyxtviz`

Document de conception du plan ([PLAN.md](PLAN.md)). Il fixe la **structure du paquet**, les **points d'extension**, les **conventions d'API** et les **règles de dépendance et de codage**. Il s'inspire de l'architecture de `pyxtpanel` (qui a fait ses preuves : 3 500 tests, CI verte, version publiée) et en reprend les principes.

**Statut : PROPOSÉ le 18/11/2026, à relire et valider par l'utilisateur (point A.2.2 du plan).** Les décisions déjà prises (paquet séparé, nom `pyxtviz`, travail sur branches) sont dans le tableau du plan. Les choix encore ouverts sont listés en section 12 ; tout amendement est consigné en section 13 avant d'être appliqué.

## 0. Principe directeur : ajouter sans modifier

Le paquet grossira surtout par **ajout** : un graphique, un thème, une palette. Chaque ajout doit être :

1. **un seul fichier** de dessin (plus sa fonction de calcul, son test et sa ligne de galerie), jamais une modification de plusieurs modules existants ;
2. **déclaré par un décorateur** dans un registre, ce qui le rend visible dans l'API, la documentation, `list_kinds()` et les contrôles de complétude ;
3. **indépendant de ses voisins** : un graphique n'importe jamais un autre graphique (contrôlé par import-linter) ;
4. **vérifié par un méta-test** qui refuse l'ajout s'il manque la question posée, la fonction de calcul, le test ou l'entrée de galerie ;
5. **créé par un générateur** (`tools/nouveau.py graphique NOM`) qui produit les fichiers à remplir.

Cinq points d'extension, un même mécanisme (le registre de `pyxtpanel`, réexposé publiquement, bloc B) :

| Point d'extension | Registre | Un ajout = |
|---|---|---|
| Type de graphique | `KINDS` | un fichier dans `kinds/<famille>/` + sa fonction dans `data/<famille>/` |
| Thème | `THEMES` | un fichier dans `style/themes/` |
| Palette | `PALETTES` | une entrée dans `style/palettes.py` |
| Format d'export | `FORMATS` | une entrée dans `api/export.py` |
| Famille de graphiques | dossier | un dossier `kinds/<famille>/` et `data/<famille>/` |

## 1. Place dans l'écosystème

```
 pyxtabond2   pyxthreg   pyxtdpthresh          estimateurs (appellent pyxtpanel ; peuvent appeler pyxtviz)
        \         |         /
         \        |        /
          pyxtpanel  ◄─────────────  pyxtviz  ───►  matplotlib
   données, description, tests         dessin            (dépendance obligatoire de pyxtviz,
   (sans matplotlib)  │                  ▲               jamais de pyxtpanel)
                      └── points d'entrée `pyxtpanel.plot_kinds` ──┘
                          (PanelData.plot(kind) trouve les figures de pyxtviz)
```

* `pyxtviz` **dépend de** `pyxtpanel` (jamais l'inverse au niveau des paquets obligatoires).
* `pyxtpanel` reste **sans matplotlib** ; son extra `plot` devient « installe `pyxtviz` » (point B.1.4), donc `pip install "pyxtpanel[plot]"` et `panel.plot(...)` continuent de marcher.
* `pyxtviz` lit le panel par l'**API publique** de `pyxtpanel` seulement. Ce qui manque est ajouté dans `pyxtpanel` (bloc B), pas contourné ici : voir [docs/CONTRAT_PYXTPANEL.md](docs/CONTRAT_PYXTPANEL.md).

## 2. Arborescence

Disposition « src » comme `pyxtpanel`.

```
pyxtviz/                            racine du dépôt Git
├── pyproject.toml  README.md  LICENSE  NOTICE.md  CHANGELOG.md  CONTRIBUTING.md  CITATION.cff
├── CLAUDE.md  CONTEXTE.md  ARCHITECTURE.md  PLAN.md  CATALOGUE.md  ETAT_DES_LIEUX.md
├── src/pyxtviz/
│   ├── __init__.py                 API publique seulement, noms chargés à la première utilisation (PEP 562)
│   ├── py.typed  plugin.py         plugin.py : l'adaptateur (names, get) exposé par le point d'entrée pyxtpanel.plot_kinds
│   │
│   │   ── COUCHE 0 : fondations ─────────────────────────────────────────────────────────
│   ├── _version.py  _types.py  _errors.py      VizError (dérive de SpecificationError), alias de types
│   │
│   │   ── COUCHE 1 : configuration ──────────────────────────────────────────────────────
│   ├── _config.py                  thème par défaut, langue (délègue à pyxtpanel), seuils (nombre d'unités, de points)
│   │
│   │   ── COUCHE 2 : style (matplotlib importé à la demande) ────────────────────────────
│   ├── style/
│   │   ├── themes/                 paper.py  screen.py  slides.py  dark.py   un thème par fichier
│   │   ├── palettes.py             catégorielles, séquentielles, divergentes ; lisibles par les daltoniens
│   │   ├── labels.py               libellés français et anglais, virgule décimale
│   │   ├── canvas.py               open_canvas(...) : toile, thème, langue, titre, légende (groupe d'options style)
│   │   └── context.py              set_theme(), theme(...) : appliqué dans un contexte, rien dans rcParams global
│   │
│   │   ── COUCHE 3 : calcul (aucun import de matplotlib) ─────────────────────────────────
│   ├── data/
│   │   ├── _common.py              resolve_variables, select_units, resolve_time (groupes d'options variables, units, time), agrégation des grands panels
│   │   ├── _results.py             base des résultats : dataclasses gelées, .to_frame()
│   │   └── structure/  distribution/  relations/  dynamics/  heterogeneity/  events/  diagnostics/
│   │                               une fonction de calcul par graphique : pyxtviz.data.<nom>(panel, ...)
│   │
│   │   ── COUCHE 4 : primitives de dessin ───────────────────────────────────────────────
│   ├── draw/
│   │   ├── labels.py               étiquettes directes (au bout des lignes, sans légende encombrante)
│   │   ├── facets.py               grille de petits multiples, axes partagés
│   │   ├── bands.py                bandes d'incertitude, quantiles
│   │   ├── time_axis.py            axe de temps (dates et entiers), graduations lisibles
│   │   ├── heat.py                 cartes de chaleur, ré-échantillonnage des grandes grilles
│   │   ├── groups.py               couleurs par groupe (option by), au plus 8 colorés, le reste en gris
│   │   ├── points.py               taille, opacité et rastérisation d'un nuage selon son nombre de points ; `draw_cloud` : collection, puis une seule ligne de marqueurs au-delà de 200 000 points
│   │   └── annotate.py             notes (« 12 unités sur 565, graine 0 »), flèches, repères, légende sous l'axe (`legend_below`) ; les titres et notes longs passent à la ligne à la largeur de leur graphique (`style.labels.wrap_to_axes`, méthode privée de matplotlib)
│   │
│   │   ── COUCHE 5 : les graphiques (frères indépendants) ───────────────────────────────
│   ├── kinds/
│   │   ├── _spec.py                VizSpec, @register_kind (vérifie famille, niveau, options, nom ; lie l'appel à la signature), chargement paresseux par listage de dossiers
│   │   ├── _options.py             vocabulaire des quatre groupes d'options (noms, défauts) : lu par le décorateur, le méta-test et le générateur
│   │   └── structure/  distribution/  relations/  dynamics/  heterogeneity/  events/  diagnostics/
│   │                               un graphique par fichier, @register_kind ; appelle data/ puis draw/
│   │
│   │   ── COUCHE 6 : API publique ───────────────────────────────────────────────────────
│   └── api/
│       ├── dispatch.py             plot(panel, kind, **options), list_kinds(), fonctions de premier niveau
│       └── export.py               save_figure (png, pdf, svg), formats de page
│
├── tests/
│   ├── unit/                       un fichier par module, miroir de src/ (calculs exacts)
│   ├── structure/                  contrôle de structure des figures (éléments tracés, étiquettes, limites)
│   ├── contract/                   méta-tests : complétude du registre, bilinguisme, API publique (photographie)
│   ├── integration/                avec pyxtpanel installé : points d'entrée, PanelData.plot
│   └── benchmarks/                 gardes de temps sur les grands panels
├── tools/                          avancement.py  nouveau.py  galerie.py  smoke_install.py  doc.py
├── docs/                           documentation.md, gallery/, CONTRAT_PYXTPANEL.md, MIGRATION_DEPUIS_PYXTPANEL.md, RELEASING.md
└── examples/                       scripts exécutables, testés
```

À ce jour (18/11/2026) existent : le squelette, `_errors.py` (couche 0), `style/` (couche 2 : thèmes, palettes, simulation du daltonisme, étiquettes, toile, export), `data/_common.py`, `data/_summaries.py` (quantiles et intervalles par période, grilles réduites), `data/_correlations.py`, `data/_events.py` (événement de chaque unité et temps relatif, partagés par les figures de la famille `events`), `data/_unit_pairs.py` (corrélations entre unités et statistique CD, partagées par les figures de dépendance) et `data/_results.py` (couche 3), `draw/` (couche 4 : `time_axis`, `labels`, `facets`, `annotate`, `bands`, `heat`, `groups`, `points`), `kinds/_spec.py` et `kinds/_options.py` (couche 5) et **les 8 figures migrées** de `pyxtpanel` (`lines`, `transition` en `dynamics` ; `distribution` ; `scatter` en `relations` ; `attrition`, `balance_cost`, `participation`, `states` en `structure`), chacune avec son calcul `pyxtviz.data.<nom>`.

Deux précisions apprises à l'usage : le dossier de calcul de la famille `distribution` s'appelle `data/distributions/` (un paquet `data.distribution` masquerait la fonction `data.distribution`) ; une figure qui montre le résultat d'une analyse de `pyxtpanel` (`attrition`, `balance_cost`, `transition`) appelle cette méthode publique de `PanelData` et refuse un panel qui n'en est pas un, le protocole d'extension ne la promettant pas.

## 3. Couches et règles de dépendance

Une couche n'importe que des couches **inférieures** (import-linter, contrat `layers`) :

| Couche | Contenu | Peut importer |
|---|---|---|
| 6 | `api/`, `plugin.py` | 5 à 0 |
| 5 | `kinds/` (frères indépendants) | 4 à 0 |
| 4 | `draw/` | 3 à 0, matplotlib |
| 3 | `data/` (**jamais matplotlib**) | 1, 0, `pyxtpanel` (API publique), numpy, pandas, scipy |
| 2 | `style/` | 1, 0, matplotlib (à la demande) |
| 1 | `_config.py` | 0 |
| 0 | `_version`, `_types`, `_errors` | `pyxtpanel` (erreurs, types) |

Contrats import-linter supplémentaires :

* **`data/` n'importe jamais matplotlib** (contrat `forbidden`) : le calcul reste testable sans écran et réutilisable avec une autre bibliothèque de dessin.
* **Les graphiques sont indépendants** : aucun module de `kinds/` n'en importe un autre (contrat `independence`, généré par `tools/` à partir du registre).
* **Seule l'API publique de `pyxtpanel`** est importée (contrat `forbidden` sur les modules privés `pyxtpanel._*`, `pyxtpanel.panel.*`, etc., une fois le module public du bloc B publié).

## 4. Le contrat avec `pyxtpanel`

Résumé ; le détail est dans [docs/CONTRAT_PYXTPANEL.md](docs/CONTRAT_PYXTPANEL.md).

**Ce que `pyxtviz` lit** : un panel déclaré (`PanelData` ou tout objet qui respecte `PanelLike`) : ses données par variable, l'identifiant et le temps, le calendrier (valeurs et dates des périodes), les limites des unités, les libellés des unités ; et les **résultats** des fonctions de `pyxtpanel` (`xtsum`, `xtcorr`, `gap_types`, `usable_equations`, `event_time`, `TestResult.details`…). `pyxtviz` ne recalcule pas ce que `pyxtpanel` calcule déjà.

**Ce que `pyxtpanel` offre à `pyxtviz`** (bloc B) : un module public d'extension (registre, messages français et anglais, options, erreurs) et la découverte des figures par **point d'entrée** :

```toml
# pyproject.toml de pyxtviz
[project.entry-points."pyxtpanel.plot_kinds"]
pyxtviz = "pyxtviz.plugin:KINDS"
```

`pyxtpanel.plot.plot(panel, kind, **options)` cherche le type dans les paquets installés qui déclarent ce groupe, puis appelle la fonction trouvée. Si rien n'est installé, l'erreur dit « installez pyxtviz ». La forme exacte est à figer en B.1.3 ; côté `pyxtviz`, l'objet déclaré est un **adaptateur** à `names()` (listage des dossiers, rien n'est importé) et `get(nom)` (importe le seul module demandé), parce que le `Registry` brut ne listerait que les types déjà importés (conception validée le 18/11/2026).

**Compatibilité** : `pyxtviz` déclare `pyxtpanel>=X` (X = première version qui contient le contrat) ; la CI teste la version minimale, la dernière et la branche en cours de `pyxtpanel`.

## 5. API publique

### 5.1 Deux niveaux, comme seaborn

| Niveau | Dessine | Accepte `ax=` | Renvoie | Exemples |
|---|---|---|---|---|
| **axes** | un graphique dans un seul `Axes` | oui | `matplotlib.axes.Axes` | `spaghetti`, `period_summary`, `lag_scatter`, `heatmap_unit_time` |
| **figure** | plusieurs panneaux composés | non (accepte `figsize`) | `matplotlib.figure.Figure` | `pairplot`, `small_multiples`, `corr_heatmap`, `scatter` (between et within) |

Le niveau de chaque type est dans son `VizSpec.level`. L'utilisateur reprend **toujours** la main sur ce qui est renvoyé : `ax.set_title(...)`, `fig.axes[1].set_xlim(...)`, `fig.savefig(...)`. Rien n'est caché dans un objet maison.

### 5.2 Trois façons d'appeler le même graphique

```python
import pyxtviz as xv

xv.pairplot(panel, ["gdp", "invest"])  # 1. fonction de premier niveau (chargée à la demande)
xv.plot(
    panel, "pairplot", variables=["gdp"]
)  # 2. par le nom (utile pour une boucle ou une liste de noms)
panel.plot("pairplot", variables=["gdp"])  # 3. méthode de PanelData (via le point d'entrée)
data = xv.data.pairplot(panel, ["gdp", "invest"])  # le calcul seul : un tableau typé, sans dessin
```

### 5.3 Vocabulaire commun des options

Les mêmes noms, le même sens, dans tous les graphiques où ils ont un sens. Quatre petits résolveurs, un par groupe d'options (`variables`, `units`, `time` dans `data/_common.py` ; `style` par `open_canvas` dans `style/canvas.py`), les résolvent et les valident, chacun dans la couche où il peut vivre (conception validée le 18/11/2026 : [docs/CONCEPTION_NOYAU.md](docs/CONCEPTION_NOYAU.md)). Chaque graphique écrit ses options dans sa signature ; un méta-test vérifie qu'elles correspondent aux groupes déclarés dans son `VizSpec`. Un argument manquant ou inconnu donne, **que l'appel passe par `plot`, par la fonction directe ou par `panel.plot`**, une erreur bilingue (`VizError`) qui liste ce que le graphique accepte (comme `run_test` dans `pyxtpanel`), jamais un `TypeError` brut.

| Option | Sens | Défaut |
|---|---|---|
| `variable`, `variables`, `x`, `y` | variables tracées | choix automatique si omis (voir 5.4) |
| `by` | variable de groupe (couleur, panneaux ou comparaison) | aucune |
| `units` | unités affichées : liste, entier (nombre), `"random"`, `"top"`, `"bottom"`, `"most_varying"` | échantillon (5.4) |
| `highlight` | unités mises en avant (toujours incluses, couleur d'accent) | aucune |
| `sample` | nombre maximal d'unités dessinées | propre à chaque graphique, documenté |
| `seed` | graine de l'échantillon (reproductible) | 0 |
| `time` | fenêtre de périodes `(début, fin)` ou liste | tout |
| `ax` | axes de l'utilisateur (niveau axes) | nouvel axes |
| `figsize` | taille (niveau figure) | selon le thème |
| `lang` | `"en"` ou `"fr"` (libellés, décimale) | option globale de `pyxtpanel` |
| `theme` | `"paper"`, `"screen"`, `"slides"`, `"dark"` ou un objet thème | thème courant |
| `palette` | nom de palette ou liste de couleurs | selon le thème |
| `title` | titre (`None` = automatique, `""` = aucun) | automatique |
| `legend` | afficher ou non la légende (sinon étiquettes directes) | automatique |

`lines` existe déjà avec `n_units`, `units`, `seed` et `highlight` : sa migration (D.1.2) aligne `n_units` sur `sample` en gardant l'ancien nom comme alias.

### 5.4 Valeurs par défaut intelligentes

* **Variables** : si l'utilisateur n'en donne pas, les colonnes numériques qui varient (pas les constantes), 5 au plus pour une matrice de graphiques, avec un avertissement qui dit lesquelles ont été prises.
* **Unités** : au-delà de `sample`, un échantillon **reproductible** (`seed`), les unités de `highlight` toujours incluses, et une note discrète sur le graphique (« 12 unités sur 565, graine 0 »).
* **Temps** : dates formatées de façon concise, entiers sans décimales, périodes manquantes laissées en trou (jamais reliées).
* **Langue et décimale** : libellés dans la langue choisie, virgule décimale en français.
* **Grands panels** : voir la section 8.

## 6. Calcul et dessin séparés

Chaque graphique est **deux fonctions** :

```python
# src/pyxtviz/data/dynamics/period_summary.py          (couche 3, sans matplotlib)
@dataclass(frozen=True)
class PeriodSummaryData(VizData):
    period: np.ndarray; mean: np.ndarray; median: np.ndarray; lower: np.ndarray; upper: np.ndarray
    def to_frame(self) -> pd.DataFrame: ...

def period_summary(panel, variable, *, quantiles=(0.1, 0.9), time=None) -> PeriodSummaryData: ...

# src/pyxtviz/kinds/dynamics/period_summary.py          (couche 5, dessin)
@register_kind("period_summary", VizSpec(family="dynamics", level="axes", question="…", ...))
def plot_period_summary(panel, variable, *, ax=None, **opts) -> Axes:
    d = data.period_summary(panel, variable, ...)
    ...
```

Ce découpage donne : un calcul **testable exactement** (contre `pyxtpanel`, pandas ou Stata) ; un dessin **testable par sa structure** ; la possibilité pour l'utilisateur de refaire le même graphique avec une autre bibliothèque (plotly, altair) à partir du tableau ; et la préservation du principe de `pyxtpanel` : « toute sortie qui a un équivalent est comparée ».

## 7. Style, thèmes, langue, export

* **Thème « paper »** (celui de `pyxtdpthresh` et de `pyxtpanel`) : texte Latin Modern pour s'accorder à un document LaTeX, figures de 6,27 pouces (largeur de texte A4 avec marges de 1 pouce) à l'échelle 1, marques fines à bord blanc, étiquettes directes plutôt que légendes, grille légère, pas de bord haut et droit, palette dont les deux premières couleurs (bleu `#2a78d6`, orange `#eb6834`) portent le contraste, puis aqua `#1baf7a` et gris. Les autres thèmes (`screen`, `slides`, `dark`) changent tailles, polices, fond et contraste.
* **Thèmes supplémentaires (choisis le 18/11/2026, points C.3.5 et C.3.6)** : en plus des quatre ci-dessus, six thèmes, un fichier chacun dans `style/themes/` : `mono` (noir et blanc : niveaux de gris, styles de trait, marqueurs, hachures), `accessible` (daltonisme : palette Okabe-Ito, couleurs à vérifier à la source avant de coder, marqueurs redondants avec la couleur), `poster` (polices et marques agrandies), `minimal` (sans grille, étiquettes directes, une couleur d'accent), `press` (grille horizontale seule, titre à gauche), `ggplot` (fond gris, grille blanche). Dix thèmes au total. Écartés pour l'instant : `high_contrast` (fusionné dans `accessible`), `notebook`, `stata`. Seul `paper` cherche Latin Modern ; les autres utilisent la police par défaut de matplotlib (aucune police livrée).
* **Rien ne fuit dans les réglages globaux de matplotlib** : le thème s'applique dans un contexte (`with theme("paper"): ...`) ou par `set_theme`, qui ne modifie que l'état de `pyxtviz`.
* **Palettes** : catégorielles (jusqu'à 8 couleurs distinctes pour daltoniens), séquentielles, divergentes ; un contrôle automatique simule les trois formes de daltonisme (point L.3.5).
* **Libellés** : catalogue français et anglais enregistré dans l'i18n de `pyxtpanel` (point C.3.3) ; chaque graphique a ses libellés dans les deux langues, vérifiés par un méta-test.
* **Export** : `save_figure` (png, pdf, svg) et formats de page (colonne, pleine largeur, diapositive).

## 8. Grands panels

Cible mesurée : 100 000 unités × 10 périodes (1 million de lignes) sans figure illisible ni attente de plusieurs secondes (garde L.3.3). Stratégie, **par type de graphique** et déclarée dans son `VizSpec` :

| Type de graphique | Au-delà du seuil |
|---|---|
| Lignes (une par unité) | échantillon reproductible + bande de quantiles pour l'ensemble |
| Nuages de points | `hexbin` ou densité, sinon points rastérisés avec transparence |
| Cartes de chaleur unités × périodes | agrégation par blocs vers une grille d'au plus 1 000 × 1 000 cellules |
| Distributions | histogrammes et quantiles calculés par `numpy` (pas de tracé point par point) |
| Petits multiples | nombre de panneaux plafonné (`sample`), avec les unités les plus informatives |

## 9. Tests

| Niveau | Quoi | Comment |
|---|---|---|
| **Calcul** (`data/`) | les nombres tracés | exacts : comparés aux sorties de `pyxtpanel`, à pandas, à une implémentation indépendante ou à Stata quand un équivalent existe ; cas aux limites (une unité, une période, tout manquant, constantes) |
| **Structure** | le dessin | nombre de lignes, barres ou cellules, textes des axes et des titres, limites, présence de la note d'échantillonnage ; **jamais de comparaison de pixels** (fragile d'une version de matplotlib à l'autre) |
| **Méta-test** | tout le registre | chaque type est dessiné sur 3 panels (cylindré, déséquilibré avec trous, grand), en français et en anglais, avec `ax=` fourni, sans erreur ni fenêtre ; chaque type a sa question, sa fonction de calcul, son test et son entrée de galerie |
| **Intégration** | avec `pyxtpanel` installé | le point d'entrée, `PanelData.plot`, les huit types migrés à l'identique |
| **Performance** | grands panels | gardes de temps (comparées à une référence calculée dans le même processus) |
| **Matrice** | versions | matplotlib (3.7 à la dernière), pandas 2.x et 3.x, `pyxtpanel` (minimum, dernière), Python 3.10 à 3.13, Linux et Windows |

Backend `Agg` partout (aucune fenêtre, aucun écran requis) : `tests/conftest.py` et la variable `MPLBACKEND` de la CI.

## 10. Documentation et galerie

* **Un document unique** `docs/documentation.md` (comme pour `pyxtpanel`) : démarrage, options communes, thèmes, un chapitre par famille, annexes générées depuis le registre ; chaque bloc Python y est exécuté par la suite de tests.
* **Table « quelle question, quel graphique »** générée depuis `VizSpec.question` (comme le guide des tests de `pyxtpanel`).
* **Galerie** générée par `python -m tools.galerie` à partir d'un panel simulé reproductible : une image et **la ligne de code** qui la produit, pour chaque type. C'est la vitrine du paquet : elle doit être belle et fidèle.

## 11. Versions et compatibilité

* Versionnage sémantique ; 0.x peut changer d'API ; photographie de l'API publique testée (`tests/contract/api_snapshot.json`) comme dans `pyxtpanel`.
* Version visée : une seule publication, la 0.0.1, avec le noyau et les 86 figures (décision du 19/11/2026) ; 1.0 sur décision de l'utilisateur. La 0.1.0 est réservée à une version stable, après plusieurs publications sur PyPI et des retours d'utilisateurs (décision de l'utilisateur, 18/11/2026).
* Dépréciation douce : un nom ou une option change d'abord par un alias avec avertissement, retiré une version mineure plus tard.
* Les paquets d'estimation peuvent appeler `pyxtviz` en **dépendance facultative**.

## 12. Décisions ouvertes

| # | Question | Proposition | Où trancher |
|---|---|---|---|
| 1 | Valeur de retour : `Axes` ou `Figure` directement, ou un petit objet qui les enveloppe (avec `.data`, `.save()`) ? | Les objets matplotlib directement (contrôle total, aucune magie) ; les données par `pyxtviz.data` | C.2.2 |
| 2 | Moteur interactif (plotly) : quand, et comment ? | Après la 0.3 ; la séparation calcul et dessin le permet sans rien casser | A.2.3 |
| 3 | Interopérabilité avec seaborn | Aucune dépendance ; les `Axes` renvoyés permettent de mélanger | C.2.2 |
| 4 | Forme exacte du point d'entrée (objet registre ou fonction `draw`) | Objet à `names()` et `get()` (côté `pyxtviz` : un adaptateur paresseux, voir section 4) ; forme figée et réalisée dans `pyxtpanel` `dev/0.0.3` le 18/11/2026 (`docs/CONTRAT_PYXTPANEL.md`, section 4) | B.1.3 (fait) |
| 5 | Noms de premier niveau qui entrent en collision (`distribution`, `lines`…) avec des noms de `pyxtpanel` | Espace de noms `pyxtviz.` ; pas de `from pyxtviz import *` | C.1.2 |
| 6 | Licence des polices (Latin Modern) livrées ou non | Comme `pyxtpanel` : polices cherchées sur la machine, repli sur la police par défaut | C.3.1 |

## 13. Journal des amendements

* **18/11/2026** : création du document (proposition), à partir de la discussion « paquet séparé ou module interne » ; décisions du jour : paquet séparé `pyxtviz`, travail sur branches.
* **18/11/2026 (2)** : (a) l'utilisateur demande 5 à 10 **thèmes visuels supplémentaires**, à choisir ensemble : le point d'extension `THEMES` (section 0) les accueille déjà (un fichier par thème) ; choix en C.3.5 (fait le même jour : 6 thèmes, voir section 7), réalisation en C.3.6. (b) L'audit B.1.1 réduit le contrat avec `pyxtpanel` à 7 éléments (voir `docs/CONTRAT_PYXTPANEL.md`, section 3.1) : `panel.layout` est abandonné (déjà couvert par `panel.arrays`), le calendrier public et un lecteur de termes triés sont les seuls manques côté panel. (c) La vérification A.3.2 corrige l'argument de l'état des lieux : `expdpy` couvre déjà une partie des graphiques de base ; le message de `pyxtviz` est la qualité, la décomposition global-entre-au-sein, les diagnostics, les grands panels, le français et le contrôle matplotlib, pas l'exclusivité.
* **18/11/2026 (3), VALIDÉ par l'utilisateur et appliqué** (« je garde tes recommandations », neuf décisions de la section 6 de [docs/CONCEPTION_NOYAU.md](docs/CONCEPTION_NOYAU.md)) : la section 5.3 (quatre résolveurs rangés par couche au lieu d'une fonction unique `api/options.py`, supprimée de l'arborescence), l'arborescence (`data/_common.py` porte `resolve_variables`, `select_units`, `resolve_time` ; `style/canvas.py` porte `open_canvas` ; `kinds/_options.py` porte le vocabulaire des groupes ; `kinds/_spec.py` porte le décorateur et le chargement paresseux), la section 4 (le point d'entrée expose un adaptateur, pas le `Registry` brut) et `VizError` (dérive de `SpecificationError`, pas de `PyxtpanelError` directement, pour garder la compatibilité de `panel.plot`). Les sections 5.1 et 5.3 gardent leur contenu, sauf ce qui est dit ci-dessus.
