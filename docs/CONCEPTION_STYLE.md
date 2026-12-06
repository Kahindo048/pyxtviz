# Conception du style : thèmes, palettes, état courant

Points du plan **C.3.1** (thèmes de base), **C.3.2** (palettes), **C.3.3** (libellés), **C.3.4** (export) et **C.3.6** (les six thèmes choisis).

**Statut : VALIDÉ par l'utilisateur le 18/11/2026** (« je valide … les sept décisions du style », telles que recommandées). C.3.1 est réalisé (section 5) ; le reste n'est pas écrit. Les blocs de code sont des **esquisses** (rien n'est exécuté). Les chiffres de chaque thème (tailles de police, épaisseurs) ne sont pas fixés ici : ils le seront à l'écriture, vérifiés sur la galerie.

**Ce qui existe déjà** : `open_canvas` (`style/canvas.py`) vérifie `ax`, `figsize`, `lang`, `title`, `legend` et refuse `theme` et `palette` non nuls (`viz.option.style_unavailable`) : c'est ce refus que cette conception remplace.

## 1. Ce que fait `pyxtpanel` aujourd'hui (lu le 18/11/2026 dans `plot/style.py`)

| Élément | Contenu lu | Conséquence pour `pyxtviz` |
|---|---|---|
| Couleurs | bleu `#2a78d6`, orange `#eb6834`, aqua `#1baf7a`, puis gris `#8a8985`, encre `#0b0b0b`, texte atténué `#52514e`, grille `#e3e2de` | Le thème `paper` les reprend à l'identique (charte inchangée pour les 8 figures migrées) |
| Réglages matplotlib | `rc_params()` : police 9, pas de cadre haut ni droit, grille légère sous les tracés, `legend.frameon` faux, `figure.dpi` 150, `pdf.fonttype` 42, `svg.fonttype` « none » | Devient le champ `rc` du thème `paper` |
| Police | Latin Modern Roman cherchée par `kpsewhich` (TeX Live ou MiKTeX) puis enregistrée dans matplotlib ; sinon DejaVu Sans. Un sous-processus, mis en cache | Gardé **tel quel**, réservé à `paper` ; aucune police n'est livrée |
| Taille | 6,27 pouces de large (texte d'une page A4 à marges de 1 pouce), 3,2 de haut pour un panneau | Champs `width` et `panel_height` du thème |
| Application | `matplotlib.rc_context(rc_params())` autour du dessin : rien dans les réglages globaux | Même principe, testé (déjà vrai pour `open_canvas`) |
| Virgule décimale | `decimal_comma(fig)` : remplace le point dans les étiquettes de graduation et les textes | Repris en C.3.3 (`style/labels.py`) |

## 2. Structure proposée

```
style/
├── themes/            un thème par fichier : paper.py  screen.py  slides.py  dark.py  (puis les 6 de C.3.6)
├── _theme.py          Theme, THEMES, register_theme, current_theme
├── context.py         set_theme(), theme(...)
├── fonts.py           la recherche de Latin Modern (reprise de pyxtpanel)
├── palettes.py        Palette, PALETTES (C.3.2)
├── labels.py          libellés et virgule décimale (C.3.3)
└── canvas.py          open_canvas, déjà écrit
```

### 2.1 `Theme` : des données, pas du code

```python
@dataclass(frozen=True)
class Theme:
    name: str
    summary: str
    rc: Mapping[str, Any]  # pour matplotlib.rc_context
    colors: tuple[str, ...]  # le cycle des couleurs, dans l'ordre
    ink: str
    muted: str
    grey: str
    grid: str
    width: float  # largeur d'une figure, en pouces
    panel_height: float  # hauteur d'un panneau
    font: Literal["latin_modern", "default"]
    redundant: bool  # styles de trait et marqueurs en plus de la couleur
```

* Un thème n'importe pas matplotlib : c'est un enregistrement de valeurs simples, donc `import pyxtviz` et `kind_names()` restent légers.
* `redundant=True` (thèmes `mono` et `accessible`) : les figures font alterner styles de trait et marqueurs avec les couleurs, pour qu'une série reste reconnaissable sans la couleur.
* Les tracés lisent leurs couleurs dans le thème (`ink`, `muted`, `grey`, `colors[i]`), **jamais** en dur : c'est ce qui permet de changer de thème sans toucher une figure.

### 2.2 Registre et état courant

* `THEMES = Registry("theme", package=None)` (le `Registry` public de `pyxtpanel`), rempli par `register_theme(theme)` : un fichier par thème, importés ensemble à la première recherche (dix petits modules de données : le coût est celui de dix imports sans matplotlib, **à mesurer** avant de le croire négligeable).
* **Quel thème s'applique**, par ordre de priorité : l'argument `theme=` de l'appel ; sinon le contexte `with xv.theme("dark"):` ; sinon `xv.set_theme("slides")` ; sinon `"paper"`.
* L'état (le nom du thème courant) est tenu par `pyxtviz`, dans une variable de contexte (`contextvars`), **jamais** dans `matplotlib.rcParams` : un test compare `rcParams` avant et après.
* `theme=` accepte un nom, un objet `Theme` (thème écrit par l'utilisateur) ou `None`. Un nom inconnu est une `VizError` qui liste les thèmes. L'application passe par `rc_context(theme.rc)` à l'ouverture de la toile, comme aujourd'hui.

### 2.3 Palettes (C.3.2)

```python
@dataclass(frozen=True)
class Palette:
    name: str
    kind: Literal["categorical", "sequential", "diverging"]
    colors: tuple[str, ...]
```

* `palette=` accepte un nom, une liste de couleurs (reconnues par matplotlib) ou `None` (le cycle du thème). Il remplace `colors` du thème pour l'appel.
* **Contrôle automatique « lisible par les daltoniens »** : une fonction simule les trois déficiences courantes (protanopie, deutéranopie, tritanopie) par les matrices de simulation publiées, puis un test exige qu'aucune paire de couleurs d'une palette catégorielle ne devienne trop proche. **À vérifier à la source avant d'écrire** : les matrices à utiliser (Viénot et al. 1999 ou Machado et al. 2009), la mesure de distance (ΔE dans quel espace) et le seuil. Je ne les cite pas de mémoire.
* La palette `accessible` est celle d'Okabe et Ito ; ses huit couleurs sont **à relire à la source** avant d'être écrites dans le code.

### 2.4 Découpage de la réalisation

| Point | Contenu | Dépend de |
|---|---|---|
| C.3.1 | `Theme`, `THEMES`, `paper`, `screen`, `slides`, `dark`, `set_theme`, `theme()`, branchement dans `open_canvas` (le refus de `theme` disparaît), test « rien dans `rcParams` » | cette validation |
| C.3.2 | `Palette`, `PALETTES`, contrôle daltonien, branchement de `palette=` | C.3.1 |
| C.3.3 | `labels.py` : catalogue `viz.label.*`, virgule décimale | C.3.1 |
| C.3.4 | `save_figure` (png, pdf, svg), formats de page (colonne, pleine largeur, diapositive) | C.3.1 |
| C.3.6 | les six thèmes : `mono`, `accessible`, `poster`, `minimal`, `press`, `ggplot` | C.3.1, C.3.2 |

## 3. Décisions à valider

| # | Question | Recommandation | Alternative et son défaut |
|---|---|---|---|
| 1 | Un thème est-il une **donnée** (`Theme` gelé, champ `rc`) ? | **Oui** (2.1) | Une fonction par thème : plus souple, mais un thème ne serait plus listable ni comparable, et chaque figure devrait l'appeler |
| 2 | L'état courant vit dans `pyxtviz` (variable de contexte), pas dans `rcParams` | **Oui** (2.2) | Écrire dans `rcParams` : plus simple, mais viole « rien ne fuit » (plan C.3.1) |
| 3 | Thème par défaut : `paper` | **Oui** : c'est la charte des 8 figures migrées (« charte inchangée ») | `screen` : plus lisible à l'écran, mais change le rendu des figures migrées |
| 4 | Latin Modern cherchée par `kpsewhich`, comme aujourd'hui, pour `paper` seul | **Oui** : aucune police livrée, rendu identique | Livrer la police : rendu fiable partout, mais poids et licence à examiner |
| 5 | `theme=` accepte nom, objet `Theme` ou `None` ; nom inconnu = erreur qui liste | **Oui** | Noms seulement : on ne pourrait pas passer un thème fait maison |
| 6 | Cycle de styles de trait et de marqueurs porté par le thème (`redundant`) | **Oui** | Laisser chaque figure le décider : incohérent d'une figure à l'autre |
| 7 | Contrôle daltonien par simulation numérique, sans dépendance nouvelle | **Oui**, méthode et seuil **vérifiés à la source** d'abord (2.3) | Dépendre d'une bibliothèque de couleurs (colorspacious…) : plus sûr, mais une dépendance de plus à vérifier |

## 4. Limites et inconnues

* **Rien n'est exécuté** : le coût d'importer dix thèmes, le rendu de chaque thème et les seuils daltoniens sont à mesurer ou à vérifier, pas à croire.
* Le contenu chiffré de `screen`, `slides`, `dark` et des six thèmes de C.3.6 n'est pas décidé ici ; je ne l'invente pas.
* Les couleurs d'Okabe et Ito et les matrices de simulation sont **à vérifier à la source** (aucune n'est tirée de mémoire dans le code).
* `ggplot` imite un style existant : la ressemblance sera établie sur la galerie, pas affirmée.

## 5. Réalisation de C.3.1 (18/11/2026) : ce que le code a précisé

* **Champ ajouté** : `Theme.background` (fond de la figure et des axes, blanc par défaut) ; `rc_params` en tire `figure.facecolor`, `axes.facecolor` et `savefig.facecolor`, sinon un thème sombre perdrait son fond à l'enregistrement (testé : le coin d'un PNG enregistré est `#15161a`).
* **Enregistrement** : `register_theme` refuse (`ValueError`) un second thème différent sous le même nom. Le `Registry` de `pyxtpanel` laisse en silence une fonction du même nom en remplacer une autre ; un test a montré que le thème `paper` était écrasé, d'où le garde-fou propre.
* **`paper`** reprend les réglages, les couleurs, la taille (6,27 × 3,2) et la police de `pyxtpanel` ; un test compare chaque clé de `rc_params()` de `pyxtpanel` à celle du thème. Le cycle de couleurs est bleu, orange, aqua, gris, gris foncé : `pyxtpanel` ne fixe que les trois premières couleurs, les deux suivantes sont celles de ses gris.
* **`screen`, `slides`, `dark`** : les chiffres (taille de police 11, 16 et 11 ; largeurs 8, 10 et 8 pouces ; traits de 2,6 pour `slides` ; fond `#15161a` et couleurs éclaircies pour `dark`) sont **mes choix**, non décidés par la conception ; rendus vus sur une courbe d'essai, à juger sur de vraies figures.
* **Limite visible** : avec cinq séries, deux sont grises (cycle de cinq couleurs) ; les thèmes `mono` et `accessible` (C.3.6) traiteront la distinction sans couleur.
* **Fonctions** : `xv.set_theme`, `xv.theme(...)` et, en plus de la conception, `xv.list_themes()` (pour que l'utilisateur sache quels noms existent sans lire une erreur). `theme=` accepte un nom, un `Theme` ou `None` ; `palette=` reste refusé jusqu'à C.3.2.
* **Mesuré** : rien de plus que les tests ; le coût d'importer les quatre thèmes n'est pas mesuré séparément.

## 6. Réalisation de C.3.3 et C.3.4 (18/11/2026)

* **Virgule décimale** (`style/labels.py`) : reprise de `decimal_comma` de `pyxtpanel`, appliquée par `Canvas.finish` quand la langue est le français : les graduations d'un axe numérique et les textes posés sur les axes, jamais les titres ni les étiquettes d'axes (des mots).
* **Découvert en testant** : certains réglages de matplotlib sont lus **au moment du dessin**, pas à la création : `axes.unicode_minus` (le signe moins des graduations) et, à l'enregistrement, `pdf.fonttype` et `svg.fonttype`. Le thème est appliqué dans un `rc_context` fermé avant le dessin ; un affichage dans un notebook montre donc le signe moins typographique (« − ») malgré `unicode_minus: False`. `save_figure` applique le thème pendant l'écriture, donc les fichiers sont conformes. C'est le comportement des figures de `pyxtpanel` aussi ; je ne l'ai pas corrigé, et il reste à décider si les figures forcent leurs formateurs à la fermeture de la toile.
* **`save_figure`** (`api/export.py`) : le thème est celui du dessin (la toile le garde sur la figure, attribut `pyxtviz_theme`), sinon celui de l'appel, sinon le courant. Formats de page : `column` 3,1 pouces, `full` 6,27 (largeur de texte de `paper`), `slide` 10 × 5,625 (16:9) ; la hauteur garde les proportions de la figure, sauf pour `slide`. **3,1 pouces est mon choix** (une colonne étroite d'article à deux colonnes), non tiré d'une norme que j'aurais vérifiée.

## 7. Réalisation de C.3.2 et début de C.3.6 (18/11/2026)

**Sources lues** (et ce qui n'a pas pu l'être)

| Quoi | Source | État |
|---|---|---|
| Matrices de simulation (sévérité 1,0) | page du projet de Machado, Oliveira et Fernandes (2009), table 1, sur le site de l'université de Rio Grande do Sul | **Lues** et recopiées. L'espace de couleur n'y est pas indiqué ; l'article lui-même n'a pas pu être ouvert (connexion refusée). Les matrices sont appliquées au sRGB **linéaire**, usage courant, **non confirmé à la source** ; leurs lignes sommant à 1, un gris reste gris (testé) |
| Matrice sRGB vers XYZ, point blanc D65, fonction de transfert | article « sRGB » de Wikipedia, qui cite les coefficients à quatre chiffres de la norme IEC 61966-2-1 comme exacts | Lus |
| Les huit couleurs d'Okabe et Ito | plusieurs pages secondaires qui donnent les mêmes valeurs ; la page des auteurs ne les donne que sous forme d'image et nomme sept des couleurs | **Confirmées par concordance de sources secondaires**, pas par la table d'origine (Wong, Nature Methods 8, 441, 2011, derrière une redirection d'authentification) |
| Distance de couleur | CIE 1976 (distance euclidienne dans CIELAB), formules standard | Écart simple, **pas CIEDE2000** |

**Le seuil** (`MIN_DIFFERENCE` = 15) est **empirique, pas une norme** : le pire cas d'Okabe-Ito sous les trois simulations mesure 16,1. Les autres mesures du même jour : le cycle de `paper` tombe à 12,0 (deutéranopie) et celui de `dark` à 6,5 ; ces deux cycles ne se disent pas lisibles par les daltoniens, donc le contrôle ne leur est pas imposé (le thème `accessible` est fait pour cela).

**Ce que le code a précisé**

* Le contrôle a été **essayé sur ce qu'il doit refuser** : rouge et vert purs (écart de 10,4 sous protanopie), arc-en-ciel (`jet`, clarté non monotone), divergente rouge-vert, divergente à milieu sombre. Le premier jet de mes contre-exemples était faux : le vermillon et le vert bleuâtre d'Okabe-Ito **restent** distincts sous les simulations (c'est leur raison d'être) ; je les avais pris pour une paire confondable.
* `palette=` : un nom, une liste de couleurs (toute couleur que matplotlib connaît), une `Palette` ou `None`. Une palette catégorielle remplace le cycle du thème ; une séquentielle ou divergente est offerte comme `canvas.cmap` et laisse le cycle. `Palette.colors_for(n)` réutilise les couleurs avec un `VizWarning` au-delà de la taille de la palette.
* `xv.list_palettes()` s'ajoute (comme `list_themes`).
* **Thèmes `mono` et `accessible`** : `redundant=True` donne à matplotlib un cycle de **huit combinaisons** (couleur, style de trait, marqueur) ; avec quatre gris seulement, la cinquième série aurait répété le style de la première (vu sur un rendu), d'où le cycle de huit.
* **`ggplot`** : les couleurs de teinte de ggplot2 (quatre groupes) et le gris `#ebebeb` du panneau sont **écrits de mémoire**, non vérifiés à la source ; son premier tracé est pâle (contraste sous 3:1), ce que le test documente par une exception nommée.
* **Reste de C.3.6** : hachures de `mono`, étiquettes directes de `minimal`, contrôle de contraste et de daltonisme de chaque thème (L.3.5), méta-test de rendu (L.3.1).

## 8. Dix thèmes réellement distincts (18/11/2026, demande de l'utilisateur)

**Constat** (sur la galerie) : sept thèmes partageaient les mêmes couleurs et ne changeaient que la taille et quelques filets ; ils se lisaient comme un seul thème décliné. De plus, les cycles de cinq ou quatre couleurs répétaient une couleur dès la sixième série.

**Ce qui distingue maintenant chaque thème** (valeurs choisies par moi, à juger sur les images)

| Thème | Identité |
|---|---|
| `paper` | inchangé dans son aspect (le style de `pyxtpanel` est conservé et testé) ; trois couleurs ajoutées après les cinq d'origine |
| `screen` | page crème, cadre complet, grille en tirets, palette sarcelle / ambre / prune |
| `slides` | texte gras, traits épais, couleurs vives, sans cadre, seule une ligne sous les données |
| `dark` | fond sombre, **police à chasse fixe** (DejaVu Sans Mono), grille en pointillés |
| `mono` | noir et blanc, cadre complet, graduations à l'intérieur, sans grille, légende encadrée |
| `accessible` | Okabe-Ito, étiquettes et titre en gras, traits épais, axes noirs |
| `poster` | très grand texte gras, cadre épais bleu marine, sans grille, palette propre |
| `minimal` | une couleur d'accent (cramoisi) puis des gris, sans grille ni graduations, titre à gauche |
| `press` | page crème, **police à empattements** (DejaVu Serif), titre gras à gauche, filets horizontaux |
| `ggplot` | panneau gris, grille blanche ; six teintes (au lieu de quatre) |

**Mécanisme** : un thème peut maintenant fixer `font.family` dans son `rc` (il l'emporte sur la police par défaut ; Latin Modern reste réservé à `paper` et `mono`). Toutes les polices utilisées sont livrées avec matplotlib.

**Garde-fous ajoutés** (`tests/unit/test_themes.py`) : deux thèmes quelconques diffèrent par au moins quatre réglages visibles ; les trois premières couleurs sont toutes différentes ; un thème sans styles de trait redondants a au moins six couleurs distinctes.

**Ce qu'il en coûte** (mesuré) : plus de couleurs dans un cycle rapprochent les plus proches sous simulation de daltonisme (pire écart CIE 1976 : `paper` 4,5 au lieu de 12,0 avec cinq couleurs ; `dark` 2,3 ; `press` 3,3 ; `accessible` 16,1 inchangé). **Seul `accessible` se dit lisible par les daltoniens** ; les autres ne le prétendent pas. Autres limites : les gris de `minimal` au-delà de trois séries se ressemblent ; les couleurs de `ggplot` restent écrites de mémoire ; le contrôle de contraste et de daltonisme thème par thème (L.3.5) reste à faire.

