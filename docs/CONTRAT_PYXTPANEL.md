# Contrat entre `pyxtviz` et `pyxtpanel`

Ce document définit ce que `pyxtviz` attend de `pyxtpanel` (bloc B du plan). **Les sections 2 et 3 sont le résultat de l'audit B.1.1** (fait le 18/11/2026 par lecture du code de `pyxtpanel` 0.0.1, branche `dev/0.0.3` ; **rien n'a été exécuté ni modifié dans `pyxtpanel`**). La forme de B.1.2 a été **validée par l'utilisateur le 18/11/2026** (section 3.2) ; les sections 4 à 6 (point d'entrée, versions) restent des propositions, à valider avant B.1.3. Tout le travail de ce bloc se fait **dans le dépôt `pyxtpanel`**, sur une branche `dev/0.0.3`, jamais directement sur `main`.

## 1. Principe

`pyxtviz` n'utilise **que l'API publique** de `pyxtpanel`. Si un besoin n'y est pas, on l'ajoute à `pyxtpanel` de façon générale et documentée, puis `pyxtviz` s'en sert ; on ne va pas lire un attribut privé (`_registry`, `_i18n`…) par commodité. Raisons : `pyxtpanel` est la fondation de quatre paquets ; son API est protégée par une photographie testée (`tests/contract/api_snapshot.json`) ; un contournement ici casserait silencieusement à la prochaine version de la fondation.

**Définition de « public »** retenue pour l'audit : ce qui figure dans la photographie de l'API (`names`, `functions`, `panel_data_methods`, `panel_arrays_fields`), plus `pyxtpanel.contract` (`CONTRACT_VERSION`, `PanelArrays`). Un attribut documenté dans une docstring mais absent de la photographie est classé « **documenté, non protégé** » : il marche, mais rien n'empêche un changement.

## 2. Audit : ce que le module `plot/` lit de la fondation

Source : relecture de `src/pyxtpanel/plot/` (`_spec.py`, `_data.py`, `style.py`, `kinds/*.py`), de `panel/base.py`, `panel/index.py`, `panel/arrays.py`, `time/axis.py`, `ops/frame.py`, `_registry.py`, `_i18n/__init__.py`, `_config.py`, `api/functions.py` (`PanelLike`) et de la photographie de l'API.

### 2.1 Le panel

| Ce que la figure lit | Où | Statut | Remplacement public, ou action |
|---|---|---|---|
| `panel.n_units`, `n_obs`, `n_periods`, `delta`, `counts`, `unit_labels`, `t_min`, `t_max`, `id_name`, `time_name` | `lines`, `attrition`, `states`… | **public** (propriétés de `PanelBase` ; `id_name`, `time_name`, `n_units`, `n_obs`, `arrays` sont dans `PanelLike`) | rien |
| `panel.index.offsets`, `.unit`, `.rank`, `.unit_labels`, `.source_row` (≈ 20 lectures : `lines`, `participation`, `states`, `scatter`, `distribution`, `attrition`, `_data.py`) | `panel.index` | **documenté, non protégé** (champ de `PanelBase`, absent de `PanelLike` et de la photographie) | **déjà couvert par `panel.arrays(colonnes)`**, public et versionné : `offsets`, `unit_labels`, `unit_of_row` (= `index.unit`), `time_index` (= `index.rank`), `source_row`, `valid`, `delta`. Aucun ajout nécessaire pour ces cinq lectures : seule la reprise du code (D.1.2) change. |
| `panel.axis.freq`, `.values(rangs)`, `.datetimes(rangs)`, `.labels(rangs)` (≈ 8 lectures : `lines`, `attrition`, `participation`, `states`, `_data.time_values`) | `panel.axis` (classe `TimeAxis`) | **documenté, non protégé** ; **rien d'équivalent dans le contrat de tableaux** : `time_index` donne des rangs, pas des dates | **À RENDRE PUBLIC** (voir 2.4 : le seul vrai manque côté panel) |
| `panel.frame.columns` (test d'existence d'une colonne dans `term_columns`) | `ops/frame.py` | interne à `term_columns` | non utilisé directement par `plot/` |

### 2.2 Les colonnes et les opérateurs

| Ce que la figure lit | Statut | Remplacement public, ou action |
|---|---|---|
| `ops.frame.term_columns(panel, "L.x")` : tableau `(n_obs, k)` trié, pour un nom **ou un terme Stata** (`lines`, `scatter`, `distribution`) | **privé** (module interne) | `panel.arrays([...])` ne lit que des **colonnes** du cadre, pas des termes ; `panel.operate(termes)` est public mais renvoie un `DataFrame` dans l'ordre du cadre déclaré, pas l'ordre trié. Contournement possible : `operate` puis réordonner par `arrays.source_row`, ce qui est lourd et se répète dans chaque graphique. **À RENDRE PUBLIC** : un lecteur de termes (2.4, besoin n° 2) |
| `panel.arrays.sorted_columns(panel, [var])` (`states`, `_data`) | **privé** | `panel.arrays([var]).values[:, 0]` : public, équivalent (même tri, mêmes `NaN`) |
| `describe.corr.unit_means(unit, n, x)` (`scatter`) | **privé** | dix lignes de `numpy.bincount` ; à **recopier** dans `pyxtviz.data._common` (pas un besoin de la fondation) |
| `panel.between(...)`, `panel.within(...)`, `group_mean`, `lag`, `diff`… | **public** (méthodes de `PanelData`) | rien |

### 2.3 Les résultats de calcul

| Import actuel | Statut | Remplacement public |
|---|---|---|
| `describe.trans.xttrans`, `describe.attrition.attrition`, `explore.balance.balance_cost` | modules internes, mais **les mêmes fonctions sont publiques** (`pyxtpanel.xttrans`, `.attrition`, `.balance_cost` et méthodes de `PanelData`) | utiliser les fonctions publiques ; **à vérifier en D.1.2 que le type de retour est identique** (non vérifié par l'audit) |
| `xtsum`, `xtcorr`, `gap_types`, `usable_equations`, `spells`, `event_time`, `within_outliers`, `level_shifts`, `missing_report`, `autocorr`, `TestResult`, `run_test`, `list_tests` | **publics** | rien (besoins des vagues 1 à 3, non audités ici faute de code existant) |

### 2.4 Résultat : les seuls vrais manques côté panel

1. **Le calendrier** (`axis.freq`, `values`, `datetimes`, `labels`) : indispensable à tout axe de temps, donc à presque tous les graphiques. Aujourd'hui `TimeAxis` est atteignable par `panel.axis` mais ni protégé ni dans `PanelLike`.
2. **Un lecteur de variables ou termes** (`"L.x"`, `"D.x"`) qui renvoie le tableau trié : sert à `lines`, `scatter`, `distribution` et servira à `lag_scatter`, `growth_distribution`, `cross_corr`…

Tout le reste (index, offsets, étiquettes, rangs, colonnes triées) est **déjà couvert** par `panel.arrays(...)` et les propriétés publiques.

## 3. Audit : ce que `plot/` utilise de l'infrastructure

| Import actuel | Fréquence | Statut | Action |
|---|---:|---|---|
| `pyxtpanel._i18n.register`, `.message` (+ `all_keys`, `has_language`, `fields_of` pour les méta-tests de bilinguisme) | 9 modules | **privé** | **À RENDRE PUBLIC** |
| `pyxtpanel._registry.Registry` | 1 (`_spec.py`) | **privé** | **À RENDRE PUBLIC** |
| `pyxtpanel._types` : `Lang`, `FloatArray`, `IntArray` | 9 modules | **privé** | **À RENDRE PUBLIC** (types seulement) |
| `pyxtpanel._signature.reason`, `.accepted` (messages d'erreur d'un appel mal formé ; ajouté dans la 0.0.2 (commitée, publiée par tag) avec le correctif du `TypeError` brut de `plot("states")`) | 1 | **privé, nouveau** | **À RENDRE PUBLIC** (le dispatcher de `pyxtviz` en a besoin, voir C.2.1) ou recopier ; à trancher en B.1.2 |
| `pyxtpanel._config.get_options` | 1 | privé, **mais public sous un autre chemin** (`pyxtpanel.get_options`, dans la photographie) | utiliser `pyxtpanel.get_options()` : aucun ajout |
| `pyxtpanel._errors.SpecificationError` (et les autres) | 4 | privé, **mais public** (`pyxtpanel.SpecificationError`…) | utiliser le chemin public : aucun ajout |
| `pyxtpanel.panel.base.PanelBase` (annotations de type, 10 modules) | 10 | interne | annoter avec `pyxtpanel.PanelData` ou `PanelLike`. **`PanelLike` est trop étroit** (pas de calendrier) : l'élargir (2.4, besoin n° 1) |
| `pyxtpanel.plot.style.latin_modern`, `rc_params`, `save_figure`… | — | code du module `plot/` lui-même | **migré dans `pyxtviz`** (D.1.2), pas un besoin de la fondation |

### 3.1 Bilan : ce que le bloc B doit livrer (et rien de plus)

| # | À rendre public dans `pyxtpanel` | Forme proposée |
|---|---|---|
| 1 | Calendrier (`freq`, `values`, `datetimes`, `labels`) | propriété publique `panel.calendar` (même objet que `panel.axis`, documenté, dans la photographie et dans `PanelLike`) |
| 2 | Lecteur de variables et de termes triés | `panel.term_arrays(items)` → `(noms, tableau trié)` (même comportement que `term_columns`), dans la photographie |
| 3 | Registre | `pyxtpanel.extend.Registry` |
| 4 | Messages français et anglais | `pyxtpanel.extend.register_messages`, `message`, `all_keys`, `has_language`, `fields_of` |
| 5 | Types | `pyxtpanel.extend.Lang`, `FloatArray`, `IntArray` |
| 6 | Messages d'un appel mal formé | `pyxtpanel.extend.call_error_reason`, `accepted_arguments` (ou copie dans `pyxtviz` : à trancher) |
| 7 | Version du contrat | `pyxtpanel.extend.EXTEND_VERSION = 1` |

### 3.2 Forme validée de B.1.2 (validée par l'utilisateur le 18/11/2026, « je valide » : les six recommandations ci-dessous)

Tout est **additif** : aucun nom existant ne change, `CONTRACT_VERSION` reste à 1, les 8 figures de `pyxtpanel` restent telles quelles.

| # | Décision | Forme retenue |
|---|---|---|
| 1 | Module | `pyxtpanel.extend` (public, couche haute d'import-linter comme `pyxtpanel.contract`) |
| 2 | Calendrier | objet dédié en lecture seule `panel.calendar` devant `TimeAxis` (qui garde ses méthodes internes) : `kind`, `freq`, `delta`, `n_steps`, `values(positions)`, `datetimes(positions)`, `labels(positions)`, `positions_of(values)` ; `positions` = `PanelArrays.time_index` (vérifié : `arrays.py:246`) ; `datetimes` sur un axe entier lève une `TimeAxisError` bilingue (aujourd'hui un `assert` dans `TimeAxis.datetimes`) |
| 3 | Lecture de termes | **nouvelle méthode** `panel.term_arrays(items)` qui renvoie le **même objet `PanelArrays`** (noms canoniques dans `columns`) ; `arrays` n'est pas modifié ; pas d'option `where` (sa sémantique avec les retards serait ambiguë) |
| 4 | `PanelLike` | **non élargi** (il sert à des `isinstance`) ; nouveau protocole `ExtendedPanelLike` (`PanelLike` + `calendar` + `term_arrays`) dans `extend` |
| 5 | Messages d'appel mal formé | **publics** : `call_reason(signature, error)` et `call_arguments(signature)` (= `_signature.reason` et `.accepted`) |
| 6 | Noms | `register_messages` (pas `register`), `message`, `message_keys`, `has_language`, `message_fields` |

Surface de `pyxtpanel.extend` : `EXTEND_VERSION = 1`, `Registry`, les cinq fonctions de messages, `Lang`, `LANGUAGES`, `FloatArray`, `IntArray`, `BoolArray`, `call_reason`, `call_arguments`, `ExtendedPanelLike`.

**À savoir** : (a) la photographie actuelle (`tools/snapshot_api.py`) ne relève que les fonctions, les méthodes de `PanelData` (`inspect.isfunction`, donc **pas les propriétés**) et les champs de `PanelArrays` ; elle doit être étendue (sections `extend` et `calendar`, propriétés de `PanelData`), sinon `panel.calendar` ne serait pas protégé ; (b) les messages de `pyxtviz` ont leur propre préfixe (`viz.`) et leur propre méta-test de bilinguisme ; (c) le test de bilinguisme de `pyxtpanel` ne parcourt que ses modules.

**Preuves exigées avant de cocher B.1.2** : chaque réexport est le même objet que l'interne ; `calendar` donne les mêmes résultats que `axis` sur un panel entier, daté et `Period` avec trous ; `term_arrays(["x"]).values` égale `arrays(["x"]).values`, et `term_arrays(["x", "L.x", "D.x"])` égale `operate` réordonné par `source_row` ; `import pyxtpanel.extend` n'importe pas matplotlib ; la suite de `pyxtpanel`, la photographie et import-linter restent verts.

**Réalisation (18/11/2026)** : faite sur la branche `dev/0.0.3` de `pyxtpanel`, créée à partir de `main` après la publication de la 0.0.2 (qui a servi de base). La forme est celle ci-dessus, avec ces précisions : `Calendar` vit dans `pyxtpanel/time/calendar.py` et `panel.calendar` est une propriété de `PanelBase` ; `term_arrays` est une méthode de `PanelData` (et non de `PanelBase`, car `ops` est au-dessus de `panel` dans les couches d'import-linter) ; `ExtendedPanelLike` est défini sans hériter de `PanelLike`, pour que `import pyxtpanel.extend` n'importe pas l'API entière. L'utilisateur a validé `panel.calendar` à la place de `panel.layout` (« layout = calendar »).

Ce qui **ne** change **pas** : `panel.arrays`, `PanelArrays`, `CONTRACT_VERSION`, les fonctions de description et de test, les erreurs, `get_options`/`set_options`. Les propositions du premier jet de ce document qui sont **abandonnées** par l'audit : un objet `panel.layout` (déjà couvert par `panel.arrays`), et `panel.unit_labels` « à confirmer » (confirmé : public).

**Limites de l'audit** : fait par lecture, sans exécuter `pyxtpanel` ; il ne couvre que ce que les 8 figures existantes lisent. Les besoins des 78 graphiques à venir (par exemple lire des résidus ou des valeurs ajustées passés par l'utilisateur, `K.1.3`) pourront ajouter des points ; chaque graphique le vérifie à son tour.

## 4. Découverte des figures : le point d'entrée

*(Forme validée par l'utilisateur le 18/11/2026 et réalisée dans `pyxtpanel` `dev/0.0.3`, B.1.3.)*

`PanelData.plot(kind, **options)` et `pyxtpanel.plot.plot(panel, kind, **options)` trouvent les graphiques de `pyxtviz` sans que `pyxtpanel` l'importe : groupe de points d'entrée Python `pyxtpanel.plot_kinds`, dont la cible est un objet à `names()` et `get(name)` (le registre brut de `pyxtviz` ne conviendrait pas, voir `docs/CONCEPTION_NOYAU.md` : il ne listerait que les types déjà importés ; `pyxtviz` expose donc un adaptateur).

```toml
# pyproject.toml de pyxtviz (point C.1.3)
[project.entry-points."pyxtpanel.plot_kinds"]
pyxtviz = "pyxtviz.plugin:KINDS"
```

Les cinq règles retenues, implémentées dans `pyxtpanel/plot/_plugins.py` :

1. **Paresseux** : rien n'est cherché tant que le type demandé n'est pas un type propre à `pyxtpanel` ; `import pyxtpanel` et les 8 figures actuelles ne paient rien.
2. **Les types propres de `pyxtpanel` gagnent** si un plugin déclare le même nom.
3. **Entre plugins**, le point d'entrée dont le *nom* vient en premier (ordre alphabétique) gagne, sans avertissement (choix de réalisation, à rouvrir si deux paquets se disputent un nom).
4. **Un plugin cassé** ne casse jamais les figures propres ; il lève une `PyxtpanelError` claire (clé `plot.plugin_broken`, dans la langue de l'appel) seulement si le type demandé n'a été trouvé nulle part ailleurs.
5. **Test sans vrai paquet** : faux points d'entrée injectés (14 tests dans `tests/plot/test_plugins.py`).

À savoir pour `pyxtviz` : (a) l'appel est vérifié contre la signature de la fonction du plugin, comme pour les types propres (clé `plot.bad_call`) ; (b) la fonction reçoit `panel` en premier, puis les options ; (c) un type inconnu est une `SpecificationError` qui liste les types propres et ceux des plugins, et nomme `pyxtviz` si aucun paquet ne fournit de types (clés `plot.unknown_kind` et `plot.unknown_kind_install`, qui remplacent `registry.unknown` pour cette erreur) ; (d) la découverte est mise en cache pour la durée du processus.

**Vérifié** : par des stubs, et par une vraie découverte `importlib.metadata` avec un faux paquet (un dossier `.dist-info` temporaire, rien d'installé). **Côté `pyxtviz` (C.1.3, 18/11/2026)** : `pyxtviz.plugin.KINDS` est cet objet ; sa fonction `get` rend une fonction `f(panel, **options)` sans contrainte de signature (règle (a) ci-dessus), qui passe par la figure décorée. Vérifié avec le vrai `pyxtpanel` `dev/0.0.3` et la vraie installation de `pyxtviz` : le message d'un appel mal formé est le même par `panel.plot`, `pyxtviz.plot` et `pyxtviz.<figure>`. **Pas encore vérifié** : avec une vraie figure (aucune n'existe).

## 5. Versions

* `pyxtviz` déclare `pyxtpanel>=X`, **X = la première version qui contient le contrat** (la 0.0.3, la 0.0.2 ne le contient pas). Tant que cette version n'est pas publiée, `pyxtviz` ne peut pas être publié avec ses figures (point D.2.1 `après` B.1.4).
* `pyproject.toml` déclare `pyxtpanel>=0.0.4` depuis le 04/12/2026 : la 0.0.3 apporte le contrat, la 0.0.4 un `level_shifts` assez rapide pour la garde du million de lignes (0,4 s au lieu d'environ 35 s sur 100 000 unités).
* La CI de `pyxtviz` teste `pyxtpanel` en version **minimale**, **dernière** et **branche en cours** (point B.1.6) ; un job de `pyxtpanel` installe `pyxtviz` et dessine un graphique. Écrits le 06/12/2026 (job `minimum` à `pyxtpanel==0.0.4`, job `pyxtpanel-branch` non bloquant, et côté `pyxtpanel` le job `pyxtviz`), pas encore exécutés sur GitHub.

## 6. Ordre de travail

1. **B.1.1** : l'audit. **Fait** (sections 2 et 3).
2. **B.1.2** : **fait le 18/11/2026** dans `pyxtpanel` (branche `dev/0.0.3`) : `pyxtpanel.extend`, `panel.calendar`, `panel.term_arrays`, photographie de l'API étendue, tests (`tests/contract/test_extension_contract.py`), documentation (partie 8.4 de sa documentation), CHANGELOG. Suite complète de `pyxtpanel` : 4449 réussis, 12 ignorés. **Non commité, non publié.**
3. **B.1.3** : **fait le 18/11/2026** : point d'entrée `pyxtpanel.plot_kinds` (section 4).
4. En parallèle, bloc C de `pyxtviz` contre la branche de `pyxtpanel` (`pip install -e ../pyxt/pyxtpanel`).
5. **B.1.4 à B.2.1** : après la publication de `pyxtviz` 0.0.1, l'extra `plot` de `pyxtpanel`, les alias de compatibilité, la publication de `pyxtpanel`.
