# Expériences et résultats

Ce qu'on a appris en faisant tourner la simulation, du plus général au plus précis : d'abord un résumé par thème, puis la façon de lancer une expérience, puis le détail de chaque expérience (protocole, chiffres, limites), rangé par thème et daté.

## En bref

Réglages de `config.py` : `FOOD_COUNT = 60` (nourriture des petites populations), `FOOD_COUNT_MIN = 15`, `FOOD_PRESSURE_POP = 300` créatures nées pour le monde entier, `POP_MAX = 400` par écran (`POP_CAP`). Détails et protocoles dans les sections datées ci-dessous.

| Cadre | Extinctions | Population à l'équilibre | Vitesse moyenne | Coût d'un tick |
|---|---|---|---|---|
| 1×1, une espèce (`complet`) | 0/8 | 204 ± 27 | 1,49 ± 1,03 (une graine à ~3,9, les autres ~1) | ~1,4 ms |
| 2×2, 60°, `complet` + `complet_faim` | 0/16 | 440 ± 27 | 0,77 ± 0,08 | ~7,4 ms |

Coût d'un tick : chiffres d'avant l'optimisation du 23/11 ; depuis, environ 4 fois moins en 2×2.

**Population.** C'est la nourriture qui règle la population, pas le plafond : il ne bloque plus de naissances. Le goulot du départ (200 fondateurs au hasard qui tombent à quelques dizaines) passe dans 24 graines sur 24 avec 60 nourritures par écran au départ, contre 8 sur 16 avec 40 ([Population, goulot et plafond](#population-goulot-et-plafond)).

**Vitesse.** La quantité de nourriture règle la vitesse (×2 de 15 à 60 nourritures par écran), la densité très peu. Presque toutes les populations partent vite puis ralentissent pendant que leur population monte ; à la fin, la vitesse fixe presque la population (corrélation −0,97). Le coût du mouvement règle la vitesse, pas la population ([Vitesse](#vitesse)).

**Duels et lignées.** Une fois les fondateurs choisis, l'issue d'un duel ne dépend presque pas du hasard du monde (même vainqueur dans 37 rejeux sur 40) : c'est la lignée qui compte, pas l'espèce. Ce qui gagne : la population qu'une lignée tient seule (79 % des duels) ; les lignées rapides perdent presque tout. Les capteurs de faim et de bruit ne donnent aucun avantage mesurable ; la mémoire est un vrai handicap (`complet` gagne 44 duels tranchés sur 45 contre elle en 2×2) ([Duels d'espèces et lignées](#duels-despèces-et-lignées)).

**Complexité des réseaux.** Elle monte longtemps : la non-linéarité passe de 0,13 à 50 000 ticks à 0,36 vers 700 000, alors que le nombre d'entrées utilisées reste vers 6 sur 9. Des cerveaux plus gros (12 ou 16 neurones cachés au lieu de 6) ne sont pas plus complexes et ne gagnent pas plus. Parmi les réglages, la nourriture décide de la survie, la vision et la mutation de la complexité ; les préréglages validés sont dans `presets/` ([Complexité des réseaux et réglages](#complexité-des-réseaux-et-réglages)).

**Niches et régimes.** Avec une seule nourriture, une espèce élimine toujours l'autre. Avec deux sortes de nourriture et un gène de régime, deux espèces coexistent dans 45 % des graines quand leurs fondateurs sont spécialistes (21 sur 47, contre 17 % avec des régimes au hasard, p = 0,009), chacune sur sa nourriture. Une seule espèce se scinde en deux groupes de spécialistes quand le régime mute assez (0,15 : 12 graines sur 12). Si une nourriture est rare et riche et l'autre abondante et pauvre, à énergie égale, le groupe de la rare est plus petit, plus lent, mange moins souvent et choisit sa nourriture par sa valeur plutôt que par sa distance. Avec 3 ou 4 sortes et une mutation du régime de 0,15, le nombre de groupes suit le nombre de niches (3 groupes dans 12 graines sur 12 avec 3 sortes) ; avec une mutation faible, c'est l'histoire du départ qui décide ([Niches et régimes](#niches-et-régimes)).

**Prédateurs.** En 1×1 ils s'éteignent presque toujours (1 graine sur 16 en garde), en 2×2 ils tiennent dans 4 graines sur 16, et un monde 3×3 ne fait pas mieux : le goulot est la fondation de leur population. Des prédateurs déjà évolués passent ce départ mais surexploitent les proies et s'effondrent (1 graine sur 46 les garde) ; des refuges que les proies ne voient pas (5 à 19 % de la surface) n'y changent presque rien. Quand ils durent : cycles de Lotka-Volterra, proies qui se détournent d'eux et deviennent deux fois plus rapides ([Prédateurs](#prédateurs)).

**Calcul.** Un tick en 2×2 (~1 350 créatures) est passé de 10,7 à 2,2 ms, avec des résultats identiques au bit près : état des créatures dans des tableaux permanents, grille spatiale, Numba ([Calcul](#calcul)).

## Lancer une expérience

```bash
python -m experiments.run --name <nom> --seeds 1 2 3 4 --ticks 120000 [--set FOOD_COUNT=30 MUTATION_STD=0.2]
python -m experiments.run --name suite --from-population saves/populations/<fichier>.npz
python -m experiments.summary experiments/results/<run A> experiments/results/<run B>
python -m experiments.jardin <population.npz> aleatoire --densities 30 280
python -m experiments.gradient experiments/results/<run>/seed_*/population_finale.npz
python -m experiments.run ... --replica 1         # mêmes fondateurs, autre hasard du monde
python -m experiments.run ... --shift 1 --from-population <A>/seed_{seed}/... <B>/seed_{pair}/...   # duels croisés
python -m experiments.pause [reprise|etat]        # mettre en pause / reprendre les expériences en cours
python -m experiments.progress [--suivre]         # barre d'avancement des lots et runs en cours
python -m experiments.run --name cout --varie ENERGY_MOVE_COST=0.015,0.03,0.06   # 3 runs à la suite
python -m experiments.lot "--name a ..." "--name b ... {run:a}/seed_{seed}/population_finale.npz"   # runs différents
```

**Plusieurs runs d'une seule commande**, sans fichier : `--varie NOM=V1,V2,...` fait un run par valeur (`cout_0.015`, `cout_0.03`...), `--replica 1 2` et `--shift 0 1 2` un run par valeur (`_r1`, `_s0`...) ; plusieurs à la fois : toutes les combinaisons. Pour des runs qui diffèrent autrement (autres espèces, un run qui part des populations d'un autre) : `experiments.lot` avec un run entre guillemets par argument, ou un fichier texte d'une ligne par run (`experiments/lots/exemple.txt`). Dans les deux cas : barre globale puis une barre par run.

**Lots** : des runs entre guillemets, ou un fichier texte d'une ligne par run (les arguments de `experiments.run`, `#` pour un commentaire, `\` en fin de ligne pour continuer). `{run:NOM}` est remplacé par le dossier de résultats du run `NOM` du même lot, pour partir des populations d'un run précédent. Tout le lot est vérifié avant le premier run (une faute de frappe ne tombe pas après des heures). Le plan va dans `experiments/results/lots/<date>_<fichier>.json`, la sortie des runs dans le `.log` à côté. Un run en échec arrête le lot. Affichage :

```
Lot exemple  [########------------]  38 %   1/3 runs  9 min 12, reste ~15 min 01
  seul_complet       [####################] 100 %   4/4 graines  6 min 40
  seul_complet_faim  [#######-------------]  33 %   0/4 graines  2 min 32, reste ~5 min 04
  duel_evolues       [--------------------]   0 %  en attente
```

La barre globale pèse chaque run par son coût estimé (graines × ticks × surface du monde) : un run en 2×2 compte 4 fois un run en 1×1.

**Avancement** : `experiments.run` affiche une barre pendant qu'il tourne (`[###############-----]  75 %  12/16 graines  6 min 10, reste ~2 min 03`), redessinée sur place dans un terminal, une ligne tous les 10 % dans un fichier de log. Pour un run lancé ailleurs (en fond, autre terminal) : `python -m experiments.progress` montre les lots en cours (barre globale, puis une barre par run) et les runs lancés seuls, `--suivre` la redessine toutes les 5 s en haut de l'écran (lignes coupées à la largeur du terminal). Elle est lue sur le disque (dernière ligne de `timeline.csv` de chaque graine) : précise à `SAMPLE_TICKS` près, et le temps restant compte aussi les pauses.

**Pause** : `python -m experiments.pause` arrête net toutes les expériences en cours et leurs processus de graines (plus aucun calcul), `python -m experiments.pause reprise` les relance exactement où elles étaient (mêmes résultats que sans pause), `etat` les liste. Une pause ne survit pas à l'extinction ou au redémarrage de l'ordinateur : le run en cours est alors perdu (les graines déjà finies restent sur le disque).

Chaque run écrit `experiments/results/<date>_<nom>/` : `run.json` (commande, commit, toutes les constantes), un `timeline.csv` par graine, `summary.csv` (moyenne et écart-type entre graines), et la population finale. Les `run.json`, `summary.csv` et `stats.csv` sont versionnés dans git (de quoi retrouver les chiffres cités ici) ; les `timeline.csv` bruts (un par graine, ~37 Mo) ne le sont plus : ceux des expériences de novembre 2026 sont archivés dans la release [`resultats-bruts-2026-11`](https://github.com/Jul1111/EvolutionGame/releases/tag/resultats-bruts-2026-11) (`curl -L -o timelines.zip https://github.com/Jul1111/EvolutionGame/releases/download/resultats-bruts-2026-11/experiments-results-timelines.zip && unzip timelines.zip` depuis la racine du dépôt les remet en place) ; les populations finales `.npz` ne le sont pas, à garder à part si une expérience doit être rejouée à partir d'elles. Durée d'une graine de 120 000 ticks (8 graines en parallèle sur 8 cœurs), avant l'optimisation du 23/11 : ~2 min en 1×1, ~12 min en 2×2 ; ~7 min en 1×1 sur 2 cœurs. Depuis, environ 4 fois moins en 2×2 (section « Coût du calcul »). Lancer les longs runs depuis un terminal.

`experiments.jardin` et `experiments.gradient` reprennent une population dans le monde de son run : toutes les valeurs de son `run.json` (le jardin ne change que la densité, sans naissances ni vieillesse). Une population sans `run.json` (sauvegardée depuis le jeu) prend `config.py`. Le script affiche la source des réglages utilisée. Avant le 22/11, ils prenaient toujours `config.py`.

Deux expériences dont les intervalles (± écart-type) se recouvrent ne sont pas départagées : ajouter des graines avant de conclure.

## Population, goulot et plafond

### Évolution continue, ancienne règle de nourriture (08/11/2026, historique)

Ces chiffres datent d'avant « la nourriture qui suit la population » (21/11), le calcul par lot (09/11), `FOOD_COUNT = 60` et le plafond par écran (22/11) : ils décrivent un autre réglage du monde. Avec la règle actuelle, la population d'équilibre en 1×1 est ~204 (pas 283) et la vitesse reste ~1 (pas ~0,4).

- **Calibrage** : depuis des réseaux au hasard, seuil de reproduction 150 → extinction. Seuil 120 : 2 extinctions sur 8 graines avec 30 nourritures, 0 sur 8 avec 40.
- **Équilibre** (4 graines × 120 000 ticks) : 0 extinction. Goulot au départ (200 → 20-50), puis population stable vers 283 ± 18 à partir de 60 000-80 000 ticks, sans que le plafond serve. À l'équilibre, ~2 repas par 1000 ticks de vie, soit à peu près la dépense d'une créature lente : la nourriture règle la population.
- **Chute de la vitesse** (de 2-3 à ~0,4 à l'équilibre) :
  - Jardin commun (mêmes génomes évolués, sans naissances) : vitesse 1,1-1,5 à 30 créatures, 0,4-0,6 à 280. Les réseaux au hasard ne réagissent presque pas (1,54 contre 1,42). La chute est donc surtout un **comportement appris par l'évolution qui dépend de la densité** (plasticité), pas un ralentissement figé dans les gènes.
  - Gradient de sélection à l'équilibre (4 populations, ~1 500 morts chacune) : pas de lien simple entre lenteur et nombre de petits (rho moyen +0,07 ± 0,11). Les plus lents (vitesse ~0,1) et les plus rapides (~0,7-1) ont le moins de petits, les intermédiaires (0,2-0,5) le plus : forme de **sélection stabilisante**. Corrélation seulement : les plus lents sont peut-être lents parce qu'affaiblis.
  - Limites : 2 tirages par condition du jardin, une seule suite par population pour le gradient.

### Équilibre avec la nourriture qui suit la population (22/11/2026)

Même protocole que l'équilibre du 08/11 (4 graines × 120 000 ticks, réglages de `config.py`), avec le code actuel : `experiments/results/20261122_013320_equilibre_refonte`.

- **2 extinctions sur 4** (graines 1 et 2, aux ticks 8 064 et 7 186), contre 0 sur 4 le 08/11. Dans la timeline, les naissances restent à 0-1 par relevé pendant des milliers de ticks après le départ : le goulot du début ne se referme pas. Les graines 3 et 4 passent le goulot.
- **Graines survivantes (2)** : population 181 ± 8 (283 ± 18 le 08/11), vitesse moyenne 1,15 ± 0,25 (0,41 ± 0,15), âge moyen à la mort 2 023 ticks (2 949). Le 08/11 la vitesse tombait à ~0,4 à l'équilibre ; ici elle reste plus haute et la population plus basse.
- **Ce n'est pas dû au rangement du code** : le même run sur le dernier commit d'avant les refactorings (`b2ba45a`, « Nourriture qui suit la population ») donne exactement les mêmes chiffres, mêmes ticks d'extinction compris. L'écart avec le 08/11 vient donc de ce changement de règle de nourriture (et du calcul par lot du 09/11), pas du refactoring.
- **Limites** : 2 graines survivantes seulement, donc aucune conclusion sur la vitesse ou la population d'équilibre ; une seule configuration testée. À faire : refaire le calibrage du goulot (nourriture au départ, seuil de reproduction) avec 8 graines ou plus avant de toucher aux réglages.

### Calibrage du goulot de départ (22/11/2026)

Question : quel réglage fait passer le goulot du départ (200 fondateurs au hasard → quelques dizaines) sans dérégler l'équilibre ? Mêmes graines 1 à 8 pour toutes les variantes (comparaison appariée), un réglage changé à la fois. Résultats : `experiments/results/20261122_01*_calib_*`.

**Balayage, 8 graines × 30 000 ticks** (les extinctions arrivent toutes avant 25 000 ticks) :

| Variante | Extinctions |
|---|---|
| actuelle (`FOOD_COUNT=40`, `FOOD_ENERGY=30`, seuil 120) | 4/8 |
| `FOOD_COUNT=60` | 0/8 |
| `FOOD_ENERGY=45` | 0/8 |
| `FOOD_COUNT=60`, `FOOD_COUNT_MIN=25` | 0/8 |
| `INITIAL_POPULATION=300` | 1/8 |
| `REPRO_THRESHOLD=100` | 1/8 |
| `REPRO_THRESHOLD=110` | 2/8 |
| `MATURITY_AGE=300` | 2/8 |
| `FOOD_RESPAWN_DELAY=30` | 3/8 |

Seule la quantité de nourriture fait une différence nette. Les autres (1 à 3 sur 8 contre 4 sur 8) ne se distinguent pas de la référence à 8 graines.

**Équilibre, 8 graines × 120 000 ticks** (moyenne des 10 derniers relevés des graines survivantes, ± écart-type entre graines) :

| Variante | Extinctions | Population | Vitesse | Repas / 1000 ticks | Âge à la mort |
|---|---|---|---|---|---|
| actuelle | 4/8 | 180 ± 6 | 1,19 ± 0,15 | 1,67 | 1 962 |
| `FOOD_COUNT=60` | 0/8 | 204 ± 27 | 1,49 ± 1,03 | 1,81 | 1 890 |
| `FOOD_ENERGY=45` | 0/8 | 231 ± 12 | 1,01 ± 0,24 | 1,10 | 1 842 |

- `FOOD_COUNT=60` ne change que la nourriture des petites populations (le départ, l'après-effondrement) : le plancher reste à 15 par écran. L'équilibre bouge peu (+13 % de population). Une graine (la 2) part sur une autre stratégie : 142 créatures à vitesse ~3,9, contre ~1 pour les autres, d'où le grand écart-type de la vitesse.
- `FOOD_ENERGY=45` change toute la partie (chaque repas vaut 50 % de plus) : population plus haute (+28 %) et homogène, moins de repas nécessaires.
- Le plafond (400) ne bloque aucune naissance dans les trois cas.
- **Limites** : 8 graines, une seule valeur testée par levier, pas de combinaison. 0/8 n'exclut pas un taux d'extinction de quelques pour cent.
- **Retenu** : `FOOD_COUNT = 60` dans `config.py` (le changement le plus ciblé : il ne touche pas le plancher).

### Goulot en monde 2×2, duel d'espèces (22/11/2026)

Vérification du calibrage hors du cadre où il a été fait : réglages d'une partie jouée (`WORLD_SCALE=2`, `VISION_FOV_DEGREES=60`, espèces `complet` et `complet_faim`), 8 graines × 120 000 ticks. Résultats : `experiments/results/20261122_02*_mes_reglages_*`.

| `FOOD_COUNT` | Extinctions | Population | Naissances bloquées par le plafond | `complet_faim` éteinte |
|---|---|---|---|---|
| 40 | 4/8 (ticks 9 300 à 18 900) | 400 | ~33 000 par graine | 4 sur les 4 survivantes |
| 60 | 0/8 | 400 | ~40 000 par graine | 5/8 |

- Le goulot se comporte comme dans le monde 1×1 : 4 sur 8 à 40, 0 sur 8 à 60. Le calibrage tient dans ce cadre.
- **À l'équilibre, le plafond `POP_MAX` (400) limite la population, pas la nourriture** : toutes les graines survivantes sont à 400, et des dizaines de milliers de naissances sont refusées. Dans un monde 2×2, la nourriture est 4 fois plus abondante mais le plafond ne change pas.
- **Duel** : dans chaque graine, une espèce finit par occuper tout le monde. Avec `FOOD_COUNT=60`, `complet` gagne 5 graines sur 8 et `complet_faim` 3 sur 8 : pas de vainqueur net à 8 graines.
- **Limites** : un seul cadre de partie ; le plafond fausse toute mesure de l'équilibre (population, vitesse) dans ce monde.

### Plafond proportionnel à la surface du monde (22/11/2026)

Même partie (2×2, 60°, `complet` + `complet_faim`, `FOOD_COUNT=60`) avec `POP_MAX=1600`, soit 400 × 4 écrans : ce que donnerait un plafond qui grandit avec le monde. 8 graines × 120 000 ticks. Résultats : `experiments/results/20261122_121405_mes_reglages_plafond1600`.

| Plafond | Extinctions | Population (10 derniers relevés) | Maximum atteint | Naissances refusées | Temps par graine |
|---|---|---|---|---|---|
| 400 | 0/8 | 400 | 400 | ~40 000 | ~720 s |
| 1 600 | 0/8 | 444 ± 29 | 438 à 505 | 0 | ~720 s |

- **La nourriture reprend la main** : sans plafond qui bloque, la population se fixe vers 440, bien en dessous de 1 600. Le plafond à 400 ne retenait que de peu une population qui en voulait ~10 % de plus.
- **Pourquoi pas ~4 × 200** : `FOOD_PRESSURE_POP` (300) compte les créatures du monde entier, sans tenir compte de sa taille. Dès 300 créatures nées, un monde 2×2 descend au plancher (15 par écran), comme un monde 1×1. La population d'un grand monde est donc tenue par cette règle, pas par la surface.
- **Coût** : aucun dans ce cadre, le temps de calcul ne bouge pas (la population ne monte que de 10 %).
- Le duel donne la même répartition qu'avec le plafond à 400 (`complet` 5 graines sur 8).
- **Limites** : un seul monde (2×2) ; en 3×3, le plafond proportionnel vaudrait 3 600, jamais testé.

### Plafond et pression de nourriture par écran (22/11/2026)

Après le passage de `POP_MAX` et `FOOD_PRESSURE_POP` en valeurs par écran (`POP_CAP`, `FOOD_PRESSURE`), même partie (2×2, 60°, `complet` + `complet_faim`), 8 graines × 120 000 ticks. Résultats : `experiments/results/20261122_123117_mes_reglages_tout_par_ecran`.

| Règle | Extinctions | Population | Naissances refusées | Temps par graine | Coût d'un tick (1 processus) |
|---|---|---|---|---|---|
| plafond 400, pression 300 (avant) | 0/8 | 400 | ~40 000 | ~720 s | ~6 ms |
| plafond 1 600, pression 300 (retenu) | 0/8 | 444 ± 29 | 0 | ~720 s | ~6 ms |
| plafond 1 600, pression 1 200 (essayé, annulé) | 0/8 | 895 ± 13 | 0 | ~1 950 s | ~17,5 ms |

- **Densité indépendante de la taille du monde** : 895 créatures sur 4 écrans, soit ~224 par écran, comme un monde 1×1 (204 ± 27). Le plafond n'est jamais atteint.
- **Duel** : `complet` l'emporte dans 7 graines sur 8 (5 sur 8 avec l'ancienne règle) ; `complet_faim` s'éteint dans 7.
- **Coût** : un tick coûte ~17,5 ms à 900 créatures (~24 ms à 1 600), contre ~6 ms à 400. C'est plus qu'une image à 60 i/s : dans le jeu, un monde 2×2 à l'équilibre tourne sous 60 images par seconde même en vitesse ×1, et les vitesses supérieures ne vont pas plus vite.
- **Limites** : coût mesuré sur une seule machine (8 cœurs, un processus par graine) ; 3×3 non testé (densité attendue ~2 000 créatures).
- **Retenu** : la pression de nourriture redevient un nombre pour le monde entier (`FOOD_PRESSURE_POP = 300`), le plafond reste par écran : un 2×2 se fixe vers 440 créatures, à ~6 ms par tick.

## Vitesse

### La vitesse avec les règles actuelles (22/11/2026)

Même protocole que le 08/11 (jardin commun, puis gradient de sélection), sur les 8 populations finales de `calib_long_nourr60` (1×1, une espèce, `FOOD_COUNT=60`, 120 000 ticks). Jardin et gradient les reprennent dans le monde de leur run (`run.json`). Sorties brutes : `experiments/results/20261122_014718_calib_long_nourr60/vitesse_jardin_gradient.txt`.

**Jardin commun** (mêmes génomes, sans naissances ni vieillesse, nourriture fixe à 60 par écran : les créatures chargées ne comptent pas dans la pression ; 3 tirages par condition, 3 000 ticks, mesure après 600) :

| Population | Vitesse à 30 | à 200 | à 280 | Écart 30 → 280 | Vitesse dans son run à l'équilibre |
|---|---|---|---|---|---|
| 1 | 2,37 | 2,00 | 1,79 | −24 % | 1,12 |
| 2 | 3,98 | 3,98 | 3,99 | 0 (vitesse max : 4) | 3,94 |
| 3 | 1,20 | 1,25 | 1,24 | 0 | 1,00 |
| 4 | 2,03 | 1,79 | 1,66 | −18 % | 1,07 |
| 5 | 2,68 | 2,41 | 2,24 | −16 % | 1,26 |
| 6 | 3,13 | 2,94 | 2,70 | −14 % | 1,69 |
| 7 | 0,54 | 0,55 | 0,54 | 0 | 0,71 |
| 8 | 2,20 | 2,06 | 1,88 | −15 % | 1,14 |
| au hasard | 1,52 | 1,60 | 1,62 | +7 % | |

- **Peu de plasticité liée à la densité** : 5 populations sur 8 ralentissent de 14 à 24 % quand la densité passe de 30 à 280, les 3 autres pas du tout. Le 08/11 c'était −60 % environ (1,1-1,5 → 0,4-0,6). Les génomes au hasard ne réagissent pas, comme alors.
- **Les lignées diffèrent beaucoup** : de 0,5 à 4 à densité égale. La vitesse dépend surtout de la lignée qui a gagné dans la graine, plus que des conditions.
- **Piste** : à densité égale (~200), les populations vont nettement plus vite dans le jardin (nourriture à 60) que dans leur run à l'équilibre (nourriture vers 28 par écran à ~210 créatures nées), par exemple 2,00 contre 1,12. Testée et confirmée ci-dessous (« Jardin à nourriture variable »).

**Jardin à nourriture variable** (mêmes populations, `--set FOOD_COUNT` à 15, 30 ou 60 par écran, densité 30 ou 200, 3 tirages ; sorties brutes : `experiments/results/20261122_014718_calib_long_nourr60/jardin_nourriture.txt`). Moyenne des populations 1, 3 à 8 (la 2 est collée à la vitesse maximale 4 dans toutes les conditions) :

| Nourriture par écran | Vitesse à 30 créatures | à 200 | Effet de la densité (30 → 200) | Repas / 1000 ticks à 200 |
|---|---|---|---|---|
| 15 | 1,09 | 0,86 | −16 % | 0,87 |
| 30 | 1,56 | 1,25 | −18 % | 1,43 |
| 60 | 2,02 | 1,86 | −6 % | 1,91 |
| génomes au hasard, 15 → 60 (à 200) | | 1,14 → 1,60 | | 0,34 → 1,37 |

- **La quantité de nourriture règle la vitesse** : de 15 à 60 nourritures par écran, à densité 200, la vitesse est multipliée par 1,8 à 2,4 selon la population (moyenne 0,86 → 1,86). La densité, à nourriture égale, ne la baisse que de 6 à 18 % en moyenne.
- **C'est appris** : les génomes au hasard ne gagnent que +40 % de vitesse dans les mêmes conditions (leurs entrées changent quand plus de nourriture est en vue), les génomes évolués +115 %.
- **Cohérent avec les runs** : à l'équilibre d'un run, la nourriture est vers 28 par écran ; le jardin à 30 nourritures donne 1,25, proche des vitesses mesurées dans les runs (0,7 à 1,7, ~1,1 en médiane). Ce qui ralentit les créatures d'une grosse population, c'est surtout la nourriture qui se raréfie, pas le nombre de voisins.
- Ce que le 08/11 attribuait à la densité était sans doute en partie un effet de nourriture par créature (nourriture fixe, plus de créatures pour se la partager).
- **Limites** : 3 tirages, 3 000 ticks par condition ; trois niveaux de nourriture ; une seule configuration (1×1).

**Gradient de sélection** (chaque population continuée 20 000 ticks, morts d'adultes après 5 000, ~1 100 à 1 550 morts chacune) :

- **rho moyen +0,27 ± 0,19**, positif dans les 8 populations (de +0,03 à +0,67) : les plus rapides laissent plus de petits. Petits par quart de vitesse, du plus lent au plus rapide, en moyenne : ~0,56 / 1,08 / 1,46 / 2,01 ; la hausse est régulière dans 7 populations sur 8.
- Le 08/11 : rho +0,07 ± 0,11, avec les intermédiaires favorisés (**sélection stabilisante**). Aujourd'hui la sélection est **dirigée vers la vitesse**.
- Corrélation seulement : une créature rapide est peut-être rapide parce qu'elle est en bonne santé (bien nourrie), pas l'inverse.

**Conclusion** : avec les règles actuelles, la vitesse est un comportement appris qui suit **la quantité de nourriture** (×2 de 15 à 60 nourritures par écran), bien plus que la densité ; elle varie aussi beaucoup entre lignées, et la sélection pousse vers les plus rapides. Le 08/11 décrivait un autre monde (nourriture fixe, sans `FOOD_COUNT` élevé pour les petites populations).

**Limites** : une seule configuration (1×1, une espèce) ; 3 tirages par condition du jardin ; une seule suite par population pour le gradient ; nourriture du jardin fixée à son maximum.

### La vitesse dans le temps : coureurs et économes (23/11/2026)

Les 62 populations évoluées seules de la section précédente (4 espèces, 1×1), relevé tous les 600 ticks. Sorties et script : `experiments/results/20261122_150050_seul_complet/vitesse_dans_le_temps.txt`.

Hypothèse testée : une « tragédie des communs », où chaque créature gagnerait à courir et où la population s'accélérerait peu à peu en tenant de moins en moins de monde. **Elle ne tient pas.**

| | Lignées | Vitesse 10-20k / 40-60k / 100-120k ticks | Population 10-20k / 40-60k / 100-120k |
|---|---|---|---|
| Rapides à la fin (> 2,5) | 11 | 2,94 / 3,70 / 3,54 | 85 / 120 / 149 |
| Les autres | 51 | 2,87 / 2,49 / 1,34 | 92 / 145 / 203 |

- **Presque toutes les populations partent vite** (~2,9 au début, 55 sur 62 dépassent 2,5 dans les 25 000 premiers ticks), **puis la plupart ralentissent** pendant que leur population monte : corrélation vitesse-population dans le temps négative dans 54 sur 62 (−0,65 en moyenne).
- **Les lignées rapides sont celles qui restent bloquées** dans le régime du départ, presque à la vitesse maximale (4) : elles ne s'accélèrent pas au fil du temps, elles ne ralentissent jamais.
- **À la fin, la vitesse fixe presque la population** : corrélation −0,97 entre populations. Le coût du mouvement (0,03 par unité de vitesse, contre 0,04 à l'arrêt) fixe ce qu'une même nourriture peut faire vivre : un coureur à 4 dépense 2,3 fois plus qu'un marcheur à 1.
- **Tension avec le gradient de sélection** (rho +0,27 vers la vitesse, section « La vitesse avec les règles actuelles ») : si les plus rapides laissaient vraiment plus de petits pour des raisons héritables, les populations s'accéléreraient. Or 51 sur 62 ralentissent. La vitesse d'une créature est sans doute surtout un effet de son état (une créature qui voit de la nourriture et a de l'énergie accélère et se reproduit), pas de ses gènes.

### Coût du mouvement : un levier pour la vitesse (23/11/2026)

`complet` seul, 1×1, 16 graines × 120 000 ticks, `ENERGY_MOVE_COST` de 0,015 à 0,06 (0,03 = réglage actuel, run `seul_complet`). Résultats : `experiments/results/20261123_0*_cout_mouvement_*` ; sorties et script : `experiments/results/20261123_015215_cout_mouvement_06/cout_mouvement.txt`.

| Coût par unité de vitesse | Extinctions | Vitesse (médiane) | Population | Coureurs (> 2,5) | Population d'un coureur |
|---|---|---|---|---|---|
| 0,015 | 0/16 | 2,38 | 208 ± 10 | 7/16 | 190 à 210 |
| **0,03** (actuel) | 1/16 | 1,18 | 205 ± 20 | 1/15 | 142 |
| 0,045 | 3/16 | 0,87 | 197 ± 26 | 1/13 | 113 |
| 0,06 | 6/16 | 0,73 | 188 ± 33 | 1/10 | 94 |

- **Le coût règle la vitesse, pas la population** : la vitesse médiane est divisée par 3 de 0,015 à 0,06, la population des lignées lentes bouge peu (215 → 199).
- **À bas coût, courir n'est plus un piège** : à 0,015, 7 lignées sur 16 courent, et elles tiennent presque autant de monde que les autres (190 à 210). Les vitesses varient sans que ça coûte de la population.
- **À haut coût, le piège du coureur s'aggrave** : il en reste une par réglage, bloquée près de 4, qui tient de moins en moins de monde (142 → 94).
- **Un coût élevé tue au départ** : toutes les extinctions ont lieu avant 13 000 ticks, dans le goulot (3/16 à 0,045, 6/16 à 0,06). Les fondateurs au hasard bougent beaucoup et s'épuisent avant d'apprendre.
- **Pour le jeu** : 0,03 est un compromis. Moins (0,015-0,02) donne des mondes plus variés en vitesse et sans extinction ; plus donne des mondes lents mais des débuts risqués.

## Duels d'espèces et lignées

### Duel `complet` contre `complet_faim` sur 16 graines (22/11/2026)

Partie 2×2, 60°, règles actuelles, 120 000 ticks, 100 fondateurs de chaque espèce. Graines 1 à 8 : `experiments/results/20261122_121405_mes_reglages_plafond1600` (lancé avec `POP_MAX=1600` pour le monde entier, l'équivalent exact du plafond actuel de 400 par écran en 2×2 ; l'optimisation de la vision ne change aucun bit). Graines 9 à 16 : `experiments/results/20261122_135654_duel_graines_9_16`.

| Graines | `complet` gagne | `complet_faim` gagne | Perdante éteinte au tick |
|---|---|---|---|
| 1 à 8 | 5 | 3 | 6 000 à 70 200 |
| 9 à 16 | 5 | 3 | 12 600 à 42 600 |
| **Total** | **10** | **6** | médiane ~17 000 |

- **Pas de vainqueur** : 10 sur 16 pour `complet`, soit 62 % (intervalle de confiance à 95 % : 39 à 82 %). Sous l'hypothèse d'espèces aussi bonnes l'une que l'autre, un écart au moins aussi grand arrive 45 fois sur 100. Le capteur de faim n'apporte rien de mesurable dans ce monde, ni en bien ni en mal.
- **Toujours un seul survivant** : dans les 16 graines, une espèce disparaît, le plus souvent avant 30 000 ticks. Le vainqueur semble se décider tôt, à la sortie du goulot, plutôt que par un avantage durable.
- Les 8 nouvelles graines reproduisent exactement la répartition des 8 premières (5 contre 3) ; population 439 ± 25, comme avant.
- **Limites** : un seul monde (2×2, 60°) ; avec un écart réel de quelques points, il faudrait une centaine de graines pour le voir.

**Le capteur de faim marche-t-il ?** Mesuré sur les 6 populations `complet_faim` gagnantes (sorties brutes et script : `experiments/results/20261122_135654_duel_graines_9_16/capteur_faim.txt`) :

| Mesure | Résultat |
|---|---|
| Valeur de l'entrée « Faim » pendant une partie | 0,02 en moyenne ; au-dessus de 0,05 seulement 8 à 11 % du temps ; jamais à 1 |
| Écart des sorties entre faim forcée à 0 et à 1 | virage 0,15 à 0,47, vitesse 0,26 à 0,35 : autant ou plus que pour l'énergie (0,09 à 0,20 ; 0,14 à 0,42) |
| Capteur coupé (forcé à 0), même graine, 20 000 ticks | population et vitesse à ±5 % près, écarts dans les deux sens selon la population |

- Le capteur n'est pas cassé, et le réseau réagirait à lui (ses poids ne sont pas nuls).
- Mais l'entrée reste collée près de 0, à cause de son échelle. La nourriture est pourtant hors de vue 81 % du temps (`blind_frac`) ; seulement, ces moments sont courts (~12 ticks en moyenne : la créature tourne et en aperçoit vite une), alors que l'entrée met `HUNGER_SCALE` = 600 ticks à monter jusqu'à 1. Elle dépasse donc rarement quelques centièmes.
- D'où, sans doute, le duel nul : avec cette échelle, le capteur ne distingue pas « rien vu depuis 5 ticks » de « rien vu depuis 50 ». Test avec une échelle de 60 ticks : section suivante.
- (Corrigé le 22/11 : une première version disait qu'une nourriture est « presque toujours en vue », ce que `blind_frac` dément.)
- Limite : la population monte au-dessus de l'équilibre (500 à 590) pendant ces 20 000 ticks, car les créatures rechargées ne comptent pas dans la pression de nourriture ; c'est le même biais dans les deux bras.

### Duel avec un capteur de faim à la bonne échelle (22/11/2026)

Même duel (2×2, 60°, 16 graines, 120 000 ticks), avec `HUNGER_SCALE=60` au lieu de 600 : l'entrée « Faim » atteint 1 après 1 s sans nourriture en vue au lieu de 10 s, à l'échelle des moments réels sans rien voir (4 ticks en médiane, 31 au 90e centile). Résultats : `experiments/results/20261122_142633_duel_faim_echelle60` (avec `capteur_faim.txt`).

| Échelle | `complet` gagne | `complet_faim` gagne | Les deux encore là | Entrée « Faim » moyenne | Population quand on coupe le capteur |
|---|---|---|---|---|---|
| 600 ticks (défaut) | 10 | 6 | 0 | 0,02 | ±5 %, dans les deux sens |
| 60 ticks | 9 | 6 | 1 (graine 6, `complet` à 68 %) | 0,17 (au-dessus de 0,05 54 % du temps) | −1 à −5 % dans les 6 populations |

- **Toujours pas de vainqueur** : `complet` élimine l'autre espèce dans 9 graines, `complet_faim` dans 6, et une graine garde les deux (10 contre 6 en comptant l'espèce majoritaire, comme avec l'échelle par défaut). Les gagnants changent d'une graine à l'autre, pas le total.
- **Mais le capteur sert un peu** : avec l'échelle de 60, le couper fait baisser la population de chacune des 6 populations `complet_faim` gagnantes (−2,5 % en moyenne). Six baisses sur six arrivent une fois sur 32 au hasard. Avec l'échelle de 600, les écarts allaient dans les deux sens.
- **Pourquoi le duel ne le montre pas** : un avantage de quelques pour cent de population ne pèse rien face au hasard du départ, qui décide du vainqueur avant 30 000 ticks dans presque toutes les graines. Il faudrait des centaines de graines pour le voir dans un duel.
- **Limites** : un effet de quelques pour cent sur une seule suite par population ; la population de ces suites dépasse l'équilibre (500 à 600, créatures rechargées hors pression de nourriture), même biais dans les deux bras.
- **Retenu** : `HUNGER_SCALE = 60` dans `config.py`.

### Duels de populations évoluées : faim, bruit, mémoire contre `complet` (22/11/2026)

Nouveau protocole, pour enlever la loterie du goulot de départ : chaque espèce évolue d'abord **seule**, 16 graines × 120 000 ticks (1×1, réglages actuels, dont `HUNGER_SCALE = 60`) ; puis chaque duel part de 100 créatures évoluées de chaque espèce, tirées des populations finales de même numéro de graine (`--from-population` avec deux fichiers), et dure 120 000 ticks. Résultats : `experiments/results/20261122_15*_seul_*` et `experiments/results/20261122_15*_duel_evolues_*`.

**Seules** (moyenne des 10 derniers relevés) : les quatre espèces se valent.

| Espèce | Extinctions | Population | Vitesse |
|---|---|---|---|
| `complet` | 1/16 | 206 ± 21 | 1,36 ± 0,79 |
| `complet_faim` | 0/16 | 193 ± 23 | 1,76 ± 0,92 |
| `complet_bruit` | 1/16 | 187 ± 28 | 2,05 ± 1,08 |
| `complet_memoire` | 0/16 | 202 ± 18 | 1,38 ± 0,71 |

**Duels** (une graine éteinte seule n'a pas de duel : 15, 14 et 15 duels) :

| Contre `complet` | `complet` gagne | L'autre gagne | Les deux restent | Élimination (médiane) | p (bilatéral) |
|---|---|---|---|---|---|
| `complet_faim` | 9 (+1 mixte) | 5 | 1 | 24 300 ticks | 0,30 |
| `complet_bruit` | 8 (+1 mixte) | 5 | 1 | 18 600 ticks | 0,42 |
| `complet_memoire` | 10 (+1 mixte) | 4 | 1 | 51 900 ticks | 0,12 |
| **Total** | **30 sur 44** (espèce majoritaire) | 14 | | | 0,02 |

- **Aucun duel ne tranche seul.** Ensemble, `complet` l'emporte 30 fois sur 44 contre les espèces qui ont une entrée ou une mémoire en plus (p = 0,02). C'est un indice qu'une entrée en plus ne paie pas, voire coûte un peu (plus de poids à muter, plus de bruit), pas une preuve : les trois duels d'une même graine partagent la même population `complet`, et trois comparaisons regroupées gonflent la chance d'un faux positif.
- **Pas de lignée `complet` « championne »** : sur les 14 graines communes aux trois duels, `complet` bat ses trois adversaires dans 4 graines (4,4 attendues si les duels étaient indépendants) et les perd tous dans 1 (0,4 attendue : la graine 2, éliminée en moins de 12 000 ticks les trois fois).
- **Le nouveau protocole ne rend pas les duels plus nets** : une espèce élimine toujours l'autre, vite (médiane 18 600 à 51 900 ticks, soit environ 10 à 27 durées de vie de ~1 900 ticks), et le sens change d'une graine à l'autre, comme avec des fondateurs au hasard (10 contre 6). Le vainqueur dépend surtout de la paire de lignées qui se rencontrent (les lignées d'une même espèce vont de 0,5 à 4 en vitesse), bien plus que de l'espèce.
- **Limites** : 1×1 seulement ; un seul tirage de duel par paire de populations ; comparaison regroupée.
- Pour séparer l'effet de l'espèce de celui de la lignée, il faudrait faire se rencontrer chaque population de l'une avec plusieurs de l'autre (seed *i* contre seed *j*), ou mesurer une valeur sélective par remplacement d'entrées plutôt que par duel. Fait : section suivante.

### Rejeux et duels croisés : chance, lignée ou espèce ? (22/11/2026)

Suite de la section précédente, mêmes populations évoluées seules, mêmes réglages (1×1, 120 000 ticks). Résultats : `experiments/results/20261122_2*_rejeu*` et `experiments/results/20261122_2*_croise*` ; tableaux complets et scripts : `experiments/results/20261122_230145_croise3_complet_memoire/rejeux_croises.txt`.

- **Rejeux** (`--replica 1` et `2`) : mêmes fondateurs, autre hasard du monde (positions, nourriture, mutations).
- **Duels croisés** (`--shift 1`, `2`, `3`) : la population `complet` de la graine *i* rencontre la population adverse de la graine *j* placée 1, 2 ou 3 rangs plus loin. Avec le duel d'origine, chaque lignée rencontre 4 adversaires différents.

**1. Le hasard du monde ne décide presque rien.** Sur les duels tranchés au moins deux fois, le même camp gagne à chaque rejeu dans 37 cas sur 40 (13/14 contre faim, 12/13 contre bruit, 12/13 contre mémoire). Une fois les fondateurs choisis, l'issue est écrite : ce sont les lignées, pas la chance du monde.

**2. Duels croisés** (151 duels tranchés, décalages 0 à 3) :

| Contre `complet` | `complet` gagne | Prédit par la lignée `complet` | Prédit par la lignée adverse | Lignées adverses battues en majorité |
|---|---|---|---|---|
| `complet_faim` | 32 sur 51 (63 %) | 70 % | 88 % | 9 sur 16 |
| `complet_bruit` | 30 sur 48 (62 %) | 62 % | 81 % | 8 sur 15 |
| `complet_memoire` | 39 sur 52 (75 %) | 79 % | 91 % | 13 sur 16 (p = 0,02) |

« Prédit par la lignée » : le vainqueur d'un duel deviné d'après les autres duels de cette lignée (sans celui-là). Répondre toujours « l'espèce majoritaire » donne 63 %, 62 % et 75 %.

- **La lignée adverse explique la plupart des issues** (81 à 91 % de bonnes prédictions), la lignée `complet` beaucoup moins (62 à 79 %, à peine mieux que la majorité). Une population faim, bruit ou mémoire est « forte » ou « faible » quel que soit le `complet` d'en face ; les populations `complet` d'un même run se ressemblent davantage. Exception : la population `complet` de la graine 2 perd ses 12 duels.
- **`complet_memoire` est vraiment plus faible** : 13 de ses 16 lignées perdent la majorité de leurs duels contre des `complet` variés (test du signe au niveau des lignées, p = 0,02 ; les duels d'une même lignée ne comptent pas comme indépendants). La mémoire coûte : sans doute plus de poids à faire évoluer pour un bénéfice nul dans ce monde.
- **Faim et bruit : pas d'effet d'espèce.** 9 lignées faim sur 16 et 8 lignées bruit sur 15 perdent en majorité : le hasard. L'avantage apparent de `complet` (62-63 % des duels) vient de quelques lignées adverses faibles, qui perdent tous leurs duels.
- Le 30 sur 44 de la section précédente mélangeait donc un vrai handicap (mémoire) et deux nuls (faim, bruit).
- **Limites** : 1×1 ; une population évoluée par graine et par espèce (16 lignées) ; les décalages réutilisent les mêmes lignées, d'où des tests au niveau des lignées plutôt que des duels.

### Ce qui fait une lignée forte, et à quoi sert la mémoire (22/11/2026)

**1. Traits mesurés seul contre résultats en duel.** Pour chacun des 151 duels croisés, on compare les deux populations telles qu'elles étaient seules (moyenne des 10 derniers relevés de `seul_*`). Sorties et script : `experiments/results/20261122_230145_croise3_complet_memoire/lignees.txt`.

| Trait (mesuré seul) | Le camp où il est le plus élevé gagne |
|---|---|
| Population | **79 %** (120 sur 151) |
| Âge moyen à la mort | 72 % |
| Part du temps sans nourriture en vue | 72 % |
| Taille, génération max | 56 %, 44 % (aucun lien) |
| Enfants, morts de faim | 34 %, 35 % |
| Énergie moyenne | 28 % |
| Vitesse | **26 %** : le plus rapide perd 3 fois sur 4 |
| Nourriture mangée par créature | 21 % |

- **La population qu'une lignée tient seule prédit le duel** (79 %, de même contre faim, bruit et mémoire). Une lignée gagne si elle fait vivre plus de créatures avec la même nourriture : des créatures lentes, économes, qui vivent longtemps et mangent peu chacune.
- **Les lignées rapides perdent presque tout** : les 10 lignées sur 62 qui roulent à plus de 2,5 gagnent 6 % de leurs duels. Seules, elles ne tiennent que 151 créatures contre 206. Contraste avec la sélection *dans* une population, qui pousse vers la vitesse (section « La vitesse avec les règles actuelles ») : courir rapporte à l'individu face à ses voisins, mais une population de coureurs nourrit moins de monde et perd face à une population d'économes.
- **La mémoire perd au-delà de ce que prédit la population** : 9 duels où la population mémoire était plus nombreuse seule mais a perdu, contre 4 pour faim et 3 pour bruit.

**2. La mémoire sert-elle ?** Sur les 16 populations `complet_memoire` évoluées seules, puis en duel avec la mémoire coupée (entrées de mémoire forcées à 0 à chaque tick). Sorties et script : `experiments/results/20261122_232435_duel_memoire_coupee/sonde_memoire.txt`.

- **Les cellules de mémoire sont actives** : valeur absolue moyenne 0,52 à 0,93, écart-type 0,2 à 0,6 ; remplacer la mémoire réelle par 0 change les sorties autant que faire passer l'énergie de 0 à 1 (virage 0,11 à 0,39, vitesse jusqu'à 0,94).
- **Seule, la couper coûte** : population −3,1 % en moyenne (deux mondes par population, ticks 5 000 à 20 000), plus basse dans 13 populations sur 16 (p = 0,02).
- **En duel, la couper fait perdre plus et plus vite** : contre les mêmes `complet` (15 duels d'origine), `complet` gagne 12 fois (au lieu de 10), `complet_memoire` 1 fois (au lieu de 4), les deux restent 2 fois ; élimination médiane 17 400 ticks au lieu de 51 900. Les 3 graines où la mémoire gagnait (1, 3, 14) basculent.
- **Donc la mémoire n'est pas un poids mort** : les réseaux qui l'ont s'en servent et en dépendent. Le handicap de l'espèce vient de ce que l'évolution en fait : avec 2 entrées et 2 sorties de plus qui se rebouclent, elle trouve des réseaux moins bons dans l'ensemble que ceux de `complet`, même s'ils tirent parti de leur mémoire. Le gain de la mémoire (quelques %) ne compense pas.
- **Limites** : la coupure ne montre que la dépendance d'un réseau à sa mémoire, pas ce qu'aurait donné une espèce sans mémoire partie du même point ; 1×1.

### Mémoire contre `complet` en 2×2 à 60° (23/11/2026)

Même protocole qu'en 1×1, dans un autre cadre : monde 2×2, champ de vision 60°. `complet` et `complet_memoire` évoluent seules (16 graines × 120 000 ticks), puis duels croisés 100 + 100 aux décalages 0, 1 et 2 (48 duels, chaque lignée contre 3 adversaires). Lancé comme un lot (`experiments.lot`). Résultats : `experiments/results/20261123_*_2x2_*` ; sorties et script : `experiments/results/20261123_114711_2x2_croise_complet_memoire_s2/analyse_2x2.txt`.

| Seules | Extinctions | Population | Vitesse | Coureurs (> 2,5) |
|---|---|---|---|---|
| `complet` | 0/16 | 455 ± 26 | 0,71 ± 0,12 | 0 |
| `complet_memoire` | 0/16 | 430 ± 24 | 0,80 ± 0,11 | 0 |

- **`complet` gagne 44 duels tranchés sur 45** (15/16, 16/16 et 13/16 par décalage ; 3 coexistences au décalage 2, la mémoire n'en gagne qu'un). Élimination médiane 40 200 ticks.
- **Au niveau des lignées** : 15 lignées `complet` sur 16 gagnent la majorité de leurs duels (une à égalité), et les 16 lignées mémoire perdent la majorité des leurs (test du signe p < 0,001).
- **Le handicap de la mémoire est donc confirmé, et bien plus net qu'en 1×1** (75 % des duels). Seule, la mémoire tient 5 % de créatures en moins (430 contre 455). En duel, elle perd même quand sa lignée était plus nombreuse seule (8 duels sur 44).
- **Ce qui prédit le vainqueur** : la population tenue seule, 82 % des duels (79 % en 1×1). Le plus lent gagne 71 % des duels.
- **Pas de coureurs en 2×2 à 60°** : les 32 populations restent entre 0,49 et 1,05 de vitesse. Le piège du coureur vu en 1×1 à 120° n'apparaît pas dans ce cadre.
- **Durée** : 20 à 28 min par run de 16 graines. Le run `seul_complet_memoire` a duré 8 h 30 à cause d'une pause volontaire (`experiments.pause`) : les résultats n'en dépendent pas.

## Complexité des réseaux et réglages

### Carte des réglages et préréglages (23/11/2026)

Quels réglages du menu donnent une évolution facile, dure, équitable ou complexe ? Base : 1×1, 60°, 60 nourritures, `complet` + `complet_faim`, 8 graines × 120 000 ticks. Puis chaque réglage changé seul, sur deux valeurs (21 runs, ~1 h 10, un lot). Scores calculés par `python -m experiments.carte <runs>` :

- **Survie** : extinctions (au départ = avant 20 000 ticks), population sur les 10 derniers relevés.
- **Progrès** : population finale divisée par celle de 10 000 à 20 000 ticks, générations atteintes.
- **Variété** : écart de vitesse entre graines, écart relatif de taille.
- **Équité** : graines où les deux espèces vivent encore à la fin, et durée de la perdante (élimination médiane).
- **Complexité** : sur 30 créatures finales par graine, rejouées 1 500 ticks. *Entrées utilisées* : entrées dont le passage du 10e au 90e centile change la sortie de plus de 0,05 en moyenne (sur 9, 10 pour `complet_faim`). *Non-linéarité* : 1 − R² d'un ajustement linéaire des sorties sur les entrées (0 = une simple somme pondérée ; plus haut = seuils, tout ou rien).

Résultats : `experiments/results/20261123_1*_carte_*`, tables dans `experiments/results/carte_reglages/`.

| Réglage changé | Extinctions | Population | Générations | Vitesse ± graines | Entrées | Non-linéarité | Élimination médiane |
|---|---|---|---|---|---|---|---|
| base | 0/8 | 219 | 69 | 0,80 ± 0,21 | 5,3 | 0,18 | 14 400 |
| vision 120° / 360° | 0 / 2 | 206 / 204 | 72 / 66 | 1,30 / 1,32 | 7,1 / 8,5 | 0,17 / 0,16 | 9 000 / 8 700 |
| nourriture 30 / 40 | 1 / 0 | 160 / 186 | 60 / 62 | 0,95 / 0,96 | 5,5 / 5,6 | 0,15 / 0,19 | 10 800 / 12 000 |
| énergie nourriture 15 / 60 | **5** / 0 | 136 / 272 | 57 / 65 | 1,07 / 0,68 | 6,4 / 4,9 | 0,15 / 0,18 | 9 600 / 18 000 |
| repousse 0 / 300 | 0 / 0 | **385** / **84** | 63 / 60 | 1,65 ± 0,77 / 1,17 | 5,1 / 6,1 | 0,16 / 0,08 | **30 000** / 15 300 |
| mutation 0,05 / 0,3 | 0 / 0 | 200 / 218 | 72 / 59 | 1,35 / 0,84 | 5,1 / 5,8 | 0,15 / **0,27** | 13 800 / 24 600 |
| reproduction 80 / 180 | 0 / 0 | 221 / 170 | **98** / 49 | 0,81 / 1,70 | 5,3 / 5,2 | 0,21 / 0,15 | 9 300 / 13 800 |
| âge max 3 000 / jamais | 0 / 0 | 197 / 220 | 85 / 57 | 1,18 / 0,86 | 5,9 / 5,3 | 0,17 / 0,19 | 11 100 / 15 600 |
| poison 0 / 20 | 0 / 0 | 217 / 213 | 63 / 63 | 0,99 / 0,83 | 5,1 / 6,4 | 0,18 / 0,17 | 14 700 / 9 300 |
| obstacles 0 / 25 | 0 / 1 | 217 / 208 | 61 / 66 | 0,89 / 1,15 | 5,4 / 6,7 | 0,19 / 0,24 | 12 000 / 13 200 |
| taille fixe / neutre | 0 / 0 | 151 / 155 | 57 / 54 | 1,09 / 1,05 | 4,7 / 4,8 | 0,11 / 0,12 | 12 900 / 15 600 |

- **Survie** : la nourriture décide. Repousse immédiate ou énergie 60 : bien plus de créatures (385, 272). Énergie 15 : 5 graines sur 8 s'éteignent au départ. Repousse 300 : 84 créatures, mais aucune extinction.
- **Progrès** : les générations suivent le rythme des naissances (reproduction à 80 : 98 générations ; âge max 3 000 : 85).
- **Variété** : la repousse immédiate disperse le plus les vitesses entre graines (± 0,77) ; le mode `neutre` laisse la taille dériver (écart 0,25 contre 0,01).
- **Équité** : une espèce élimine toujours l'autre (1 coexistence en 168 graines), avec des victoires partagées (à peu près 4 contre 4). Seule la durée change : la perdante tient le plus longtemps avec une nourriture abondante (repousse 0 : 30 000 ticks) ou une mutation forte (24 600).
- **Complexité** : une vision plus large fait utiliser plus d'entrées (8,5 sur 9 à 360°, en partie parce que les capteurs voient plus souvent quelque chose) ; mutation forte, obstacles nombreux et reproduction rapide rendent les réseaux moins linéaires. La taille fixe ou neutre les rend plus simples (0,11).

**Les réglages ne s'additionnent pas.** Combinés, les meilleurs de chaque objectif (validation : 8 graines, vision 120°) donnent : « dur » (40 nourritures, repousse 300, 20 poisons) 8 extinctions sur 8 ; « compliqué » (20 poisons, 25 obstacles, mutation 0,3, reproduction 80) 7 sur 8. Des variantes plus douces (30 000 ticks, les extinctions arrivent tôt) ont donné les préréglages retenus :

| Préréglage | Réglages (le reste : défauts, vision 120°) | Extinctions | Population | Résultat |
|---|---|---|---|---|
| Facile | énergie 60, repousse 0, pas de poison | 0/8 | 400 (plafond) | coexistence 2/8, la perdante tient 39 000 ticks |
| Équitable | énergie 60, repousse 0, mutation 0,3 | 0/8 | 400 (plafond) | coexistence 2/8, 21 300 ticks, non-linéarité 0,33 |
| Dur | repousse 300, 20 poisons | 2/8 | ~40 | (30 000 ticks) |
| Compliqué | 25 obstacles, mutation 0,3 | 0/8 | ~100 | 7 entrées sur 9, non-linéarité 0,22 (30 000 ticks) |

Ils sont dans `presets/` (versionnés) et apparaissent en tête des préréglages du panneau Paramètres (◀ ▶, puis Appliquer). Ils ne changent ni la taille du monde ni les espèces ; les nombres de nourritures, poisons et obstacles sont par écran, valables en 2×2. Limites : base en 1×1, vision 60° (choix arbitraire) ; Dur et Compliqué validés sur 30 000 ticks seulement.

### Cerveaux plus gros : 6, 12 ou 16 neurones cachés (23/11/2026)

La complexité est-elle bridée par la taille du réseau ? `complet` (6 neurones cachés, 74 poids) contre `complet_12` (146 poids) et `complet_16` (194 poids), mêmes capteurs, défauts de `config.py`. Seules : 8 graines × 200 000 ticks, complexité des populations finales. Duels à fondateurs aléatoires : 16 graines × 120 000 ticks. Lot `experiments/lots/cerveaux.txt` ; résultats `experiments/results/20261123_16*_cerveau_*` et `*_duel_6_*`, tables dans `experiments/results/cerveaux/`. (Les photos intermédiaires demandées n'ont pas été prises : `--photos` se perdait dans les lots, corrigé depuis.)

| Neurones cachés | Population | Vitesse | Entrées utilisées (sur 9) | Non-linéarité | Duel contre 6 neurones |
|---|---|---|---|---|---|
| 6 | 213 | 1,18 | 6,1 ± 0,6 | 0,26 ± 0,09 | — |
| 12 | 219 | 0,87 | 6,5 ± 0,3 | 0,23 ± 0,03 | gagne 9 sur 16 (p = 0,80) |
| 16 | 217 | 0,90 | 6,8 ± 0,3 | 0,21 ± 0,03 | gagne 11 sur 16 (p = 0,21) |

- **La taille du réseau ne bride pas la complexité** : avec 2 à 3 fois plus de poids, les réseaux ne sont pas plus non linéaires (plutôt un peu moins, écart dans le bruit), et la population tenue est la même. Ils utilisent un peu plus d'entrées (6,8 contre 6,1 sur 9) et varient moins d'une graine à l'autre.
- **Pas d'avantage en duel** : 9 et 11 victoires sur 16, compatibles avec le hasard. Plus de poids à faire évoluer ne coûte rien non plus (la mutation touche chaque poids : un grand réseau mute plus en tout).
- Le contrôle : `cerveau_6` reproduit exactement les chiffres du run d'un million de ticks à 200 000 ticks (6,12 entrées, 0,256), mêmes graines, mêmes réglages.
- Ce qui limite la complexité est donc plutôt le monde (ce qu'il y a à percevoir et à décider) que la capacité du réseau : la non-linéarité monte avec le temps (section suivante), pas avec la taille.

### Un million de ticks : la complexité continue-t-elle de monter ? (23/11/2026)

Défauts de `config.py` (1×1, vision 120°, `complet` seule), 8 graines × 1 000 000 ticks (44 min), une photo de la population tous les 50 000 ticks (`experiments.run --photos 50000`). Chaque photo est mesurée comme dans la carte des réglages (30 créatures rejouées 1 500 ticks). Résultats : `experiments/results/20261123_144515_long_1M/` ; table et script : `complexite_dans_le_temps.txt`, `long_analyse.py`.

| Tick | Entrées utilisées (sur 9) | Non-linéarité | Population | Vitesse | Générations |
|---|---|---|---|---|---|
| 50 000 | 6,1 ± 0,5 | 0,13 ± 0,02 | 148 | 2,50 | 27 |
| 100 000 | 6,2 ± 0,7 | 0,21 ± 0,08 | 200 | 1,44 | 52 |
| 200 000 | 6,1 ± 0,6 | 0,26 ± 0,09 | 213 | 1,18 | 99 |
| 400 000 | 6,0 ± 0,5 | 0,30 ± 0,08 | 217 | 1,00 | 188 |
| 600 000 | 5,8 ± 1,1 | 0,33 ± 0,09 | 234 | 0,65 | 278 |
| 800 000 | 5,9 ± 0,7 | 0,36 ± 0,08 | 230 | 0,67 | 365 |
| 1 000 000 | 5,8 ± 0,8 | 0,36 ± 0,06 | 233 | 0,56 | 452 |

- **La non-linéarité continue de monter**, presque trois fois plus à la fin qu'à 50 000 ticks (0,13 → 0,36), plus vite au début, puis un plateau à partir de ~700 000 ticks. Elle monte dans 7 graines sur 8 (moyenne 50 000-200 000 contre 800 000-1 000 000) ; la graine 2, déjà haute tôt (0,34), redescend un peu (0,29).
- **Le nombre d'entrées utilisées, lui, ne monte pas** : ~6 sur 9 du début à la fin. Les réseaux ne se servent pas de plus de capteurs ; ils se servent de façon plus fine (seuils, combinaisons) de ceux qu'ils utilisent déjà.
- **La population monte lentement** (200 → 233 de 100 000 à 1 000 000 ticks) **et la vitesse baisse** (1,44 → 0,56) : la tendance « les populations commencent vite et ralentissent » continue bien au-delà des 120 000 ticks des autres expériences.
- Conséquence : les runs de 120 000 ticks mesurent des populations encore en train de changer (non-linéarité à mi-chemin, vitesse deux fois plus haute qu'à la fin).

## Niches et régimes

### Coexistence par niches : deux sortes de nourriture (23/11/2026)

La carte des réglages n'a trouvé aucun réglage qui fasse coexister deux espèces : une élimine toujours l'autre. Nouveau mécanisme : deux sortes de nourriture et un gène de régime hérité (`FOOD_TYPES = 2`, voir `docs/fonctionnement.md`). Deux espèces presque identiques, `regime` et `regime_faim` (la seconde a en plus le capteur de faim), défauts de `config.py`, 16 graines × 120 000 ticks. Lot `experiments/lots/niches.txt` ; résultats `experiments/results/20261123_15*_niches_*`, table par graine et script dans `experiments/results/niches/`.

| Condition | Extinctions | Coexistence à la fin | Régimes |
|---|---|---|---|
| Témoin : une sorte de nourriture (énergie 30) | 0/16 | 0/16 | — |
| Deux sortes, énergie 60, exposant 2 (spécialistes avantagés) | 3/16 | **3/13** | spécialistes (> 98 % sous 0,25 ou au-dessus de 0,75) |
| Deux sortes, énergie 60, exposant 1 (pas d'avantage) | 1/16 | 1/15 | généralistes (~0,5) |

- **Avec des niches, des espèces coexistent, et chaque fois sur des nourritures différentes** : dans les 3 graines, une espèce a un régime moyen de 0,95 à 0,97, l'autre de 0,04 à 0,06. Les espèces se sont partagé les deux nourritures.
- **Cette coexistence est stable**, pas une élimination lente : l'espèce rare remonte (graine 6 : 10 créatures à 15 000 ticks, 122 à la fin ; graines 3 et 12 : de ~50 à plus de 100). Une espèce rare laisse sa nourriture intacte, donc abondante : elle repart. C'est le retour à l'équilibre qui manquait avec une seule nourriture.
- **Sans avantage aux spécialistes (exposant 1)**, tout le monde reste généraliste (régime ~0,5) et une espèce élimine l'autre comme avec une seule nourriture (1 coexistence sur 15). Ce sont bien les niches qui font coexister, pas le fait d'avoir deux sortes de nourriture.
- **Le plus souvent, une seule espèce reste et une seule nourriture est mangée** : dans 9 des 10 graines à une espèce, la quasi-totalité de la population est spécialiste de la même nourriture, l'autre est laissée. Passer d'un régime à l'autre oblige à traverser les généralistes, qui ne tirent qu'un quart de chaque nourriture : une vallée que la mutation (0,05 par naissance) ne franchit pas. La coexistence se joue tôt : il faut que les deux spécialisations s'installent avant qu'une espèce élimine l'autre. Une graine (1) garde les deux spécialistes dans une même espèce (53 % / 46 %) : deux lignées dans la même espèce.
- **Coût** : la nourriture de l'autre sorte ne rapporte rien à un spécialiste, d'où l'énergie doublée (60) ; malgré elle, 3 graines sur 16 s'éteignent au départ (régimes tirés au hasard : en moyenne un tiers de l'énergie).
- Suites possibles : une mutation de régime plus forte, ou un exposant entre 1 et 2, pour que la vallée se franchisse et que la seconde nourriture soit conquise ; plus de graines pour mesurer la fréquence de la coexistence.

### Deux espèces, fondateurs spécialistes : coexistence ou une espèce partout (23/11/2026)

Reprise de la coexistence par niches avec les fondateurs spécialistes (section suivante : plus d'extinction au départ) : `regime` + `regime_faim`, deux nourritures, énergie 60, 16 graines × 120 000 ticks, mutation du régime 0,05 ou 0,15. Lot `experiments/lots/coexistence_m015.txt` ; résultats `experiments/results/20261123_17*_coexist_*`, table par graine `experiments/results/niches/coexistence_fondateurs_specialistes.txt`.

| Mutation du régime | Coexistence à la fin | Les graines à une espèce |
|---|---|---|
| 0,05 | **9/16**, chaque fois une espèce par nourriture | le gagnant ne mange qu'une nourriture (6 sur 7) |
| 0,15 | 6/16, chaque fois une espèce par nourriture | le gagnant mange les deux : il s'est scindé (10 sur 10, ~50/50) |

- **Avec des fondateurs spécialistes, la coexistence devient fréquente à 0,05** : 9 graines sur 16, contre 3 sur 13 avec des régimes au hasard. **Confirmé sur 48 graines** (32 de plus, `experiments/lots/coexistence_48.txt`, `experiments/results/niches/coexistence_48_graines.txt`) : coexistence dans 21 graines survivantes sur 47 (45 %) contre 6 sur 36 (17 %), p = 0,009 ; extinctions au départ 1 sur 48 contre 12 sur 48. Toujours une espèce par nourriture. Chaque espèce part avec des spécialistes des deux nourritures ; celle qui perd le terrain sur une nourriture garde l'autre.
- **Une mutation du régime plus forte ne fait pas coexister plus d'espèces, plutôt moins** (6/16, écart dans le bruit : p = 0,48). Ce qui change nettement, c'est l'issue quand une espèce gagne : à 0,15 elle occupe les deux nourritures à elle seule (10 graines sur 10, deux groupes de spécialistes en interne), à 0,05 elle se contente d'une (6 sur 7). Une espèce assez souple pour se scinder remplit les deux niches et ne laisse pas de place à l'autre.
- Population totale à la fin : ~230 quand deux espèces coexistent ou qu'une espèce scindée occupe les deux nourritures, ~180 quand une seule nourriture est mangée. Le monde nourrit plus de monde quand les deux niches sont occupées, peu importe par qui.

### Une espèce qui se scinde en deux spécialistes (23/11/2026)

Une seule espèce (`regime`), deux sortes de nourriture, énergie 60, 16 graines × 120 000 ticks. Une graine est dite **scindée** quand au moins 10 % de la population est spécialiste de chaque nourriture (régime sous 0,25 et au-dessus de 0,75). Lot `experiments/lots/scission.txt` ; résultats `experiments/results/20261123_17*_scission_*`, table et script dans `experiments/results/scission/`.

| Variante | Extinctions | Scindées à la fin | Généralistes à la fin | Groupe perdu puis refait |
|---|---|---|---|---|
| Mutation du régime 0,05, exposant 2 | 4/16 | 2/12 | ~0 % | 1 |
| **Mutation du régime 0,15**, exposant 2 | 4/16 | **12/12** | ~9 % | 12 |
| Mutation 0,05, exposant 1,5 (vallée moins profonde) | 1/16 | 9/15 | 0 à 43 % | 9 |

- **Avec une mutation de régime à 0,15, l'espèce garde deux groupes de spécialistes dans toutes les graines survivantes**, presque tout le temps (100 % des relevés de la seconde moitié dans 10 graines sur 12), à peu près moitié-moitié (de 21/67 % à 58/37 %).
- **Le second groupe naît de l'autre** : dans 12 cas, un groupe a disparu (moins de 2 %) puis a été recréé par des mutants qui ont traversé la vallée des généralistes (graine 1 : plus de spécialistes du jaune à 6 600 ticks, de nouveau 10 % à 39 600 ; graine 11 : de 6 600 à 90 000). C'est une scission à partir d'une seule population, sans barrière géographique : la nourriture laissée par les autres rapporte assez pour que les premiers mutants à l'atteindre prolifèrent.
- **À 0,05, la vallée ne se traverse presque jamais** : dès ~5 000 ticks, un seul groupe reste (10 graines sur 12) et l'autre nourriture n'est plus mangée. Les 2 graines scindées le sont depuis le départ (les fondateurs ont des régimes au hasard).
- **Exposant 1,5** : la vallée est moins profonde, la scission plus fréquente (9/15) mais moins nette, avec beaucoup de généralistes dans certaines graines (jusqu'à 43 %) et des scissions qui vont et viennent (30 à 100 % du temps).
- **Les deux groupes pensent-ils différemment ?** Les 12 populations scindées (mutation 0,15) rejouées 3 000 ticks, spécialistes du vert contre spécialistes du jaune (script et sortie : `experiments/results/scission/groupes.py`, `groupes_resultat.txt`) :
  - **Leurs réseaux ont divergé** : distance entre génomes 8,95 entre les groupes, contre 3,8 et 3,9 dans chaque groupe (plus grande entre groupes dans 12 populations sur 12).
  - **Ils reconnaissent leur nourriture** : 75 % de leurs repas sur la leur (78 % vert, 72 % jaune ; de 49 % à 92 % selon la population ; 50 % = au hasard). L'entrée «valeur nourriture» est parmi les plus utilisées (sensibilité 0,46 et 0,34, après la distance de la nourriture).
  - **Mais ils se dirigent presque autant vers l'autre nourriture** : corrélation entre l'angle de la nourriture et le virage +0,49 vers la leur, +0,41 vers l'autre. Un repas sur quatre ne leur rapporte rien et prive l'autre groupe.
  - **Pour le reste, mêmes comportements** : vitesse (1,38 contre 1,28, sans sens constant d'une population à l'autre) et usage des autres capteurs semblables. Attendu : les deux nourritures ne diffèrent que par leur sorte, les deux niches sont symétriques. Une différenciation du comportement demanderait des niches différentes (nourriture rare mais riche contre abondante mais pauvre, par exemple).
- Les « groupes » restent une seule espèce au sens du jeu (même profil, même réseau ; reproduction sans partenaire, donc pas de barrière à franchir) : ce sont deux lignées spécialisées, qui le restent parce que les intermédiaires sont désavantagés.
- **Goulot de départ** : avec des régimes tirés au hasard, un fondateur ne tire en moyenne qu'un tiers de l'énergie d'une nourriture, d'où 1 départ sur 4 éteint. Des fondateurs spécialistes, un sur deux vert et un sur deux jaune (`DIET_FOUNDERS = "specialistes"`, défaut depuis), suppriment les extinctions : 0 sur 32 graines contre 6 sur 32 (une et deux espèces, mutation 0,15, 30 000 ticks), creux de population médian 43 et 38 créatures contre 13 et 18 (`experiments/lots/goulot_regimes.txt`, `experiments/results/scission/goulot_fondateurs.txt`). Les runs ci-dessus ont été faits avec des régimes au hasard.
- Dans le jeu : réglage «Mutation du régime» (Paramètres, section Nourriture) ; le préréglage «Niches» la met à 0,15.

### Niches asymétriques : nourriture rare et riche contre abondante et pauvre (24/11/2026)

Une espèce (`regime`) qui se scinde (mutation du régime 0,15), deux sortes de nourriture à **énergie totale égale** : la verte rare et riche, la jaune abondante et pauvre (`FOOD_KIND_SHARES`, `FOOD_KIND_ENERGY`). Témoin 1:1 ; 1:2 (verte 1,5 × 60, jaune 0,75 × 60) ; 1:3 (verte 2 × 60, jaune 0,67 × 60). 16 graines × 120 000 ticks par réglage, lot `experiments/lots/niches_asymetriques.txt`. Pour chaque population scindée, 3 000 ticks rejoués (`experiments/results/niches_asymetriques/analyse.py`, sortie complète dans `resultat.txt`).

| réglage | scindées | part du groupe rare / abondant | repas par 1000 ticks | vitesse | sans nourriture en vue | sensibilité à «valeur nourr.» | à «distance» |
|---|---|---|---|---|---|---|---|
| 1:1 | 14/16 | 0,44 / 0,48 | 1,6 / 1,7 | 1,38 / 1,21 | 0,42 / 0,43 | 0,55 / 0,49 | 0,43 / 0,40 |
| 1:2 | 12/16 | 0,28 / 0,63 | 1,3 / 1,9 | 1,10 / 1,68 | 0,42 / 0,40 | 0,69 / 0,37 | 0,26 / 0,52 |
| 1:3 | 9/16 | 0,21 / 0,70 | 1,1 / 1,8 | 0,85 / 1,12 | 0,47 / 0,45 | 0,80 / 0,31 | 0,23 / 0,52 |

- **Le groupe de la nourriture rare est plus petit**, alors que sa niche porte autant d'énergie : 21 % de la population contre 70 % en 1:3. Une nourriture rare coûte du chemin, et un repas riche ne se prend que quand il tient dans la réserve (120 d'énergie en 1:3 : seulement sous 80 sur 200). La scission tient aussi moins souvent (9/16 contre 14/16).
- **Il vit autrement.** Il mange moins souvent (moins de repas dans 21 des 23 populations scindées de 1:2 et 1:3, p = 0,0001), il est plus lent (20/23, p = 0,0005), et passe plus de temps sans nourriture en vue (18/23, p = 0,01). Le témoin 1:1 ne montre aucun de ces écarts (vitesse 9/14, repas 7/14).
- **Son réseau regarde autre chose** : il réagit surtout à la valeur de la nourriture en vue (0,80 contre 0,31) et peu à sa distance (0,23 contre 0,52), le groupe abondant l'inverse. Le spécialiste du rare trie ; celui de l'abondant fonce sur ce qui est proche. Ce n'est pas l'explorateur rapide qu'on attendait : il économise son énergie entre deux repas rares.
- L'attirance vers sa propre nourriture ne change pas (corrélation angle → virage autour de +0,45 dans les deux groupes) : l'écart est dans le tri et l'allure, pas dans la façon de viser.

### Nombre de niches : 2, 3 ou 4 sortes de nourriture (24/11/2026)

Une espèce (`regime`), 2, 3 ou 4 sortes de nourriture à parts et énergies égales (la sorte k nourrit le régime k/(N−1)), fondateurs spécialistes répartis sur les sortes, mutation du régime 0,05 ou 0,15. 16 graines × 120 000 ticks par réglage. Un groupe = au moins 10 % de la population spécialiste d'une sorte. Lots `experiments/lots/niches_nombre.txt` et `niches_nombre_egal.txt` ; script et sorties dans `experiments/results/niches_nombre/`.

**À nourriture totale égale** (60 nourritures par écran au départ, partagées entre les sortes), 3 ou 4 sortes tuent au départ : 8 et 10 graines éteintes sur 16 avec 3 sortes, 14 et 15 avec 4, toutes avant 10 000 ticks. Chaque spécialiste ne voit qu'un tiers ou un quart de la nourriture pendant le goulot. Le second lot donne donc à chaque niche autant de nourriture qu'avec deux sortes (`FOOD_COUNT` 30 et `FOOD_COUNT_MIN` 7,5 par sorte) :

| sortes | mutation | éteintes | groupes à la fin (graines vivantes) | moyenne | régimes mixtes |
|---|---|---|---|---|---|
| 2 | 0,05 | 0/16 | 1 : 3, 2 : 13 | 1,81 | 0,00 |
| 2 | 0,15 | 0/16 | 1 : 2, 2 : 14 | 1,88 | 0,08 |
| 3 | 0,05 | 3/16 | 1 : 5, 2 : 5, 3 : 3 | 1,85 | 0,04 |
| 3 | 0,15 | 4/16 | **3 : 12** | **3,00** | 0,20 |
| 4 | 0,05 | 6/16 | 1 : 1, 2 : 4, 3 : 4, 4 : 1 | 2,50 | 0,11 |
| 4 | 0,15 | 8/16 | 2 : 1, 3 : 3, 4 : 4 | 3,38 | 0,25 |

- **Avec une mutation du régime assez forte (0,15), le nombre de groupes suit le nombre de niches** : 2 groupes avec 2 sortes, 3 dans les 12 graines vivantes sur 12 avec 3 sortes, 3 ou 4 avec 4 sortes (3,6 en moyenne sur la seconde moitié). Une niche vidée est réoccupée par mutation depuis les voisines.
- **Avec une mutation faible (0,05), c'est l'histoire qui décide** : les groupes perdus au départ ne reviennent que lentement (avec 4 sortes, 1,8 groupe en moyenne sur la seconde moitié mais 2,5 à la fin, le nombre monte encore à 120 000 ticks), et beaucoup de graines finissent avec moins de groupes que de niches.
- **Les sortes du milieu sont les moins peuplées** (3 sortes, 0,15 : 17 % de spécialistes de la sorte du milieu contre 30 % pour chaque bout ; 4 sortes : 10 à 15 % contre 20 à 30 %). Une sorte du milieu est aussi mangée en partie par les régimes mixtes des deux côtés, une sorte du bout d'un seul côté.
- Plus il y a de sortes, plus il y a de régimes mixtes (0,20 à 0,25 à 0,15), car l'écart entre deux sortes voisines (1/3 avec 4 sortes) n'est que le double de la mutation.
- **Limite** : même à nourriture égale par niche, 3 et 4 sortes s'éteignent plus souvent au départ (3 à 8 graines sur 16) : un fondateur spécialiste ne mange toujours qu'une nourriture sur 3 ou 4 qu'il rencontre.

## Prédateurs

### Prédateurs : survie, cycles, fuite et complexité (23/11/2026)

Nouveau mécanisme (`PREDATION`, `docs/fonctionnement.md`) : des prédateurs (`predateur`, réseaux au hasard) arrivent au tick 20 000 et ne mangent que les proies qu'ils touchent. Les proies sont l'espèce `proie` (`complet` + le prédateur le plus proche en vue). Lots `experiments/lots/predateurs_calibrage*.txt` et `predateurs.txt` ; résultats `experiments/results/20261123_18*_calib_pred_*`, `*_calib2_pred_*`, `*_calib3_*`, `*_pred_1x1`, `*_pred_2x2`, `*_temoin_*` ; scripts et sorties dans `experiments/results/predateurs/` (`analyse.py`, `cycles.py`, `capteurs.py`, `complexite_graines.py`).

**Calibrage** (60 graines, 80 000 ticks) : les prédateurs s'éteignent presque toujours.

| Monde, réglage | Prédateurs encore là à 80 000 ticks | Ce qui se passe |
|---|---|---|
| 1×1, 20 fondateurs, rendement 0,5 à 1, digestion 100 ou 300 | 0/24 | ~15 prédateurs au plus : rendement 0,5, ils se remplacent à peine ; 1,0, ils mangent les proies jusqu'à l'extinction (7 graines sur 16 à 0,75-1) |
| 2×2, 20 fondateurs par écran (80) | 2/32 | les 80 prédateurs effondrent les proies naïves (20 à 50 restantes), puis meurent de faim |
| 2×2, 5 fondateurs par écran, rendement 0,75 | 3/8 (digestion 100), 4/8 (200) | une arrivée plus douce : retenue comme défaut (5, 0,75, 200) |
| 2×2, coût de base des prédateurs ×0,5 | 2/8 (20 fondateurs), 4/8 (5) | |

**(a) Le système tient-il ?** Espèce `proie`, 16 graines × 120 000 ticks, défauts.

| Monde | Prédateurs à la fin | Proies éteintes | Prédateurs éteints (ticks) | Pendant leur présence |
|---|---|---|---|---|
| 1×1 (5 prédateurs à l'arrivée) | 1/16 | 3/16 (emportées par les prédateurs) | 15/16 (25 000 à 94 000) | ~78 proies, ~15 prédateurs |
| 2×2 (20) | 4/16 (dont une à 1 prédateur) | 1/16 (goulot de départ, avant leur arrivée) | 11/16 (29 000 à 112 000) | ~200 proies, ~30 prédateurs |

- **Le système proies-prédateurs ne tient pas durablement** : dans la plupart des graines, les prédateurs disparaissent en 10 000 à 40 000 ticks. Le monde ne nourrit que peu de prédateurs (15 en 1×1, 30 à 50 en 2×2), assez peu pour que le hasard d'un creux les emporte. Plus le monde est grand, plus ils durent : 4 graines sur 16 en 2×2 contre 1 en 1×1.
- **Quand ils durent, les populations font des cycles** : dans les 9 graines où les prédateurs ont tenu plus de 40 000 ticks, les prédateurs suivent les proies (corrélation +0,24 à +0,67 avec 1 800 à 4 200 ticks de retard) et les font baisser (corrélation -0,59 à -0,80 dans l'autre sens) : la signature de Lotka-Volterra, période ~7 000 à 10 000 ticks (2 à 3 min de jeu). De 2 à 15 oscillations selon les graines ; ni amortissement ni emballement n'a été mesuré.
- Les proies tiennent toujours une fois les prédateurs partis : la nourriture qui suit la population les ramène à leur niveau d'avant.

**Un monde plus grand les fait-il durer ? Non.** Même run en 3×3 (45 prédateurs à l'arrivée), lots `predateurs_3x3.txt` et `predateurs_3x3_t60k.txt`, sorties `survie_3x3*.txt`. Les fondateurs (200) ne changent pas avec la taille du monde : au tick 20 000, les proies du 3×3 ne sont que 30 par écran (52 en 2×2, 88 en 1×1). Second run : arrivée au tick 60 000, à la densité du 2×2 (~50 par écran), puis 100 000 ticks avec prédateurs.

| Monde, arrivée | Proies par écran à l'arrivée | Prédateurs à la fin | Prédateurs plus de 40 000 ticks |
|---|---|---|---|
| 1×1, 20 000 | 88 | 1/16 | 4/16 |
| 2×2, 20 000 | 52 | 4/16 | 5/16 |
| 3×3, 20 000 | 30 | 2/16 | 5/16 |
| 3×3, 60 000 | 50 | 1/16 | 1/16 |

- Aucun gain avec la taille : les écarts sont dans le bruit (1 contre 4 sur 16 : p ≈ 0,3). Dans le second 3×3, 15 graines perdent leurs prédateurs 6 000 à 32 000 ticks après leur arrivée.
- **Le goulot est la fondation de leur population**, pas le hasard d'une population installée : des prédateurs aux réseaux au hasard doivent apprendre à chasser avant de mourir de faim ou de vieillesse (6 000 ticks). Une fois passés, ils tiennent : graine 8 du second 3×3, 100 000 ticks et 177 prédateurs à la fin ; cycles nets dans le 3×3 (les prédateurs suivent les proies de 1 200 à 1 800 ticks, corrélation +0,61 à +0,88).
- Piste : aider ce départ comme on l'a fait pour les proies (plus de proies faciles au début, ou des prédateurs déjà évolués), plutôt qu'agrandir le monde.

**(b) Fuite et poursuite.** Mesure sur les populations finales encore en présence de prédateurs (5 : 4 en 2×2, 1 en 1×1), rejouées 1 500 ticks : la sortie du réseau quand il voit l'autre, moins celle du même réseau qui croit ne rien voir (`capteurs.py`, sorties `capteurs_*.txt`). Témoin : les proies du monde sans prédateur, à qui l'on montre les mêmes positions de prédateur (leurs poids sur cette entrée ont dérivé sans servir).

| | Vitesse demandée quand l'autre est en vue | Virage vers lui (> 0 : vers, < 0 : s'en écarte) |
|---|---|---|
| Proies | -0,02 (2 sur 5 plus vite) | **-0,07 à -0,58, négatif dans 5 sur 5** |
| Proies témoins | ~0 | de -0,13 à +0,17 (moyenne +0,00) |
| Prédateurs | **+0,77 (5 sur 5)** | +0,11 en 2×2 (3 sur 4), -0,18 dans la graine 1×1 |

- **Les proies évoluent une fuite** : elles se détournent du prédateur qu'elles voient, dans les 5 populations, chaque fois plus que le témoin de la même graine (5 sur 5, p = 0,06 en bilatéral). Pendant les runs, le virage moyen vers le prédateur passe de -0,04 à l'arrivée (proies naïves) à -0,09 à la fin en 2×2 et -0,35 dans la graine 1×1.
- **Elles n'accélèrent pas en le voyant, elles vont vite tout le temps** : vitesse moyenne de la population à la fin, une fois les prédateurs partis, 2,64 dans les graines où ils ont duré plus de 40 000 ticks contre 1,08 sans prédateur (2×2, p = 0,0001 ; 2,83 contre 1,56 en 1×1, p = 0,01). Le passage des prédateurs laisse des proies rapides, même après leur disparition.
- **Les prédateurs évoluent une poursuite par la vitesse** : ils accélèrent fortement quand une proie est en vue (+0,77, tous), alors que les prédateurs au hasard de l'arrivée vont à peu près aussi vite avec ou sans proie (1,08 contre 0,94). Se tourner vers elle reste faible et inconstant. Certaines lignées attendent presque immobiles (vitesse 0,2 à 0,3 sans proie en vue) : un affût.

**(c) Complexité des réseaux des proies** (`experiments.carte --espece proie`, graine par graine dans `complexite_graines.txt`) :

| Monde | Entrées utilisées (sur 11), sans → avec prédateurs | Non-linéarité, sans → avec |
|---|---|---|
| 1×1 | 6,4 → 6,5 (p = 0,78) | 0,18 → 0,21 (p = 0,13) |
| 2×2 | 6,8 → **7,3 (p = 0,02)** ; 8,1 où ils ont duré (p = 0,002) | 0,16 → 0,18 (p = 0,16) ; 0,20 où ils ont duré (p = 0,13) |

- **Les proies utilisent plus d'entrées quand les prédateurs restent** (+1,3 en 2×2) : surtout les deux du prédateur, qui ne varient jamais sans lui.
- **La non-linéarité monte un peu, sans que ce soit établi** (+0,02 à +0,04, dans le bruit sur 16 graines). La prédation ajoute une chose à percevoir et à fuir ; elle ne rend pas, à 120 000 ticks, les réseaux nettement plus complexes. La plupart des graines ont perdu leurs prédateurs tôt : un monde où ils durent (plus grand, ou des prédateurs plus stables) serait le vrai test.
- Suites possibles : un monde 3×3, des refuges pour les proies, des runs plus longs dans les graines qui gardent leurs prédateurs ; espèce omnivore et gène de carnivorie (option C de la conception) gardés pour plus tard.

### Prédateurs déjà évolués : le départ réussit, l'équilibre non (24/11/2026)

**Question** : si le goulot des prédateurs est la fondation de leur population (section précédente), des prédateurs déjà évolués, qui savent chasser dès leur arrivée, tiennent-ils ? Lot `predateurs_evolues.txt`, 2×2, valeurs par défaut de config.py, 120 000 ticks. Prédateurs pris dans les 7 lignées qui ont duré (`pred_1x1` graine 9, `pred_2x2` graines 4, 8, 10, `pred_3x3` graines 7 et 13, `pred_3x3_t60k` graine 8), une lignée par graine (`PREDATOR_POPULATION`, la graine *s* prend la lignée (*s* − 1) mod 7). Scripts `lignees.py` et `analyse.py`.

- **A, proies naïves** : proies du témoin 2×2 (jamais vu de prédateur), 5 prédateurs évolués par écran au tick 5 000. 15 graines (la 14 manque au témoin).
- **B, proies rodées** : proies de `pred_2x2` (qui ont connu des prédateurs, les leurs écartés), face à une lignée venue d'une autre graine. 15 graines.
- **C, couples co-évolués** : proies et prédateurs du même fichier, rejoués tels quels au tick 0 (`--cycle`), autre hasard du monde. 16 graines.

| | Prédateurs à la fin | Proies éteintes | Pic de prédateurs (médiane) | Atteint après | Proies au plus bas ensuite (médiane) |
|---|---|---|---|---|---|
| Prédateurs au hasard (`pred_2x2`, 23/11) | 4/16 | 0/15 | 106 | 23 800 ticks | 48 |
| A, proies naïves | 0/15 | 8/15 | 165 | 4 600 | 0 |
| B, proies rodées | 1/15 | 6/15 | 183 | 4 600 | 4 |
| C, couples co-évolués | 0/16 | 5/16 | 308 | 3 600 | 2 |

- **Le départ n'est plus un problème, c'est la suite qui casse.** Les prédateurs évolués chassent dès l'arrivée et se multiplient tout de suite : leur pic vient 4 600 ticks après leur arrivée, contre 23 800 pour des prédateurs au hasard. Par prédateur, ils ne mangent pas beaucoup plus (1,8 proie par 1 000 ticks sur les 20 000 premiers ticks, contre 1,6), mais ils ne perdent pas de temps à apprendre. Ils mangent presque toutes les proies, puis meurent de faim. Boom puis effondrement, moins de 22 000 ticks après leur arrivée dans 34 graines sur 46.
- **Ils tiennent moins bien que des prédateurs au hasard** : 1 graine sur 46 contre 4 sur 16 (p = 0,014). Et ils emportent souvent les proies avec eux : 19 graines sur 46 finissent sans aucune créature, contre 0 sur 15 avec des prédateurs au hasard (p = 0,003). La lenteur des prédateurs naïfs protégeait le système.
- **Aucune lignée ne tient mieux qu'une autre** : 0 graine gardée sur 2 à 3 essais par lignée dans A et C. La seule graine gardée (B, graine 10 : lignée `pred_2x2` graine 8 contre des proies rodées) finit avec 273 proies et 64 prédateurs. Des proies qui savent fuir retardent un peu l'effondrement (médiane de survie des prédateurs : 16 600 ticks pour B en comptant la graine gardée, contre 10 000 pour A), sans l'empêcher.
- **Même les couples qui coexistaient s'effondrent une fois rejoués (C)** : ils repartent mélangés au hasard sur la carte, avec de l'énergie neuve. Dans leur run d'origine, les proies avaient sans doute des zones sans prédateur. Ici, les prédateurs passent de 50 à plus de 300 en 3 600 ticks, puis disparaissent. L'équilibre de ces runs tenait à leur histoire (dispersion, âges, densités), pas seulement aux génomes.
- Un biais à garder en tête : dans A et B, les proies reprises sont nombreuses à l'arrivée des prédateurs (~730 à 830, contre ~190 au tick 20 000 d'un run parti de zéro). Une abondance de proies au départ favorise le boom.
- **Conclusion** : le goulot n'est pas seulement la fondation. Des prédateurs efficaces surexploitent leurs proies. Ce qui manque à ce monde pour une coexistence durable, c'est de quoi freiner les prédateurs quand ils sont nombreux, ou abriter les proies : refuges, digestion plus longue, prédateurs plus coûteux, ou des proies déjà rodées et peu nombreuses à l'arrivée.

### Refuges des proies face à des prédateurs évolués (24/11/2026)

**Question** : des abris où une proie ne peut pas être attrapée empêchent-ils les prédateurs évolués de surexploiter les proies ? Lot `predateurs_refuges.txt` : le montage A de la section précédente (proies naïves du témoin 2×2, 5 prédateurs évolués par écran au tick 5 000, une lignée par graine, 15 graines, 120 000 ticks), avec `REFUGE_COUNT` = 4, 8 ou 16 refuges par écran de rayon 60 (environ 5, 10 et 19 % de la surface, placés au hasard). Les prédateurs peuvent y entrer ; les proies ne les voient pas (aucun capteur : les proies évoluées gardent leur réseau). Sortie `refuges.txt`.

| Refuges par écran (surface) | Prédateurs à la fin | Survie des prédateurs (médiane) | Plus de 40 000 ticks | Proies éteintes | Pic de prédateurs (médiane) |
|---|---|---|---|---|---|
| 0 (montage A) | 0/15 | 10 000 ticks | 1/15 | 8/15 | 165 |
| 4 (~5 %) | 1/15 | 17 800 | 5/15 | 8/15 | 216 |
| 8 (~10 %) | 0/15 | 11 200 | 3/15 | 8/15 | 160 |
| 16 (~19 %) | 0/15 | 17 400 | 3/15 | 6/15 | 176 |

- **Les refuges ne changent presque rien** : toujours boom puis effondrement, les prédateurs tiennent un peu plus longtemps (médiane 11 000 à 18 000 ticks contre 10 000, dans le bruit : p = 0,17 en réunissant les trois niveaux), et les proies s'éteignent aussi souvent (6 à 8 graines sur 15). Pas de tendance avec la surface des refuges.
- **Pourquoi** : des proies qui ne voient pas les refuges n'y sont qu'au hasard de leurs déplacements, une part fixe d'entre elles à un moment donné. Elles en sortent pour manger, et les prédateurs, au plus haut à 160 à 220, les attendent partout ailleurs. Un abri qu'on ne peut pas chercher ne protège pas une population : il ne fait que retarder.
- Suites possibles : une espèce de proie qui voit les refuges (capteur dédié, à faire évoluer depuis zéro), de la nourriture dans les refuges, ou un frein du côté des prédateurs (digestion plus longue, coût plus élevé).

## Calcul

### Coût du calcul (22/11/2026)

Les coûts par tick des sections précédentes datent d'avant l'optimisation de la vision (commit `ea4fc90` : l'angle n'est plus calculé que pour les objets à portée, résultat identique au bit près). Banc de 300 ticks, un processus :

| Scène | Avant | Après |
|---|---|---|
| 2×2, ~900 créatures | 17,0 ms | 11,0 ms (−35 %) |
| 1×1, 200 à 400 créatures | 1,63 ms | 1,38 ms (−15 %) |

En 2×2 (~440 créatures), un tick coûte 7,4 ms une fois optimisé (les ~6 ms des tableaux précédents sont déduits de la durée des runs, pas mesurés de la même façon). Le temps va à la vision (42 %), aux contacts nourriture-créature (22 %) et aux réseaux et déplacements (22 %). Garder les coordonnées des objets dans un tableau n'a rien apporté (essayé, abandonné) : les objets réapparaissent presque à chaque tick.

### Optimisation du calcul (23/11/2026)

Trois changements, chacun vérifié **identique au bit près** : mêmes trajectoires sur 3 000 ticks (empreinte de toutes les positions, énergies et nourritures, trois mondes dont un avec toutes les espèces et 15 obstacles), et un run de 8 graines donne les mêmes `timeline.csv` octet pour octet. Banc : population évoluée en 2×2 à 60° (~1 350 créatures), 1 000 ticks, un processus.

| Étape | 2×2 (~1 350 créatures) | 1×1 (400) |
|---|---|---|
| Avant | 10,7 ms | 2,10 ms |
| 1. État des créatures dans des tableaux permanents (`CreatureStore`, `core/creature.py`) | 8,8 ms | |
| 2. Grille spatiale pour la vision et les contacts (`core/grid.py`) | 4,0 ms | 1,74 ms |
| 3. Numba pour la vision et les contacts (`core/kernels.py`) | **2,2 ms** | **1,08 ms** |

- **Tableaux permanents** : la position, l'énergie, l'âge... de chaque créature vivent dans un tableau numpy par champ ; une créature lit et écrit sa ligne. Le tick ne recopie plus chaque objet dans des tableaux (~25 fois par tick) puis en retour.
- **Grille** : le monde est découpé en cases au moins aussi larges que la vue ; une créature n'est comparée qu'aux objets des 9 cases autour d'elle (11 % des nourritures en 2×2, contre toutes). Gain surtout dans les grands mondes : en 1×1, les 9 cases couvrent presque tout.
- **Numba** : la recherche de l'objet le plus proche en vue (nourriture, poison, obstacle et son contour) et le choix du gagnant de chaque nourriture sont compilés. Mêmes formules dans le même ordre que numpy, d'où des résultats identiques. Le multithreading (boucle parallèle sur les créatures) n'apporte presque rien : 3,0 ms sur un cœur, 2,2 ms sur 8. Le gain vient de la compilation. Dans les expériences, chaque graine prend un seul fil : les graines remplissent déjà les cœurs.
- **Run réel** : 8 graines × 4 000 ticks en 2×2 à partir de populations évoluées : 110 s → 26 s (×4,2).
- Numba est facultatif (`requirements.txt`, ou `pip install .[fast]`) : sans lui, ou avec `EVOLUTION_NUMBA=0`, le code numpy donne les mêmes résultats, plus lentement. Compilé au premier lancement (quelques secondes), puis gardé en cache dans `__pycache__`. `tests/test_world.py` compare les deux chemins.
- **Dans le jeu** (fenêtre réelle, carte graphique, 2×2, ~1 100 créatures, vitesse ×100) : les tableaux permanents avaient doublé le coût du dessin (6,5 → 14,7 ms par image : chaque attribut lu passe par le tableau). Le dessin lit maintenant les colonnes une fois par image (`World.columns`) : 7,5 ms. Bilan : 291 ticks par seconde contre 86 avant l'optimisation (×3,4), à ~29 images par seconde (à haute vitesse, le calcul prend ce que le dessin laisse d'une image à 30 images par seconde, `MIN_FPS`).
- Ce qui reste (2,2 ms) : contour des obstacles et poussées (~0,4 ms), contacts côté Python (~0,3 ms), réseaux et déplacements (~0,4 ms), naissances et morts.

### Mode générations (supprimé le 08/11, historique)

Le monde durci (×2, 5 nourritures, 20 poisons à 80, 25 obstacles) avec une sélection sur l'âge d'abord menait au piège d'immobilité sur 4 graines sur 4. Dans le monde réparé (10 nourritures), l'évolution progressait sur 4 graines sur 4. Résultats dans `experiments/results/20261108_20*` (format de l'époque, lisible par `experiments.summary`).
