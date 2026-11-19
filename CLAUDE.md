# Instructions pour l'assistant (Claude Code) : projet `pyxtviz`

**Avant toute chose, lire [CONTEXTE.md](CONTEXTE.md)** (le contexte complet de la reprise), puis [PLAN.md](PLAN.md) (quoi faire, dans quel ordre) et [ARCHITECTURE.md](ARCHITECTURE.md) (comment c'est construit).

## Le projet en trois lignes
`pyxtviz` : paquet Python de visualisation de données de panel (86 graphiques prévus, chacun en une ligne, matplotlib renvoyé à l'utilisateur pour un contrôle total). Compagnon de `pyxtpanel` (la fondation, publiée sur PyPI), dont il n'utilise que l'API publique. L'utilisateur est Frederick Kahindo (GitHub `Kahindo048`), sous Windows 11 et PowerShell.

## Règles (décidées par l'utilisateur, à respecter sans qu'il ait à les répéter)
1. **Répondre en français.** Documents de conception en français ; code, docstrings, README et documentation du paquet en anglais.
2. **Commiter à chaque étape, ne jamais pousser** (décision du 19/11/2026) : après avoir écrit et vérifié une étape (une figure, un chantier), faire un commit sur la branche `dev/x.y.z` (jamais sur `main`), avec un message clair et sans contourner les hooks ; ne pas commiter une étape dont les vérifications échouent. L'utilisateur pousse vers GitHub. Dire quels commits ont été faits.
3. **Tout le code se fait sur une branche** (`dev/x.y.z`), jamais sur `main` : rappeler à l'utilisateur de créer la branche avant de commencer un chantier ; fusion par pull request quand la CI est verte.
4. **Proposer avant de coder** toute structure ou conception nouvelle (avantages, inconvénients, recommandation) et attendre la validation. Le contrat avec `pyxtpanel` et l'API publique en font partie.
5. **Ne rien affirmer sans preuve** : un point du plan ne se coche qu'avec un test qui passe ou un résultat lisible ; dire clairement ce qui est écrit mais jamais exécuté. Les affirmations sur d'autres outils (seaborn, panelView…) sont « de mémoire, à vérifier » tant qu'elles ne sont pas vérifiées.
6. **Données privées** : ne jamais mettre l'adresse e-mail ni des détails personnels de l'utilisateur dans une requête vers un service extérieur ou dans les fichiers du dépôt.
7. **Annoncer avant d'installer** quoi que ce soit qui modifie l'environnement de l'utilisateur.
8. **Les fichiers longs ou contenant des barres obliques inverses** se créent avec l'outil d'écriture de fichiers (jamais un « heredoc » : `\n`, `\b`, `\t` y sont corrompus).
9. **Un graphique = une ligne du catalogue + un point du plan + une fonction de calcul testée + un dessin + un test de structure + une entrée de galerie.** Jamais de comparaison de pixels. Matplotlib toujours en backend `Agg` dans les tests.

## Avant de dire « c'est fait »
`ruff check . && ruff format --check . && mypy && lint-imports && pytest && python -m tools.avancement --check && python -m tools.galerie --check && python -m tools.galerie_themes --check` (environnement : `.venv` à la racine ; voir CONTEXTE.md section 6). Après avoir coché un point du plan : `python -m tools.avancement --write`. Après avoir ajouté ou changé une figure ou un thème : `python -m tools.galerie` (figures) ou `python -m tools.galerie_themes` (thèmes) pour redessiner la galerie.

## Où chercher quoi
* Le code de la fondation : `C:\Users\Fred-derick\Desktop\pyxt\pyxtpanel` (et ses documents de conception dans le dossier parent `C:\Users\Fred-derick\Desktop\pyxt`).
* Le code des figures à migrer : `pyxtpanel\src\pyxtpanel\plot\` (inventaire dans `docs/MIGRATION_DEPUIS_PYXTPANEL.md`).
* La procédure de publication : `docs/RELEASING.md`.
