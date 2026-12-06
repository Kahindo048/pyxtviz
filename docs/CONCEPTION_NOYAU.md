# Conception du noyau : registre des graphiques et options communes

Points du plan **C.1.1** (registre) et **C.2.1** (options communes), avec ce qui en découle pour C.1.2, C.1.3, C.2.3, C.2.4 et C.5.1.

**Statut : VALIDÉ par l'utilisateur le 18/11/2026** (« je garde tes recommandations » : les neuf décisions de la section 6 sont retenues telles que recommandées) ; proposé le même jour. Les amendements correspondants sont appliqués à ARCHITECTURE.md. **Aucun fichier de code n'a été écrit** : C.1.1 attendait B.1.2, faite le 18/11/2026 sur `dev/0.0.3` de `pyxtpanel`. Les blocs de code ci-dessous sont des **esquisses** pour fixer les noms et les signatures, pas du code livré ni exécuté.

**Dépendance** : C.1.1 a besoin de `pyxtpanel.extend` (B.1.2, forme validée, code pas commencé). Cette conception suppose ce module tel que décrit dans [CONTRAT_PYXTPANEL.md](CONTRAT_PYXTPANEL.md), section 3.2.

## 1. Contraintes relevées dans le code existant

Lues le 18/11/2026 dans `pyxtpanel` (rien exécuté) ; chacune pèse sur la conception.

| # | Constat | Conséquence |
|---|---|---|
| 1 | Les 8 figures renvoient une `Figure`, y compris `lines`, qui bascule en grille de panneaux avec `panels=True` | Les 8 types migrés restent de niveau « figure » (compatibilité : « noms, arguments et rendus inchangés ») ; le niveau « axes » est réservé aux nouveaux |
| 2 | `Registry.get(nom)` appelle `load_all()`, qui **importe tous les sous-modules du paquet** (matplotlib compris) à la première recherche | Pour 86 graphiques, chaque premier `plot(...)` importerait les 86 modules. Le coût n'est **pas mesuré** ; on évite le risque par un chargement paresseux (section 2.3) |
| 3 | `Registry(kind, package=None)` : `load_all()` ne fait rien, mais alors `names()` ne liste que les types **déjà importés** | Le registre ne peut pas, seul, énumérer les types sans les importer : il faut une liste des noms qui n'importe rien (section 2.3) |
| 4 | Le dispatcher actuel lie l'appel à la signature (`signature.bind`) et lève `SpecificationError` avec la clé `plot.bad_call` ; `tests/plot/test_figure_calls.py` l'exige pour chaque type, avec `Arguments of the figure:` et `lang=` dans le message | `VizError` dérive de `SpecificationError` ; la même vérification s'applique à **tout** appel (par `plot(...)` ou directement) |
| 5 | `sample_units` **ignore sans le dire** une étiquette d'unité inconnue (`np.isin`) | Les nouveaux types lèvent une erreur nommant l'unité ; pour une entrée valide, le tirage reste **identique** (même `default_rng(seed).choice`, trié) |
| 6 | `lines` limite sans le dire `highlight` à 3 unités (les 3 couleurs d'accent) | Documenté et signalé par un avertissement au-delà |
| 7 | Le catalogue de messages refuse deux textes différents pour une même clé | Tous les messages de `pyxtviz` ont le préfixe `viz.` |

## 2. Le registre (C.1.1, C.1.2, C.1.3)

### 2.1 `VizSpec` : ce qu'on déclare pour chaque graphique

Un `dataclass` gelé, rempli à côté de la fonction, dans le même fichier (principe « ajouter sans modifier »).

| Champ | Type | Rôle | Remarque |
|---|---|---|---|
| `family` | `Literal["structure", "distribution", "relations", "dynamics", "heterogeneity", "events", "diagnostics"]` | dossier du graphique | **vérifié au décorateur** contre le chemin du module (`kinds/<famille>/<nom>.py`) |
| `level` | `"axes"` ou `"figure"` | ce qui est renvoyé | **vérifié** contre la signature : `axes` ⇔ le paramètre `ax` existe ; `figure` ⇔ `figsize` existe et `ax` n'existe pas |
| `question` | `{"en": ..., "fr": ...}` | la question à laquelle le graphique répond | alimente `list_kinds()` et la table « quelle question, quel graphique » ; bilingue car `lang` est une option de base |
| `summary` | `str` (anglais) | description d'une ligne | reprend `PlotSpec.summary`, pour la compatibilité |
| `wave` | `0, 1, 2, 3` | 0 = migré depuis `pyxtpanel` ; 1 à 3 = vagues du catalogue | sert aux contrôles de publication |
| `options` | tuple de groupes parmi `"variables"`, `"units"`, `"time"`, `"style"` | groupes d'options communes acceptés (section 3) | **vérifié** contre la signature par un méta-test |
| `default_sample` | `int` ou `None` | nombre d'unités dessinées par défaut | documenté par graphique (reprend `n_units=12` de `lines`) |
| `scaling` | `"none"`, `"sample"`, `"hexbin"`, `"aggregate"`, `"quantiles"`, `"facet_cap"` | stratégie pour les grands panels (ARCHITECTURE section 8) | lu par C.2.5 |
| `relies_on` | tuple de `str` | fonctions de `pyxtpanel` utilisées | pour la documentation et le contrat |
| `stata` | `str` ou `None` | commande Stata équivalente | reprend `PlotSpec.stata` |
| `aliases` | `{ancien: nouveau}` | noms d'arguments hérités | ex. `{"n_units": "sample"}` pour `lines` ; **acceptés sans avertissement** tant qu'on est avant la 1.0 |

La **fonction de calcul** n'est pas un champ : par convention, le calcul de `spaghetti` est `pyxtviz.data.spaghetti` (même nom) ; un méta-test le vérifie (« chaque graphique a sa fonction de calcul »).

### 2.2 Le décorateur `@register_kind`

```python
@register_kind(
    "spaghetti",
    VizSpec(
        family="dynamics",
        level="axes",
        question={"en": "What does each unit do over time?", "fr": "Que fait chaque unité ?"},
        summary="All units, a few highlighted, with a median band.",
        wave=1,
        options=("variables", "units", "time", "style"),
        default_sample=12,
        scaling="sample",
        relies_on=("group_mean",),
    ),
)
def spaghetti(
    panel,
    variable,
    *,
    units=None,
    sample=None,
    seed=0,
    highlight=(),
    time=None,
    ax=None,
    lang=None,
    theme=None,
    palette=None,
    title=None,
    legend=None,
): ...
```

Ce que le décorateur fait, **à l'import** (une erreur à ce moment-là est une erreur de programmation, pas d'utilisateur) :

1. refuse un nom qui n'est pas en `snake_case`, ou qui est **réservé** (`plot`, `data`, `list_kinds`, `kind_info`, `set_theme`, `theme`, `save_figure`, noms de sous-modules…), parce que `pyxtviz.<nom>` est une fonction de premier niveau ;
2. contrôle `family` contre le dossier, `level` contre la signature, et `options` contre les paramètres (section 3.5) ;
3. enveloppe la fonction (`functools.wraps`, signature conservée) pour **lier l'appel à la signature avant tout calcul** et lever `VizError` avec `call_reason` et `call_arguments` de `pyxtpanel.extend` : le message est le même que l'appel passe par `xv.plot(...)`, `xv.spaghetti(...)` ou `panel.plot(...)`. Coût : quelques microsecondes par appel (**à mesurer**) ;
4. applique les `aliases` (renomme l'argument avant de lier) ;
5. enregistre dans le registre `KINDS`.

### 2.3 Chargement paresseux (ce qui évite d'importer 86 modules)

Problème : voir les constats 2 et 3. Proposition en trois pièces :

* **`KINDS = Registry("figure kind", package=None)`** : le registre ne charge rien tout seul.
* **Une liste des noms sans importer** : les modules sont `kinds/<famille>/<nom>.py` avec **nom de fichier = nom du type** (vérifié par le méta-test). Lister les fichiers de 7 dossiers (`pkgutil.iter_modules`) donne tous les noms et leur famille, sans importer un seul graphique ni matplotlib. Pas de fichier d'index à maintenir (donc rien à modifier quand on ajoute un graphique).
* **`load_kind(nom)`** importe le seul module demandé, puis appelle `KINDS.get(nom)` ; **`load_all_kinds()`** importe tout (pour `list_kinds(detail=True)`, la documentation et les méta-tests).

Conséquences : `import pyxtviz` reste léger ; `xv.spaghetti` (PEP 562, `__getattr__`) n'importe que `spaghetti` ; `dir(pyxtviz)` et `list_kinds()` (noms seulement) ne coûtent qu'un listage de dossiers ; un nom inconnu lève une erreur qui liste **tous** les noms (pas seulement les déjà chargés).

**Point d'entrée `pyxtpanel.plot_kinds` (C.1.3)** : `pyxtpanel` appellera `names()` et `get(nom)` sur l'objet déclaré. On lui donne un **adaptateur** dans `pyxtviz.plugin` (`names()` = listage de dossiers, `get()` = `load_kind`), pas le `Registry` brut, qui ne listerait que les types déjà importés.

### 2.4 Fonctions publiques (C.1.2)

```python
import pyxtviz as xv

xv.plot(
    panel, "spaghetti", variable="gdp"
)  # dispatcher : même vérification d'appel que la fonction directe
xv.spaghetti(panel, "gdp")  # fonction de premier niveau (paresseuse)
xv.list_kinds(family="dynamics")  # noms (listage de dossiers, rien n'est importé)
xv.kind_info("spaghetti")  # le VizSpec (importe ce seul module)
xv.data.spaghetti(panel, "gdp")  # le calcul seul
```

`__all__` ne contient que le cœur (`plot`, `list_kinds`, `kind_info`, `data`, `__version__`…) : les graphiques n'y sont pas, pour qu'un `from pyxtviz import *` ne masque jamais un nom de `pyxtpanel` (décision ouverte n° 5 d'ARCHITECTURE.md).

## 3. Les options communes (C.2.1)

### 3.1 Quatre groupes, pas une fonction unique

ARCHITECTURE.md section 5.3 prévoyait « une fonction unique (`api/options.py`) ». **Amendement proposé** : quatre petits résolveurs, rangés **selon la couche où ils peuvent vivre** (règle : `data/` n'importe jamais matplotlib, et n'importe pas `api/`).

| Groupe | Options | Résolveur | Couche |
|---|---|---|---|
| `variables` | `variable`, `variables`, `x`, `y`, `by` | `resolve_variables(...)` | 3 (`data/_common.py`) |
| `units` | `units`, `sample`, `seed`, `highlight` | `select_units(...)` | 3 (`data/_common.py`) |
| `time` | `time` | `resolve_time(...)` | 3 (`data/_common.py`) |
| `style` | `ax`, `figsize`, `lang`, `theme`, `palette`, `title`, `legend` | `open_canvas(...)` | 2 et 4 (`style/`, `draw/`) |

Raison : les trois premiers groupes servent aussi à la fonction de calcul publique `pyxtviz.data.<nom>(panel, ...)` (`xv.data.pairplot(panel, [...])`, ARCHITECTURE section 5.2), qui ne doit pas dépendre de matplotlib. Un graphique n'appelle que les résolveurs de ses groupes.

### 3.2 Groupe `variables`

| Option | Sens | Défaut et règles |
|---|---|---|
| `variable` / `variables` / `x` / `y` | colonne ou **terme Stata** (`"D.x"`, `"L2.x"`, comme dans `lines` aujourd'hui) | lues par `panel.term_arrays` (B.1.2). Si `variables` est omis : choix automatique (C.2.4) : colonnes numériques non constantes, 5 au plus, avec un avertissement qui dit lesquelles |
| `by` | variable de groupe | une colonne ; selon le graphique, elle doit être **constante au sein de chaque unité** (déclaré par le graphique, vérifié ici) ; au-delà de 8 groupes, la palette est réutilisée avec un avertissement |

Erreurs : variable absente (avec jusqu'à 3 noms proches proposés), non numérique, constante quand le graphique exige de la variation, `by` qui varie au sein d'une unité.

### 3.3 Groupe `units`

| Option | Sens | Règles |
|---|---|---|
| `units` | `None` (échantillon), une liste d'étiquettes, ou une stratégie : `"random"`, `"top"`, `"bottom"`, `"most_varying"` | liste : exactement ces unités, **erreur si une étiquette est inconnue** (constat 5) ; stratégies : le critère est la variable principale (moyenne par unité pour `top` et `bottom`, variance au sein pour `most_varying`) |
| `sample` | nombre maximal d'unités dessinées | défaut : `default_sample` du graphique ; au plus `n_units` du panel. Remplace `n_units` (alias, section 2.1) |
| `seed` | graine du tirage | défaut 0 ; **algorithme figé** : `default_rng(seed).choice(n_units, size, replace=False)`, trié, comme `sample_units` aujourd'hui : changer de tirage changerait la figure de chaque utilisateur, donc un test le fige |
| `highlight` | unités mises en avant | toujours incluses dans l'échantillon ; au plus 3 en couleur (constat 6) ; au-delà, avertissement et le reste en gris |

Résultat : un objet gelé `UnitSelection` (codes triés, étiquettes, indices des mises en avant, **note** « 12 unités sur 565, graine 0 » sous forme de champs, pas de texte : le texte vient du catalogue de messages dans la langue choisie).

### 3.4 Groupe `time`

`time=(début, fin)` (`None` = ouvert d'un côté) ou liste de périodes, **dans le type des données** (entiers, dates). Résolu par `panel.calendar.positions_of(...)` (B.1.2) en positions sur le calendrier. Erreurs : bornes inversées, fenêtre qui ne contient aucune observation. *À préciser à l'écriture : acceptation de chaînes (`"2005"`, `"2005Q2"`) pour un axe daté.*

### 3.5 Groupe `style` : la toile `Canvas`

`open_canvas(...)` est un gestionnaire de contexte qui regroupe tout ce que `style.py` de `pyxtpanel` fait à la main (`chart_style()`, `new_figure()`, `finish()`) :

```python
with open_canvas(
    "spaghetti",
    level="axes",
    ax=ax,
    lang=lang,
    theme=theme,
    palette=palette,
    title=title,
    legend=legend,
) as cv:
    cv.ax.plot(...)
    return (
        cv.result
    )  # Axes (niveau axes) ou Figure ; virgule décimale en français et titre automatique appliqués
```

Règles (chacune produit une `VizError` bilingue qui dit quoi faire) :

* `ax` donné pour un graphique de **niveau figure** : erreur (« ce graphique compose plusieurs panneaux : utilisez `figsize` ») ;
* `ax` **et** `figsize` ensemble : erreur (`figsize` n'a de sens que si pyxtviz crée la figure) ;
* `lang` : `"en"`, `"fr"` ou `None` (= `pyxtpanel.get_options().lang`), jamais ignoré s'il est invalide ;
* `theme` : nom, objet thème, ou `None` (thème courant) ; appliqué **dans un contexte** `matplotlib.rc_context`, donc rien ne fuit dans `rcParams` ;
* `palette` : nom ou liste de couleurs reconnues par matplotlib ;
* `title` : `None` automatique, `""` aucun, ou un texte ; `legend` : `None` automatique (étiquettes directes si peu de séries), `True`, `False` ;
* **Branchement progressif** : `theme` et `palette` s'appuient sur les registres `THEMES` et `PALETTES` de C.3.1 et C.3.2. Proposition : C.2.1 livre `ax`, `figsize`, `lang`, `title`, `legend` ; la validation de `theme` et `palette` se branche quand C.3.1 et C.3.2 existent (en attendant, le thème « paper » seul).

### 3.6 Signatures explicites, vérifiées

**Décision à prendre** (section 6, n° 1). Proposition : chaque graphique **écrit** ses options dans sa signature (le groupe `style` fait 7 paramètres), plutôt que de les injecter par magie.

* *Pour* : l'utilisateur voit les options et leurs valeurs par défaut dans l'aide et l'autocomplétion ; `inspect.signature` donne exactement ce que les messages d'erreur listent (`call_arguments`) ; le typage est exact.
* *Contre* : une dizaine de lignes répétées par graphique, avec un risque de dérive (un graphique qui écrit `n_units` au lieu de `sample`).
* *Remède* : le générateur `tools.nouveau` (C.4.3) écrit ces lignes ; un **méta-test** vérifie, pour chaque type, que les paramètres de chaque groupe déclaré dans `options` sont présents avec le **même nom et le même défaut**, et qu'aucun paramètre ne porte un nom de groupe non déclaré.

## 4. Erreurs (C.5.1)

* `VizError(SpecificationError)` (de `pyxtpanel`), avec `key=` : **conséquence du constat 4** (les tests de `pyxtpanel` exigent `SpecificationError`). ARCHITECTURE.md écrivait « dérive de `PyxtpanelError` » : `SpecificationError` en dérive, donc l'amendement est compatible. Les problèmes de données restent des `DataError` de `pyxtpanel`.
* Clés (préfixe `viz.`, français et anglais, mêmes champs) : `viz.bad_call` (appel mal formé), `viz.unknown_kind`, `viz.option.variable_missing` (avec noms proches), `viz.option.variable_type`, `viz.option.unit_unknown`, `viz.option.units_strategy`, `viz.option.highlight_limit` (avertissement), `viz.option.by_varies`, `viz.option.time_window`, `viz.canvas.ax_on_figure`, `viz.canvas.ax_and_figsize`, `viz.option.lang`. Liste indicative, complétée graphique par graphique.
* Avertissements : `VizWarning(PyxtpanelWarning)`.

## 5. Preuves prévues (rien n'est coché sans elles)

| Quoi | Comment |
|---|---|
| Le décorateur refuse un nom réservé, une famille qui ne correspond pas au dossier, un niveau qui ne correspond pas à la signature | tests unitaires avec de faux types |
| Un appel mal formé donne la même erreur par `plot`, par la fonction directe et par `panel.plot` | test paramétré sur tous les types, comme `test_figure_calls.py` de `pyxtpanel` |
| `import pyxtviz` et `xv.list_kinds()` n'importent ni matplotlib ni aucun module de graphique ; `xv.spaghetti` n'importe que le sien | test avec `sys.modules` |
| Les noms listés par dossier égalent les noms du registre après chargement complet | méta-test |
| Les groupes d'options déclarés égalent les paramètres des signatures | méta-test |
| Le tirage de `select_units` est identique à `sample_units` de `pyxtpanel` pour une entrée valide ; une étiquette inconnue lève `VizError` | test de comparaison (le seul usage de l'ancienne fonction, en test) |
| Les messages `viz.*` existent en français et en anglais avec les mêmes champs | méta-test de bilinguisme de `pyxtviz` |
| Aucune option ne fuit dans `matplotlib.rcParams` après un appel | test |
| Temps du premier `plot(...)` et du listage, avec tous les types | garde de temps (mesure d'abord, pas de seuil inventé) |

## 6. Décisions à valider

| # | Question | Recommandation | Alternative et son défaut |
|---|---|---|---|
| 1 | Options communes écrites dans chaque signature, ou injectées ? | **Écrites**, avec générateur et méta-test (3.6) | Injection par le décorateur : moins de répétition, mais l'aide et l'autocomplétion ne montrent plus les options |
| 2 | Quatre résolveurs rangés par couche, ou une fonction unique dans `api/options.py` (ARCHITECTURE section 5.3) ? | **Quatre résolveurs** (3.1) : respecte les couches et sert à `pyxtviz.data` | Fonction unique : `data/` devrait importer `api/`, ce que le contrat de couches interdit |
| 3 | Chargement paresseux par listage de dossiers, `Registry(package=None)` et adaptateur pour le point d'entrée (2.3) ? | **Oui** | `Registry` avec `package` : plus simple, mais chaque premier appel importe les 86 modules (coût non mesuré) |
| 4 | `ax` sur un graphique de niveau figure, ou `ax` avec `figsize` : erreur ? | **Erreur bilingue** (3.5) | Ignorer en silence : un réglage de l'utilisateur disparaîtrait sans message |
| 5 | Étiquette d'unité inconnue : erreur ? | **Erreur** pour les nouveaux types (constat 5) ; `lines` migré garde son comportement tant que la migration doit rester identique (D.1.2) | Ignorer comme aujourd'hui : cache les fautes de frappe |
| 6 | `VizError` dérive de `SpecificationError` ? | **Oui** (constat 4) | `PyxtpanelError` seul : casserait les tests d'appel de `panel.plot` |
| 7 | `question` bilingue dans le `VizSpec` ? | **Oui** (une ligne de plus par graphique) | Anglais seul : `list_kinds()` ne pourrait pas parler français |
| 8 | Alias hérités (`n_units`) acceptés sans avertissement avant la 1.0 ? | **Oui** (promesse « mêmes arguments ») | Avertir dès maintenant : bruit pour ceux qui passent par `panel.plot` |
| 9 | Les 8 types migrés : `level="figure"` ? | **Oui** (constat 1) | `axes` : changerait ce qu'ils renvoient |

## 7. Limites et inconnues

* **Rien n'est exécuté** : les esquisses n'ont pas été lancées ; les coûts annoncés (import des modules, vérification d'appel) sont **à mesurer**, pas à croire.
* **Dépend de B.1.2** : les formes de `panel.term_arrays` et `panel.calendar` sont celles de la section 3.2 du contrat ; si elles changent, les résolveurs suivent.
* **Non couvert ici** : le contenu de `Theme` et des palettes (C.3.1, C.3.2), l'échantillonnage des grands panels (C.2.5), le générateur (C.4.3) et les primitives de dessin (C.4.2).
* **Amendements à ARCHITECTURE.md** si cette conception est validée : section 5.3 (quatre résolveurs au lieu d'une fonction unique), section 6 et arborescence (`data/_common.py` porte `resolve_variables`, `select_units`, `resolve_time` ; `style/` porte `open_canvas`), section 4 (adaptateur du point d'entrée).

## 8. Réalisation de C.1.1 (18/11/2026) : écarts avec les esquisses et ce qui reste

Écrit dans `kinds/_spec.py`, `kinds/_options.py` et `_errors.py`. Les esquisses des sections 2 et 3 ont servi de base ; ce que le code a précisé ou changé :

* **Règles des options** (`check_options`) : le groupe `style` est **toujours** déclaré ; au niveau `axes`, `ax` est obligatoire et `figsize` est permis (créée seulement si `ax` est absent) ; au niveau `figure`, `figsize` est obligatoire et `ax` interdit. `units` s'écrit en entier (`units`, `sample`, `seed`, `highlight`), `time` aussi, `style` exige `lang`, `theme`, `palette`, `title`, `legend` ; `variables` exige au moins l'un de `variable`, `variables`, `x`, `y`. Toute option commune est en mot-clé seul, sauf `variable`, `variables`, `x`, `y`. Les esquisses ne tranchaient pas ces points.
* **`level` et `figsize`** : l'esquisse de `spaghetti` (section 2.2) n'avait pas `figsize` ; la règle ci-dessus l'accepte sans l'exiger au niveau `axes`.
* **Alias** : renommés avant la liaison ; un alias donné **avec** son nouveau nom est une erreur (`viz.alias_conflict`). La signature visible (aide, autocomplétion) ne montre que les noms actuels.
* **Erreurs de déclaration** : une erreur de programmation (nom, dossier, niveau, options) est une `ValueError` anglaise levée à l'import, pas une `VizError`.
* **À régler en C.1.3 (découvert à l'écriture)** : `pyxtpanel.plot` lie lui-même l'appel à la signature de la fonction que `get()` lui rend, *avant* d'appeler la figure. Si l'adaptateur rend la fonction décorée, un alias (`n_units`) serait refusé par `pyxtpanel`, et l'erreur d'un appel mal formé serait celle de `pyxtpanel` (`plot.bad_call`) et non `viz.bad_call`. Solution prévue : l'adaptateur rend une fonction `f(panel, **options)` sans contrainte de signature, qui passe par la fonction décorée ; le message est alors celui de `pyxtviz` par les trois chemins. **Pas encore écrit ni essayé.**
* **Mesures** (une fausse figure, Windows, Python de l'environnement du projet) : surcoût de la vérification d'appel **11 µs** par appel (0,23 µs sans elle) ; **1,9 ms** pour lister 7 dossiers et 72 fichiers (le listage n'est pas mis en cache) ; 12,9 ms pour le premier `load_kind`, import du module compris. Ce sont des mesures d'une seule machine, pas des seuils.
* **Reste pour clore le chantier** : la fonction de calcul `pyxtviz.data.<nom>` de chaque figure (méta-test « chaque graphique a sa fonction de calcul ») dépend de C.4.1 ; le contrôle « mêmes noms et mêmes défauts que le vocabulaire » est déjà fait à l'import et rejoué par `tests/contract/test_kinds_contract.py`.

## 9. Réalisation de C.1.2 (18/11/2026) : ce que le code a précisé

* **`list_kinds(family=None, *, detail=False, lang=None)`** : sans `detail`, les noms (listage de dossiers, rien d'importé) ; avec `detail=True`, un `DataFrame` indexé par nom (famille, niveau, vague, question dans la langue demandée, résumé, commande Stata), qui importe les figures listées (pas matplotlib). Le type de retour du détail n'était pas fixé par la conception : c'est un choix de réalisation.
* **Panel refusé tôt** : le décorateur vérifie que le premier argument est un panel déclaré (`isinstance(panel, ExtendedPanelLike)`), erreur `viz.not_a_panel` bilingue. La vérification de la signature passe avant, donc un appel mal formé est signalé en premier. Coût mesuré : **environ 20 µs** par appel pour le test de protocole (0,1 µs pour un `isinstance(panel, PanelData)`), en plus des 11 µs de la liaison à la signature ; négligeable devant un dessin, mais mesuré sur une seule machine.
* **`xv.data`** n'est pas encore dans `__all__` ni dans l'espace de noms : le paquet `pyxtviz.data` n'existe pas (C.4.1). Il sera ajouté avec lui.
* **`__getattr__`** ne cherche une figure que pour un nom qui ne commence pas par un tiret bas (les outils sondent `__wrapped__`, `__path__`... sans que cela liste les dossiers), puis met la fonction en cache comme attribut.
* **Reste** : le chemin `panel.plot(...)` de `pyxtpanel` et l'adaptateur du point d'entrée (C.1.3), avec la vérification que le message est le même par les trois chemins.

## 10. Réalisation de C.1.3 (18/11/2026)

* Le point laissé ouvert en section 8 est réglé et **essayé** : `plugin.KINDS.get(name)` rend `run(panel, **options)`, sans `__wrapped__`, donc `pyxtpanel` n'a rien à lier et laisse la figure juger l'appel. Par `panel.plot`, un ancien nom (`n_units`) est accepté et l'erreur est `viz.bad_call`, identique mot pour mot à celle d'`xv.plot` et d'`xv.spaghetti` (testé en trois langues d'appel).
* Le test d'intégration écrit un dossier `.dist-info` temporaire pour annoncer de fausses figures à `pyxtpanel` ; la découverte (`importlib.metadata`) et l'appel sont ceux de `pyxtpanel`, pas des substituts. Un test lit aussi la vraie installation de `pyxtviz`, qui n'est ignoré que si elle date d'avant la déclaration du point d'entrée.
* **Pas essayé** : une vraie figure. Les figures migrées (D.1.2) seront le premier cas réel.

## 11. Réalisation de C.2.1 (18/11/2026) : écarts avec les esquisses, et ce qui reste (`by`)

Écrit dans `data/_common.py` (`resolve_variables`, `select_units`, `resolve_time`), `style/canvas.py` (`open_canvas`) et `data/_results.py` (base `Result`). Chaque résolveur prend `lang=` pour la langue de ses erreurs.

**Écarts avec les sections 3.2 à 3.5**

* **Variable absente ou non numérique** : pas de clés `viz.option.variable_missing` ni `variable_type`. `panel.term_arrays` lève déjà une `DataError` de `pyxtpanel` qui nomme la variable et propose des noms proches, en deux langues ; la refaire ici aurait été une copie. Les clés propres à `pyxtviz` sont `viz.option.required`, `no_variable`, `variable_arg`, `variable_empty`, `variable_constant` et `term_expands`.
* **Un terme qui se développe** (`"L(1/3).x"` donne trois colonnes) n'est pas une variable unique : erreur `viz.option.term_expands`. Les noms des rôles sont les noms **canoniques** (`"L1.x"` devient `"L.x"`).
* **Unités** : une liste d'unités **et** une taille d'échantillon ensemble sont refusées (`viz.option.units_and_sample`), alors que la conception ne disait rien ; une étiquette inconnue (dans `units` ou `highlight`) est une erreur qui la nomme ; les unités de `highlight` sont toujours dessinées, donc le nombre d'unités peut dépasser `sample` de leur nombre ; au-delà de 3, les suivantes sont en gris avec un `VizWarning`. Le tirage est identique à `sample_units` de `pyxtpanel` pour une entrée valide (test de comparaison sur trois graines) et un test fige la forme `default_rng(seed).choice(...)`.
* **Temps** : `time` est `None`, un **tuple** `(début, fin)` (bornes incluses, `None` pour ouvert), ou une **liste** de périodes ; un tuple d'une autre longueur est refusé (pas de confusion entre « couple » et « liste »). Les chaînes (`"2005"`, `"2005Q2"`, `"2005-03"`) sont acceptées sur un calendrier de dates ou de périodes (lues comme des périodes, début de période) ; sur des entiers ou des entiers Stata, seuls des entiers. Une fenêtre sans observation dit où vont les données. Une valeur hors grille (`delta` > 1) reste l'erreur de `pyxtpanel`.
* **Toile** : `open_canvas` crée un `Figure` sans passer par pyplot (comme `pyxtpanel`), vérifie `ax`, `figsize`, `lang`, `title`, `legend`, et pose le titre (`None` = celui que propose la figure, `""` = aucun) et la légende à la sortie du bloc, **sauf si une exception l'a interrompu**. `theme` et `palette` non nuls sont refusés (`viz.option.style_unavailable`) : ils attendent C.3 ; la virgule décimale française attend C.3.3 ; la taille par défaut (6,27 × 3,2 pouces) est celle de `pyxtpanel` en attendant les thèmes.
* **Découvert en testant** : un champ de message nommé `lang` entre en collision avec l'argument `lang` de `message(...)` (`TypeError: multiple values`). Le champ s'appelle `given`, et un méta-test interdit un champ `lang` dans tout message `viz.*`.

**L'option `by`** (variable de groupe, dernière du groupe `variables`) a demandé une décision :

Une variable de groupe est le plus souvent **non numérique** (région, secteur). Or la seule lecture publique de `pyxtpanel` qui trie (`arrays`, `term_arrays`) ne rend que des `float64` ; `panel.frame` est un champ documenté de `PanelBase` mais hors de `ExtendedPanelLike` et de la photographie de l'API ; `panel.to_frame(order="sorted")` est public mais copie tout le cadre à chaque appel.

| Option | Pour | Contre |
|---|---|---|
| **A. `PanelData.sorted_column(name)`** : nouvelle méthode publique de `pyxtpanel` qui rend la colonne dans l'ordre trié, de tout type, sans copier les autres (recommandé) | Même esprit que `term_arrays`, protégée par la photographie, coût proportionnel à une colonne | Une nouvelle version de `pyxtpanel` (0.0.3, pas encore publiée) |
| B. `panel.to_frame(order="sorted")[by]` | Aucun changement dans `pyxtpanel` | Copie tout le cadre pour lire une colonne ; coût non mesuré sur de grands panels |
| C. `panel.frame[by]` | Aucun changement, pas de copie | S'appuie sur un champ documenté mais non protégé : un renommage ne serait pas détecté |

Recommandation : **A**. **Validée par l'utilisateur le 18/11/2026 et réalisée** : `PanelData.sorted_column(name)` est dans `pyxtpanel` `dev/0.0.3` (dans `ExtendedPanelLike` et dans la photographie de l'API) et `resolve_by` (`data/_common.py`) s'en sert : groupes triés, `-1` pour une valeur manquante, un code par unité quand la colonne y est constante, erreur `viz.option.by_varies` (qui nomme l'unité et deux valeurs) quand la figure l'exige, repli sur l'ordre d'apparition pour des valeurs non ordonnables.

**Le choix automatique des variables** (C.2.4) a demandé la même sorte de décision : `ExtendedPanelLike` ne donnait pas la liste des colonnes. Trois options ont été proposées : **A.** `PanelData.numeric_names` dans le contrat d'extension (recommandée), B. `panel.variation()` (calcule tout, n'est pas dans le protocole), C. `panel.frame` (hors API publique). **A validée par l'utilisateur le 18/11/2026 et réalisée** : `numeric_names` est dans `pyxtpanel` `dev/0.0.3` (propriété, dans le protocole et dans la photographie de l'API, lue sur les types des colonnes seulement ; `variation` utilise la même liste). Côté pyxtviz, `resolve_variables(..., auto=...)` choisit les premières variables qui varient dans le temps, plafond `AUTO_VARIABLES` = 6 (**proposé par moi, non validé**), avec un avertissement s'il y en a d'autres.

