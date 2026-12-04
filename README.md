<div align="center">

# EvolutionGame

**Une simulation de sélection naturelle : des créatures à réseau de neurones naissent, mangent, se reproduisent et meurent. Rien n'est appris pendant leur vie, seule l'évolution façonne leur comportement.**

[![tests](https://github.com/Jul1111/EvolutionGame/actions/workflows/ci.yml/badge.svg)](https://github.com/Jul1111/EvolutionGame/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%E2%86%92%203.14-blue)
![pygame-ce](https://img.shields.io/badge/pygame--ce-2.5%2B-green)
![coverage](https://img.shields.io/badge/couverture-88%25-brightgreen)
![license](https://img.shields.io/badge/licence-MIT-lightgrey)

<img src="docs/images/demo.gif" alt="Une créature suivie par la caméra se déplace parmi la nourriture, les poisons et les obstacles" width="640">

[Démarrage rapide](#démarrage-rapide) · [Fonctionnement](#fonctionnement) · [Expériences](#expériences-sans-affichage) · [Résultats](#résultats) · [Documentation](#documentation)

</div>

---

## Aperçu

Chaque créature voit le monde à travers un cône de vision de 120° et décide de son virage et de sa vitesse avec un petit réseau de neurones. Une créature assez nourrie fait un petit qui hérite de son réseau, légèrement muté. Il n'y a ni générations, ni fonction de score : la nourriture, les poisons, les obstacles et les prédateurs décident seuls de qui se reproduit.

Le projet sert à **activer un mécanisme évolutif à la fois et à mesurer ce qu'il produit**, sur plusieurs graines aléatoires, avec des résultats reproductibles.

<table>
  <tr>
    <td><img src="docs/images/monde.jpg" alt="Vue d'ensemble du monde : créatures, nourriture, poisons, obstacles, panneaux de population et mini-carte"></td>
    <td><img src="docs/images/reseau.jpg" alt="Créature suivie avec sa trajectoire, ses capteurs et le graphe de son réseau de neurones"></td>
  </tr>
  <tr>
    <td align="center"><sub>Le monde, la population et la mini-carte</sub></td>
    <td align="center"><sub>Une créature suivie, ses capteurs et son réseau</sub></td>
  </tr>
</table>

## Fonctionnalités

| | |
|---|---|
| 🧬 **Évolution continue** | Pas de générations : chaque naissance copie un réseau avec mutation gaussienne. |
| 🧠 **Réseaux configurables** | Plusieurs espèces (capteurs, couches, mémoire) peuvent partager le monde. |
| 🦈 **Prédateurs** | Une espèce facultative qui ne mange que les autres créatures, avec ses propres capteurs. |
| 🌿 **Niches** | Une à quatre sortes de nourriture et un gène de régime : spécialistes et scissions d'espèces. |
| 📏 **Gène de taille** | Coût métabolique selon la loi de Kleiber, modes `actif`, `neutre` ou `fixe`. |
| 🖥️ **Interface pygame** | Zoom, suivi de lignée, courbes, graphe du réseau, préréglages, sauvegarde et reprise. |
| 🧪 **Expériences sans affichage** | Runs multi-graines en parallèle, commit et constantes enregistrés avec chaque résultat. |
| ⚡ **Rapide** | Grille spatiale et numba (facultatif) : ~1,1 ms par tick pour 400 créatures. |

## Démarrage rapide

Prérequis : Python 3.10 ou plus récent.

```bash
git clone https://github.com/Jul1111/EvolutionGame.git
cd EvolutionGame
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt                      # jeu seul (numba inclus, facultatif)
python main.py
```

Au lancement, l'écran d'accueil propose de reprendre la dernière partie, de charger une population sauvegardée ou de lancer une nouvelle simulation à partir d'un des six [préréglages](presets/) (Facile, Équitable, Dur, Compliqué, Niches, Prédateurs). La partie en cours est gardée à la fermeture et toutes les 5 minutes.

## Commandes

| Touche | Action |
|---|---|
| ↑ / ↓ | Vitesse de simulation (×1 à ×100) |
| Espace / → | Pause / tick suivant |
| Molette, glisser | Zoom, déplacement |
| V / B / T | Suivre la sélection / meilleur reproducteur / lignée |
| G / N | Courbes (panneau, puis grand) / graphe du réseau |
| Tab / M / E | Panneaux / mini-carte / naissances et morts |
| C | Couleur : espèce, énergie, vitesse, nourriture, taille, lignée |
| S | Sauvegarder la population |
| P / H | Paramètres / aide |

Liste complète et détail des menus : [docs/interface.md](docs/interface.md).

## Fonctionnement

| Élément | Règle |
|---|---|
| Monde | Tore 1280 × 720 (× `WORLD_SCALE`), nourriture, poisons, obstacles |
| Énergie | Coût par tick : 0,04 + 0,03 × vitesse |
| Cerveau | 9 entrées → 6 cachés → 2 sorties (virage, vitesse), vision en cône 120° |
| Reproduction | À 120 d'énergie : un petit à 50, mutation gaussienne (σ = 0,1) |
| Mort | Faim ou vieillesse (100 s) |

Toutes les constantes sont dans [`config.py`](config.py). Règles détaillées, gène de taille et espèces : [docs/fonctionnement.md](docs/fonctionnement.md).

## Expériences sans affichage

```bash
python -m experiments.run --name essai --seeds 1 2 3 4 --ticks 120000
python -m experiments.summary experiments/results/<run>
python -m experiments.run --name cout --varie ENERGY_MOVE_COST=0.015,0.06   # un run par valeur
python -m experiments.lot "--name a ..." "--name b ..."                     # plusieurs runs à la suite
python -m experiments.progress --suivre                                     # avancement des runs en cours
python -m experiments.pause                                                 # pause (reprise : ... pause reprise)
```

Les résultats sont écrits dans `experiments/results/<date>_<nom>/`. Les `timeline.csv` bruts ne sont pas versionnés : ceux des expériences publiées sont dans la release [`resultats-bruts-2026-11`](https://github.com/Jul1111/EvolutionGame/releases/tag/resultats-bruts-2026-11). Méthode et analyses : [docs/experiences.md](docs/experiences.md).

## Résultats

Résultats sur 8 à 16 graines par condition ; résumé par thème puis détails et limites dans [docs/experiences.md](docs/experiences.md) :

- **Le départ est un goulot** : sur 200 fondateurs au hasard, il en reste quelques dizaines. Avec 40 nourritures par écran, une graine sur deux s'éteignait ; avec 60 (`FOOD_COUNT`), aucune sur 24.
- **La nourriture règle la population** : environ 200 créatures par écran à l'équilibre. Le plafond de calcul (`POP_MAX`, 400 par écran) ne sert plus.
- **La vitesse est un comportement appris qui suit la nourriture** : à génomes égaux, une créature va deux fois plus vite avec 60 nourritures par écran qu'avec 15. Le nombre de voisins compte peu. Les lignées diffèrent beaucoup entre elles, et la sélection favorise les plus rapides.
- **Les duels d'espèces finissent presque toujours par l'élimination d'une des deux**, et aucune aide à explorer (faim, bruit, mémoire) ne bat l'espèce de base. Le vainqueur est écrit dès les fondateurs (même issue dans 37 rejeux sur 40) et dépend surtout de la lignée adverse ; la mémoire est même un handicap (44 duels sur 45 perdus en 2×2). Gagne la lignée qui fait vivre le plus de créatures avec la même nourriture (lente, économe) : les lignées rapides perdent presque tous leurs duels.
- **Coexistence par niches** : avec deux sortes de nourriture et un gène de régime (`FOOD_TYPES = 2`), deux espèces peuvent coexister durablement, chacune spécialisée sur une nourriture (45 % des graines avec des fondateurs spécialistes, sur 48 ; aucune avec une seule nourriture).
- **Une espèce peut se scinder** : avec une mutation du régime assez forte (0,15), une seule espèce se partage en autant de groupes de spécialistes qu'il y a de sortes de nourriture (2, 3, et 3 ou 4 avec 4 sortes), et en refait un quand il disparaît.
- **Une niche rare façonne le comportement** : si une nourriture est rare et riche et l'autre abondante et pauvre (même énergie au total), les spécialistes de la rare sont moins nombreux, plus lents, mangent moins souvent et choisissent leur nourriture par sa valeur plutôt que par sa distance.
- **Les prédateurs tiennent mal, mais façonnent les proies** : des créatures qui mangent les autres (`PREDATION`) s'éteignent presque toujours en 1×1 et dans 3 graines sur 4 en 2×2 ; un monde 3×3 n'aide pas, tout se joue juste après leur arrivée. Des prédateurs déjà évolués passent ce cap, mais mangent presque toutes les proies puis meurent de faim : leur efficacité déstabilise le système, et des refuges que les proies ne voient pas n'y changent presque rien. Là où elles durent : cycles proies-prédateurs, proies qui fuient et vont deux fois plus vite, prédateurs qui accélèrent sur une proie en vue.
- **La complexité vient du temps, pas de la taille du cerveau** : sur un million de ticks, la non-linéarité des réseaux triple puis plafonne ; des réseaux 2 à 3 fois plus gros ne sont pas plus complexes.
- **Les réglages ne s'additionnent pas** : chacun pris seul reste vivable, mais combiner peu de nourriture, repousse lente et poison éteint tout. Quatre préréglages validés (Facile, Équitable, Dur, Compliqué, dossier `presets/`) sont proposés en tête du panneau Paramètres.

## Architecture

```
EvolutionGame/
├── main.py          Point d'entrée du jeu
├── config.py        Constantes (seule référence)
├── app/             Boucle pygame : Session, Commands, Events, Frame, réglages
├── core/            Monde, créatures, capteurs, physique, grille spatiale, noyaux numba
├── brain/           Réseau de neurones et profils d'espèces
├── evolution/       Naissances, morts, mutation, sauvegarde des populations
├── rendering/       world/ (scène, sprites), ui/ (HUD, menus), backend/ (processeur, carte graphique)
├── experiments/     Runs multi-graines, lots, analyses et résultats
├── presets/         Préréglages validés
├── docs/            Documentation détaillée
└── tests/           Tests pytest
```

## Développement

```bash
pip install -r requirements-dev.txt
python -m pytest          # tests (quelques minutes)
python -m pytest --cov    # + couverture (échoue sous 80 %)
ruff check .              # lint
mypy .                    # types
```

La CI GitHub Actions lance lint, types et tests sur Python 3.10 et 3.14 à chaque push et pull request.

## Feuille de route

- [x] Évolution continue par sélection naturelle
- [x] Gène de taille
- [x] Mesure de l'exploration, espèces faim / bruit / mémoire, duels d'espèces
- [x] Duels : aucune aide à explorer ne bat l'espèce de base, le vainqueur dépend surtout des lignées
- [x] Prédation : espèce prédatrice, capteurs proie et prédateur, cycles, fuite et poursuite
- [x] Niches : plusieurs sortes de nourriture, gène de régime, scission d'espèces
- [ ] Étude du gène de taille (actif contre neutre)
- [ ] Reproduction à deux parents
- [ ] Environnement changeant
- [ ] Signaux, apprentissage et transmission

## Limites connues

- Mémoire seulement pour l'espèce `complet_memoire` (2 cellules), pas encore étudiée.
- Performances : ~1,1 ms par tick en 1×1 (400 créatures) et ~2,2 ms en 2×2 (~1 350). Sans numba, mêmes résultats en numpy, environ deux fois plus lent. Détails : section « Optimisation du calcul » de [docs/experiences.md](docs/experiences.md).

## Documentation

| Document | Contenu |
|---|---|
| [docs/fonctionnement.md](docs/fonctionnement.md) | Règles de la simulation, gène de taille, espèces |
| [docs/interface.md](docs/interface.md) | Toutes les commandes et les menus |
| [docs/experiences.md](docs/experiences.md) | Méthode, résultats détaillés et limites |
| [docs/contribuer.md](docs/contribuer.md) | Où ajouter un capteur, une espèce, un réglage |

## Contribuer

Un mécanisme à la fois, validé sur 4 graines minimum. Voir [docs/contribuer.md](docs/contribuer.md).

## Licence

Distribué sous licence MIT. Voir [LICENSE](LICENSE).
