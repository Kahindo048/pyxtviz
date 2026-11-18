# Contrat entre `pyxtviz` et `pyxtpanel`

Ce document définit ce que `pyxtviz` attend de `pyxtpanel` (bloc B du plan). **C'est une proposition de départ** : le point B.1.1 (audit) la confirme ou la corrige, et le point B.1.2 la réalise dans `pyxtpanel`. Tout le travail de ce bloc se fait **dans le dépôt `pyxtpanel`**, sur une branche `dev/0.0.2`, jamais directement sur `main`.

## 1. Principe

`pyxtviz` n'utilise **que l'API publique** de `pyxtpanel`. Si un besoin n'y est pas, on l'ajoute à `pyxtpanel` de façon générale et documentée, puis `pyxtviz` s'en sert ; on ne va pas lire un attribut privé (`_registry`, `panel.axis`…) par commodité. Raisons : `pyxtpanel` est la fondation de quatre paquets ; son API est protégée par une photographie testée ; un contournement ici casserait silencieusement à la prochaine version de la fondation.

## 2. Ce que `pyxtviz` lit d'un panel

Le panel est un `PanelData` (ou tout objet qui respecte le protocole `PanelLike`). Besoins, d'après l'audit des figures actuelles (voir [MIGRATION_DEPUIS_PYXTPANEL.md](MIGRATION_DEPUIS_PYXTPANEL.md), section 2) :

| Besoin | Aujourd'hui dans `pyxtpanel` | À rendre public (proposition) |
|---|---|---|
| Nom de l'identifiant et du temps | attributs du panel | `panel.id_name`, `panel.time_name` (à vérifier : déjà publics ?) |
| Nombre d'unités, de lignes, de périodes | `n_units`, `n_obs`, `n_periods` (publics) | rien |
| Étiquettes des unités | `index.unit_labels` | `panel.unit_labels` (existe dans la liste des méthodes publiques ; à confirmer) |
| Code de l'unité de chaque ligne triée ; limites des unités (`offsets`) | `index.unit`, `index.counts` | un objet `panel.layout` en lecture seule : `unit_codes`, `offsets`, `period_ranks`, `source_row` |
| Calendrier : valeurs entières ou dates de chaque période, fréquence, libellés | `axis.values(ranks)`, `axis.datetimes(ranks)`, `axis.freq`, `axis.labels` | un objet `panel.calendar` public avec les mêmes méthodes |
| Lire une colonne, ou un terme d'opérateur (`"L.x"`, `"D.x"`) | `ops.frame.term_columns`, `panel.arrays(...)` | `panel.column(name)` / `panel.arrays([...])` (le second est déjà public) |
| Moyennes par unité, écarts au sein | `describe.corr.unit_means` ; `panel.between(...)`, `panel.within(...)` (publics) | rien |
| Résultats de description et d'exploration | `xtsum`, `xtcorr`, `xttrans`, `attrition`, `balance_cost`, `gap_types`, `usable_equations`, `spells`, `event_time`, `within_outliers`, `level_shifts`, `missing_report`, `autocorr` (méthodes de `PanelData`) | rien |
| Résultats des tests | `TestResult` (`details`, `statistic`, `pvalue`…), `run_test`, `list_tests` (publics) | rien |

## 3. Ce que `pyxtviz` utilise de l'infrastructure

| Besoin | Aujourd'hui | À rendre public (proposition) |
|---|---|---|
| Registre de types nommés avec spécification | `pyxtpanel._registry.Registry` | `pyxtpanel.extend.Registry` |
| Messages français et anglais | `pyxtpanel._i18n.register(domain, table)` et `message(key, **fields)` | `pyxtpanel.extend.register_messages`, `message` |
| Langue courante | `pyxtpanel._config.get_options().lang` ; `xt.set_options(lang=...)` (public) | `pyxtpanel.get_options()` (à vérifier) |
| Erreurs | `PyxtpanelError`, `SpecificationError`, `DataError`, `DeclarationError` (publics) | rien |
| Alias de types (`Lang`, `FloatArray`, `IntArray`) | `pyxtpanel._types` | `pyxtpanel.extend` ou `pyxtpanel.typing` |

Proposition de forme : **un seul module public `pyxtpanel.extend`** qui réexporte ces éléments avec leur contrat de version (`EXTEND_VERSION = 1`, comme `CONTRACT_VERSION` pour les tableaux). Un test de photographie le protège.

## 4. Découverte des figures : le point d'entrée

`PanelData.plot(kind, **options)` et `pyxtpanel.plot.plot(panel, kind, **options)` doivent trouver les graphiques de `pyxtviz` sans que `pyxtpanel` l'importe.

**Mécanisme proposé** : groupe de points d'entrée Python `pyxtpanel.plot_kinds`.

```toml
# pyproject.toml de pyxtviz
[project.entry-points."pyxtpanel.plot_kinds"]
pyxtviz = "pyxtviz.plugin:KINDS"
```

```python
# pyxtpanel/plot/_spec.py (idée)
def plot(panel, kind, **options):
    for entry in importlib.metadata.entry_points(group="pyxtpanel.plot_kinds"):
        registry = entry.load()  # objet registre : names(), get(name)
        if kind in registry.names():
            return registry.get(kind)(panel, **options)
    raise SpecificationError("... install pyxtviz: pip install pyxtviz")  # message bilingue
```

À décider en B.1.3 : registre (un objet à `names()` et `get()`) ou simple fonction `draw(panel, kind, **options)` ; comportement si deux paquets déclarent le même nom ; mise en cache de la découverte (le chargement des points d'entrée coûte quelques millisecondes, et `import pyxtpanel` doit rester léger).

## 5. Versions

* `pyxtviz` déclare `pyxtpanel>=X`, **X = la première version qui contient le contrat** (la 0.0.2 ou la suivante). Tant que cette version n'est pas publiée, `pyxtviz` ne peut pas être publié avec ses figures (point D.2.1 `après` B.1.4).
* Le squelette actuel déclare `pyxtpanel>=0.0.1` parce qu'il ne lit rien encore ; ce minimum monte avec le premier module qui utilise le contrat.
* La CI de `pyxtviz` teste `pyxtpanel` en version **minimale**, **dernière** et **branche en cours** (point B.1.6) ; un job de `pyxtpanel` installe `pyxtviz` et dessine un graphique.

## 6. Ordre de travail

1. **B.1.1** : l'audit, en lisant `pyxtpanel/src/pyxtpanel/plot/` et en listant, pour chaque attribut ou module privé utilisé, s'il doit devenir public ou être remplacé par une méthode existante. Mettre ce document à jour.
2. **B.1.2** : implémenter dans `pyxtpanel` (branche `dev/0.0.2`) : module `pyxtpanel.extend`, `panel.layout`, `panel.calendar`, tests, photographie de l'API, documentation (partie 8 de sa documentation, « Authors of estimation packages », peut être complétée pour les auteurs de paquets compagnons).
3. **B.1.3** : points d'entrée.
4. En parallèle, bloc C de `pyxtviz` contre la branche de `pyxtpanel` (`pip install -e ../pyxt/pyxtpanel`).
5. **B.1.4 à B.2.1** : après la publication de `pyxtviz` 0.1.0, l'extra `plot` de `pyxtpanel`, les alias de compatibilité, la publication de `pyxtpanel`.
