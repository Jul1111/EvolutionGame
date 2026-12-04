# Données brutes des expériences

Cette branche ne contient que des archives de données, sans code.

`experiments-results-timelines.zip` : les 1 702 fichiers `timeline.csv` (un par graine) des expériences du 6 au 24 novembre 2026 (jusqu'au commit `b217522` de `master`), retirés de `master` pour alléger le dépôt.

SHA-256 : `c746c8ba330df55202d518d4454cc9de5118552a93d0b603fd255b18293c405f`

Pour les remettre en place, depuis la racine du dépôt :

```bash
curl -L -o timelines.zip https://github.com/Jul1111/EvolutionGame/raw/donnees-brutes/experiments-results-timelines.zip
unzip timelines.zip
```
