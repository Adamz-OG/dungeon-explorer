# dungeon-explorer

![Jeu d'exploration de donjon](docs/couverture.png)

[![tests](https://github.com/Adamz-OG/dungeon-explorer/actions/workflows/tests.yml/badge.svg)](https://github.com/Adamz-OG/dungeon-explorer/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Licence MIT](https://img.shields.io/badge/licence-MIT-green)](LICENSE)

Jeu d'exploration de donjon dans le terminal, avec un joueur automatique qui cherche les trésors par parcours en largeur et repère les pièges comme au démineur. Écrit en Python pur (aucune dépendance externe).

```console
$ dungeon auto --map cellar --difficulty 2 --seed 39
map cellar, hard, seed 39
1 monster B (6 damage) at (2, 3)
1 monster D (12 damage) at (4, 1)
1 monster F (18 damage) at (3, 5)
+-------------+
| P T * * * * |
| * T T T * * |
| X T T B * * |
| * * T * X F |
| * D * T * * |
| * * T T X * |
+-------------+
turn   1  ↓  (1, 0)  Careful: 1 trap in the cells around you.
turn   2  →  (1, 1)  You found a treasure! (9 left) Careful: 1 trap in the cells around you. A medical kit appeared at (0, 0).
turn   3  ↑  (0, 1)  You found a treasure! (8 left)
turn   4  ←  (0, 0)  You use a medical kit: +5 HP. Monster I (27 damage) appeared at (4, 5).
...
turn  18  ↑  (3, 3)  You use a medical kit: +5 HP. Careful: 1 trap in the cells around you. Monster F attacks you: you lose 18 HP.
...
turn  25  ←  (2, 1)  You found the last treasure! You collected every treasure. Victory!
+-------------+
| . H I * * * |
| + + . . . * |
| X P . . . F |
| * + B . X H |
| * * . . * + |
| D * . . X * |
+-------------+
25 moves, 6 HP left, won
```

`auto` montre tout : `T` trésor, `X` piège, `+` trousse de soin, `A` à `J` monstres, `.` les cases parcourues. En jeu, on ne voit ni les pièges ni, aux niveaux moyen et difficile, les trésors.

## Objectif

Le joueur entre dans un donjon carré par le coin en haut à gauche et doit ramasser tous les trésors avant de perdre tous ses points de vie. Il y a trois niveaux :

- **facile** : 100 points de vie, 3 trésors visibles, monstres immobiles ;
- **moyen** : 20 points de vie, 6 trésors cachés, les monstres les plus forts se déplacent d'une case à chaque tour et peuvent attaquer ;
- **difficile** : 10 points de vie, 10 trésors cachés, tous les monstres bougent (diagonales comprises), trois pièges invisibles, une trousse de soin tous les 3 tours et un nouveau monstre tous les 5 tours.

Le but du projet est d'en faire un vrai jeu, propre et vérifiable : des règles exactes, une logique séparée de l'affichage et du clavier pour pouvoir tout tester, et tout l'aléatoire tiré d'une seule graine pour rejouer une partie à l'identique. Un joueur automatique sert à la fois d'indice pour le joueur, d'outil de test et d'instrument de mesure : il joue des milliers de parties pour mesurer la difficulté de chaque niveau.

## Fonctionnalités

- **Règles complètes** des trois niveaux : combats, trésors, pièges mortels et avertissements, trousses de soin, déplacements des monstres (et leurs attaques), apparitions au début du tour, victoire et défaite.
- **Partie dans le terminal** (`dungeon play`) : touches `w` `a` `s` `d`, `?` pour un indice, `q` pour quitter. Une touche inconnue ou un mur ne coûtent pas de tour.
- **Parties reproductibles** : chaque partie affiche sa graine, et `--seed` la rejoue à l'identique (placement, monstres, apparitions).
- **Joueur automatique** (`dungeon auto`) : plus court chemin par parcours en largeur vers le trésor possible le plus proche, déduction des pièges à partir des avertissements, et prudence face aux monstres qui pourraient porter un coup mortel.
- **Statistiques** (`dungeon stats`) : taux de victoire, longueur des parties et causes de défaite sur des milliers de parties, avec le joueur automatique ou un joueur qui joue au hasard.
- **Cartes au format de l'énoncé**, vérifiées ligne par ligne (taille, lettres `A` à `J`, positions, entrée libre), et trois cartes originales de 6×6 à 15×15.
- **Interface de l'énoncé** conservée (`lire_carte`, `grille_string`, `afficher_grille`, `deplacer_personnage`) au-dessus du nouveau moteur.
- Script de **benchmark** reproductible.

## Documents

- [Rapport technique](docs/rapport-technique.pdf) : conception, implémentation, tests et mesures en détail.
- [Rapport de projet](docs/rapport-de-projet.pdf) : le projet en deux pages.

## Installation

Python 3.10 ou plus récent.

```bash
git clone https://github.com/Adamz-OG/dungeon-explorer.git
cd dungeon-explorer
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -e ".[dev]"          # installe la commande dungeon et les outils de test
```

Sans installation, on peut aussi lancer `PYTHONPATH=src python -m dungeon ...` depuis la racine du dépôt.

## Utilisation

### En ligne de commande

```bash
dungeon maps                               # cartes fournies : cellar, crypt, catacombs
dungeon play                               # jouer (la difficulté est demandée)
dungeon play --difficulty 2 --seed 42      # niveau difficile, partie n° 42
dungeon play --map ma_carte.txt            # jouer sur son propre fichier de carte
dungeon auto --difficulty 1 --seed 3       # regarder le joueur automatique, tour par tour
dungeon auto --difficulty 2 --quiet        # seulement la carte finale et le résultat
dungeon stats --games 1000                 # taux de victoire sur 1 000 parties par niveau
dungeon stats --player random              # même mesure avec des coups au hasard
```

La commande `play` se termine avec le code 0 si la partie est gagnée, 1 si elle est perdue et 2 si le joueur quitte.

Un fichier de carte suit le format de l'énoncé : la taille du donjon carré, puis une ligne par type de monstre avec ses positions `ligne,colonne` séparées par des points-virgules. La case `(0, 0)` est l'entrée.

```
Taille : 10
Monstre A : 1,4 ; 8,6
Monstre C : 3,1 ; 6,8
Monstre E : 5,5
Monstre H : 2,7 ; 7,2
```

Un monstre de type `A` inflige 3 points de dégâts, `B` 6, et ainsi de suite jusqu'à `J` (30).

### Depuis Python

```python
from dungeon import AutoPlayer, Difficulty, Direction, Game, bundled_map, play_out

game = Game(bundled_map("crypt"), Difficulty.HARD, seed=42)
game.move(Direction.RIGHT)        # [TrapWarning(count=1)]
game.move(Direction.RIGHT)        # [TrapWarning(count=1), KitAppeared(position=(4, 7))]

view = game.view()                # ce que voit le joueur : ni pièges, ni trésors cachés
print(view.hp, view.treasures_left, view.nearby_traps)   # 10 10 1
print(AutoPlayer().choose(view))                         # Direction.DOWN

outcome = play_out(Game(bundled_map("crypt"), Difficulty.MEDIUM, seed=3), AutoPlayer())
print(outcome.won, outcome.turns)                        # True 70
```

## Tests et qualité

```bash
pytest                       # 255 tests
pytest --cov=dungeon         # couverture : 100 %
ruff check src tests benchmarks
mypy src tests               # typage strict
```

Les tests couvrent chaque module séparément : carte, règles, moteur, joueur automatique, simulation, affichage, partie interactive, interface de l'énoncé et ligne de commande. Les situations précises (un monstre coincé qui n'a que la case du joueur pour bouger, un donjon plein où rien ne peut apparaître) sont dessinées en quelques lignes de texte dans les tests. Plusieurs tests vérifient des propriétés sur des centaines de parties plutôt que des exemples :

- **invariants** : pendant des parties au hasard, jamais deux choses sur la même case, jamais de points de vie négatifs, les pièges ne bougent pas et la partie se termine toujours par un événement de fin ;
- **reproductibilité** : une graine et une liste de coups redonnent exactement les mêmes événements, le même chemin et les mêmes monstres ;
- **déductions justes** : à chaque tour de 25 parties difficiles, chaque piège déduit par le joueur automatique est un vrai piège, aucune case jugée sûre n'en cache un, et aucune case jugée vide ne cache de trésor ;
- **plus court chemin** : sur 400 grilles aléatoires avec obstacles, suivre le parcours en largeur atteint la cible la plus proche en exactement la distance calculée par une méthode indépendante ;
- **aller-retour** : écrire une carte puis la relire redonne exactement la même carte, sur 300 cartes aléatoires.

Un workflow GitHub Actions relance le lint, le typage et les tests sous Python 3.10 à 3.13 à chaque push.

## Résultats

Mesures obtenues avec `python benchmarks/benchmark.py` (Python 3.13, Linux). Chaque partie est tirée d'une graine (0 à 9 999) : deux exécutions jouent exactement les mêmes parties.

Sur la crypte (10×10, 7 monstres), 10 000 parties par niveau :

| Niveau | Points de vie | Trésors | Victoires du joueur automatique | Coups par victoire | Tué par un monstre | Tombé dans un piège | Victoires au hasard |
|---|---:|---:|---:|---:|---:|---:|---:|
| facile | 100 | 3 visibles | 100 % | 17,1 | 0 | 0 | 93,3 % |
| moyen | 20 | 6 cachés | 99,98 % | 71,8 | 2 | 0 | 0,13 % |
| difficile | 10 | 10 cachés | 16,3 % | 81,5 | 8 014 | 354 | 0 % |

Sur les trois cartes fournies (2 000 parties par niveau pour la cave et les catacombes) :

| Carte | Taille | Monstres | Facile | Moyen | Difficile |
|---|---:|---:|---:|---:|---:|
| `cellar` | 6×6 | 3 | 100 % (10,1 coups) | 100 % (28,4 coups) | 8,2 % (34,8 coups) |
| `crypt` | 10×10 | 7 | 100 % (17,1 coups) | 99,98 % (71,8 coups) | 16,3 % (81,5 coups) |
| `catacombs` | 15×15 | 10 | 100 % (25,8 coups) | 100 % (164,0 coups) | 39,6 % (163,5 coups) |

Ce qu'il faut retenir :

- Le joueur automatique gagne pratiquement toutes les parties faciles et moyennes ; en jouant au hasard, on gagne 13 parties moyennes sur 10 000.
- Le niveau difficile porte bien son nom : avec 10 points de vie, un monstre tiré au hasard sur 10 types tue d'un seul coup dans 7 cas sur 10, et il en apparaît un nouveau tous les 5 tours. Le joueur automatique gagne tout de même 16,3 % des parties sur la crypte, et 39,6 % sur les catacombes, où il y a plus de place pour contourner les monstres.
- Un tour complet (déplacement, monstres, apparitions et dessin de la carte) prend 16,9 µs en facile, 21,4 µs en moyen et 49,2 µs en difficile, et un choix du joueur automatique de 36,1 à 55,3 µs : les 30 000 parties du joueur automatique sur la crypte sont jouées en 102,4 s.

Par rapport à ma version de 2024 (mesurée sur la même carte avec 900 parties jouées au hasard, 300 par niveau, code non publié) :

- elle ne déclenchait **aucun combat** : dans la fonction des rencontres, la boucle sur les monstres réutilisait le nom de la variable de colonne. Sur 42 814 passages sur un monstre, 0 combat ; sur 2 121 passages sur un piège, 0 piège déclenché ; sur 33 003 passages sur une trousse, 0 trousse ramassée. Il était impossible de perdre ;
- au niveau moyen, les monstres ne bougeaient jamais ; au niveau difficile, ils ne pouvaient pas attaquer, s'empilaient sur la même case et marchaient sur les trésors, et 27 % des apparitions tombaient sur une case déjà occupée ;
- en difficile, les trousses jamais ramassées remplissaient la carte : **295 parties sur 300 se figeaient** (boucle infinie) entre le 235e et le 255e tour, et une carte 4×4 se figeait avant même le premier tour ;
- une touche invalide comptait comme un tour, une lettre à la place de la difficulté, une ligne vide ou un monstre hors de la carte faisaient planter le programme, et la graine dépendait de l'heure.

Un tour prend à peu près le même temps qu'en 2024 (20,6 µs, 20,2 µs et 70,0 µs), alors que l'ancienne version sautait une bonne partie des règles.

## Comment ça marche

```mermaid
flowchart LR
    F[Fichier de carte] --> M[Lecture et<br/>vérification]
    M --> G[Moteur Game<br/>règles + graine]
    K[Clavier<br/>play.py] --> G
    G --> V[View<br/>ce que voit le joueur]
    G --> E[Événements]
    V --> T[Affichage<br/>text.py]
    E --> T
    V --> A[Joueur automatique<br/>parcours en largeur]
    A -->|un coup| G
```

1. **Un moteur sans entrée ni sortie** : la classe `Game` garde l'état (joueur, points de vie, monstres, trésors, pièges, trousses) et joue un tour quand on lui donne une direction. Elle renvoie une liste d'événements (`TreasureFound`, `Fight`, `TrapWarning`...) et n'affiche jamais rien.
2. **Un tour dans l'ordre de l'énoncé** : le joueur avance d'une case ; s'il trouve un trésor, un monstre, une trousse ou un piège, l'effet s'applique ; un avertissement signale les pièges voisins ; puis les monstres mobiles se déplacent et peuvent attaquer ; enfin le tour suivant commence par les apparitions (une trousse tous les 3 tours, un monstre tous les 5).
3. **Une seule graine** : tous les tirages (trésors, pièges, déplacements des monstres, apparitions) passent par un même `random.Random(graine)`, toujours dans le même ordre. Une graine et une liste de coups suffisent pour rejouer une partie.
4. **Ce que voit le joueur** : `game.view()` renvoie une `View` sans pièges et, aux niveaux moyen et difficile, sans trésors. L'affichage et le joueur automatique ne reçoivent que cette vue : le joueur automatique ne triche pas.
5. **Le joueur automatique** garde en mémoire les cases visitées et les avertissements. Il en déduit les pièges comme au démineur, puis cherche par parcours en largeur le plus court chemin vers la case la plus proche qui peut encore cacher un trésor (ou vers une trousse). Il évite d'abord les monstres, les pièges connus ou possibles et les cases où un monstre pourrait l'achever au tour suivant ; s'il n'existe aucun chemin, il accepte un peu plus de risque, niveau par niveau.

## Structure du dépôt

```
dungeon-explorer/
├── src/dungeon/
│   ├── geometry.py     # positions, directions, cases voisines (tables précalculées)
│   ├── rules.py        # niveaux, dégâts des monstres, constantes de l'énoncé
│   ├── dungeon_map.py  # lecture, vérification et écriture des cartes, cartes fournies
│   ├── events.py       # événements d'un tour (trésor, combat, piège, apparition...)
│   ├── game.py         # moteur : état, tours, monstres, apparitions, vue du joueur
│   ├── autoplayer.py   # parcours en largeur, déduction des pièges, joueur au hasard
│   ├── simulate.py     # parties complètes et statistiques sur plusieurs graines
│   ├── text.py         # dessin de la carte et texte de chaque événement
│   ├── play.py         # boucle de jeu interactive (lecture et affichage en paramètres)
│   ├── compat.py       # interface de l'énoncé sur le nouveau moteur
│   ├── cli.py          # commandes play, auto, stats, maps
│   ├── __main__.py     # python -m dungeon
│   └── maps/           # trois cartes originales : cellar, crypt, catacombs
├── tests/              # un fichier de tests par module
├── benchmarks/benchmark.py
├── docs/               # rapports PDF et image de couverture
├── .github/workflows/tests.yml
├── pyproject.toml
└── LICENSE
```

## Choix techniques

- **Le moteur ne lit et n'affiche rien.** `Game` reçoit des directions et renvoie des événements ; `play` reçoit en paramètres la fonction qui lit une touche et celle qui affiche. Les tests jouent des parties entières sans terminal, et la même logique sert au jeu, au joueur automatique et à l'interface de l'énoncé.
- **Des ensembles et des dictionnaires indexés par position.** Les monstres sont un dictionnaire `position → type`, les trésors, pièges et trousses des ensembles de positions : savoir ce qu'il y a sur une case coûte une recherche, et une case ne peut pas contenir deux monstres.
- **Un générateur aléatoire par partie.** Le module `random` global dépend de tout le programme ; un `random.Random(graine)` propre à la partie garantit qu'elle se rejoue à l'identique, même si d'autres parties tournent à côté (le joueur au hasard a son propre générateur).
- **Une vue séparée de l'état.** Le joueur automatique ne reçoit que ce qu'un humain voit à l'écran. Ses victoires mesurent donc la difficulté réelle du jeu, pas la facilité de tricher.
- **Le parcours en largeur plutôt qu'A\*.** Tous les déplacements coûtent un tour et la carte compte au plus quelques centaines de cases : le parcours en largeur trouve le plus court chemin sans heuristique à justifier, et le premier pas du chemin suffit, puisque tout est recalculé au tour suivant.
- **Seuls les coups mortels sont évités.** Une première version évitait toutes les cases qu'un monstre mobile pouvait atteindre : sur la petite carte, elle tournait parfois en rond, en face d'un monstre coincé qui faisait des allers-retours. En n'évitant que les coups qui tueraient, le joueur avance, et il gagne aussi plus souvent en difficile.
- **Des voisinages précalculés.** Les cases voisines de chaque case sont calculées une seule fois par taille de carte : c'est l'opération la plus fréquente (monstres, avertissements, parcours), et le profilage montrait qu'elle prenait l'essentiel du temps d'un tour.
- **Des règles de l'énoncé interprétées simplement**, et testées : une case « inoccupée » ne contient rien (ni monstre, ni trésor, ni piège, ni trousse) ; les apparitions ont lieu au début des tours 3, 6, 9... et 5, 10, 15... ; s'il n'y a plus de case libre, rien n'apparaît au lieu de bloquer le jeu ; une carte trop petite pour le niveau choisi est refusée avec un message clair.
- **L'interface de l'énoncé gardée à part.** `compat.py` reprend les fonctions demandées, avec leurs signatures et les lettres `h`, `b`, `g`, `d`, au-dessus du nouveau moteur.

## Limites et pistes

- Le joueur automatique ne prévoit qu'un coup d'avance pour les monstres. Calculer la probabilité d'être attaqué sur chaque chemin, ou attendre qu'un monstre s'éloigne, améliorerait sans doute le taux de victoire en difficile.
- Il explore en allant toujours vers la case inconnue la plus proche ; un ordre de visite qui couvre la carte en moins de pas (par bandes, par exemple) raccourcirait les parties.
- Il n'y a ni sauvegarde, ni tableau des scores, ni annulation du dernier coup.
- L'affichage est en texte simple, sans couleurs ; la logique étant séparée, une interface graphique pourrait se brancher sur la même `View`.
- Les messages du jeu sont en anglais, comme le code.

## Ce que j'ai appris

- **Séparer la logique de l'affichage et des entrées** : c'est ce qui rend un jeu interactif entièrement testable, et ce qui m'a permis de mesurer les bugs de ma première version au lieu de les deviner.
- **Rendre l'aléatoire reproductible** : avec une graine et un générateur propre à chaque partie, un bug observé une fois se rejoue autant de fois qu'il faut, et un test peut porter sur une partie précise.
- **Modéliser un déplacement comme un graphe** : chaque case est un sommet, chaque pas une arête, et le plus court chemin devient un parcours en largeur.
- **Raisonner sur une information incomplète** : déduire la position des pièges à partir des avertissements, exactement comme au démineur, et vérifier par des tests que chaque déduction est juste.
- **Mesurer plutôt que croire** : mon ancien rapport disait que les collisions étaient détectées « en temps réel », alors qu'aucun combat n'avait jamais lieu. Il a suffi de faire jouer des centaines de parties à un programme pour le voir. Les mesures m'ont aussi montré qu'une version plus prudente du joueur automatique gagnait moins souvent.
- Organiser un projet Python propre : paquet `src/`, données de paquet, `pyproject.toml`, Pytest, ruff, mypy strict, intégration continue.

## Contexte

Projet réalisé à l'origine en 2024 dans le cadre du cours INFO-F101 Programmation à l'Université libre de Bruxelles (ULB), puis entièrement réécrit en 2026 : règles corrigées, logique séparée de l'affichage, graine, joueur automatique, cartes originales, tests et mesures.

## Licence

MIT, voir [LICENSE](LICENSE).
