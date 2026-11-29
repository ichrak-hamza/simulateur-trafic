# Simulateur de trafic routier (`traffic-simulator`)

> **Nom de distribution** (pour `pip install`) : `traffic-simulator`
> **Nom du module** (pour `import`) : `simulateur_trafic`

Package Python qui simule le déplacement de véhicules sur un réseau routier : routes à capacité
limitée, intersections à débit limité, calcul d'itinéraires, congestion, puis analyse
statistique et export des résultats (CSV, JSON, graphiques).

## Fonctionnalités

- **Réseau routier** décrit dans un fichier JSON : routes (longueur, limite de vitesse, capacité)
  et intersections (débit par pas de temps).
- **Véhicules** avec vitesse désirée, destination et itinéraire calculé par l'algorithme de
  Dijkstra (temps de parcours à vitesse libre).
- **Règles de déplacement** : vitesse plafonnée par la limite de la route, ralentie par la
  congestion (de 100 % à 20 % de la vitesse), aucun dépassement, écart minimal de 5 m.
- **Intersections** : nombre limité de véhicules autorisés à passer par pas ; une règle de
  patience (`ReseauRoutier.PATIENCE_S`, 300 s) évite les interblocages.
- **Feux de circulation** (`TrafficLight`) : cycle rouge, vert, orange associé à une
  intersection ; un véhicule arrivé en bout de route ne traverse que si le feu est vert.
- **Génération aléatoire reproductible** de véhicules (graine fixée dans la configuration).
- **Analyse** : vitesses moyennes, zones de congestion, temps de parcours.
- **Sorties** : affichage console, `historique.csv`, `resume.json`, états intermédiaires JSON
  et `graphiques.png`.

## Prérequis

- Python **3.10 ou supérieur**
- `matplotlib >= 3.7` (seule dépendance obligatoire : graphiques)
- Facultatifs (extras) : `test` (pytest), `docs` (sphinx), `profil`, `accel` (numpy, numba, cython)

## Installation

### Utilisateur : depuis un registre (PyPI / TestPyPI)

```bash
python -m venv .venv
source .venv/bin/activate            # Windows : .venv\Scripts\activate

pip install traffic-simulator                       # depuis PyPI
# ou, depuis TestPyPI (matplotlib est pris sur l'index officiel) :
pip install --index-url https://test.pypi.org/simple/ \
            --extra-index-url https://pypi.org/simple/ traffic-simulator
```

```bash
python -c "import simulateur_trafic; print(simulateur_trafic.__version__)"
simulateur-trafic --help
```

### Développeur : depuis les sources

```bash
pip install -r requirements.txt       # dépendances seules
pip install -e ".[dev]"               # ou ".[test]", ".[docs]", ".[profil]"
```

### Construire et vérifier les distributions

```bash
python -m pip install --upgrade build twine
python -m build                       # -> dist/*.tar.gz (sdist) et dist/*.whl (wheel)
python -m twine check dist/*
python -m twine upload --repository testpypi dist/*   # jeton API : ~/.pypirc ou variables d'environnement
```

Le jeton d'authentification ne doit jamais figurer dans le code ni dans un fichier livré.

## Structure du projet

```
simulateur_trafic/
├── src/simulateur_trafic/        # le seul package installé
│   ├── __init__.py               # __version__ et exports principaux
│   ├── __main__.py               # ligne de commande (python -m simulateur_trafic)
│   ├── exceptions.py             # exceptions personnalisées
│   ├── core/                     # simulateur.py, analyseur.py
│   ├── models/                   # vehicule.py, route.py, reseau.py, traffic_lights.py, validation.py
│   └── out/                      # affichage.py, export.py
├── tests/                        # suite pytest (voir « Tests »)
├── docs/                         # documentation Sphinx (make html)
├── outils/                       # profilage.py, scenarios.py
├── data/                         # config_reseau.json, config_feux.json (réseau avec feux)
├── .github/workflows/ci.yml      # intégration continue (GitHub Actions)
├── rapport/                      # preuves de la distribution (twine check, installation)
├── pyproject.toml  setup.py  MANIFEST.in  LICENSE  pytest.ini  .flake8
├── requirements.txt  CHANGELOG.md  client.py   # client.py : exemple hors projet
└── README.md
```

## Exemple d'utilisation

En ligne de commande (60 tours de 60 s, état exporté toutes les 20 minutes) :

```bash
python -m simulateur_trafic data/config_reseau.json --sortie resultats
simulateur-trafic --help          # après pip install -e .
```

Depuis Python, tout s'importe depuis la racine du package :

```python
from simulateur_trafic import Simulateur
from simulateur_trafic.out import affichage, export

simu = Simulateur("data/config_reseau.json")
analyseur = simu.lancer_simulation(n_tours=60, delta_t=60,
                                   intervalle_affichage=20,
                                   dossier_export="resultats/etats")
affichage.afficher_rapport(analyseur)
export.export_csv(analyseur, "resultats/historique.csv")
export.export_json(analyseur, "resultats/resume.json")
affichage.tracer_graphiques(analyseur, "resultats/graphiques.png")
```

Construire un réseau à la main :

```python
from simulateur_trafic import ReseauRoutier, Route, Vehicule

reseau = ReseauRoutier()
reseau.ajouter_route(Route("R1", longueur=1.0, limite_vitesse=50, origine="A", destination="B"))
reseau.ajouter_route(Route("R2", longueur=1.0, limite_vitesse=50, origine="B", destination="C"))

v = Vehicule("V1", vitesse_desiree=60, destination="C")
reseau.injecter_vehicule(v, "R1")        # True si l'entrée est libre
for _ in range(10):
    reseau.mettre_a_jour(60)             # pas de 60 s
print(v.arrive)                          # True
```

### Format du fichier de configuration

```json
{
  "intersections": [{"nom": "A", "capacite_passage": 4}],
  "routes": [{"nom": "R1", "origine": "A", "destination": "B",
              "longueur": 3.0, "limite_vitesse": 50, "capacite": 25}],
  "vehicules": [{"id": "V001", "route_depart": "R1", "destination": "D",
                 "vitesse_desiree": 60, "tour_depart": 0}],
  "generation": {"nombre": 200, "etalement_tours": 15,
                 "vitesse_desiree": [40, 90], "graine": 42}
}
```

Unités : longueurs en km, vitesses en km/h, `delta_t` en secondes. Seule la clé `routes` est
obligatoire ; `capacite` vaut par défaut un véhicule tous les 7 m.

### Feux de circulation

Un feu suit le cycle RED, GREEN, ORANGE, RED et démarre au rouge. Seul le vert autorise le
passage ; le rouge et l'orange font arrêter le véhicule en bout de route.

```python
import simulateur_trafic as st

feu = st.TrafficLight("F1", red_duration=30, green_duration=25, orange_duration=5)
feu.update(30)                 # fin du rouge
print(feu.get_state(), feu.can_pass())     # GREEN True

reseau = st.ReseauRoutier()
reseau.ajouter_route(st.Route("R1", 0.5, 50, "A", "B"))
reseau.ajouter_route(st.Route("R2", 0.5, 50, "B", "C"))
reseau.ajouter_feu("B", st.TrafficLight("F1"))   # feu à l'intersection B
```

Dans le fichier de configuration, un feu se décrit dans l'intersection (voir
`data/config_feux.json`) :

```json
{"nom": "B", "capacite_passage": 4,
 "feu": {"red_duration": 30, "green_duration": 25, "orange_duration": 5}}
```

Durées en secondes, strictement positives (`ValueError` sinon). Les feux avancent de `delta_t`
à chaque pas ; l'arrivée à la destination finale n'est pas bloquée par un feu, et la règle de
patience ne force jamais un feu rouge.

### Erreurs levées

Toutes les erreurs volontaires héritent de `SimulateurError`
(`simulateur_trafic.exceptions`) **et** de l'exception standard équivalente :

| Exception | Hérite aussi de | Quand |
|---|---|---|
| `TypeInvalideError` | `TypeError` | mauvais type (`"50"` au lieu de `50`) |
| `ValeurInvalideError` | `ValueError` | valeur négative, nulle, NaN, texte vide... |
| `ConfigurationInvalideError` | `ValeurInvalideError` | configuration incomplète ou incohérente, JSON malformé |
| `ElementInconnuError` | `ValeurInvalideError` | route ou intersection inconnue |
| `ElementDejaExistantError` | `ValeurInvalideError` | doublon (route, intersection, véhicule) |
| `EtatInvalideError` | `RuntimeError` | véhicule sans route que l'on déplace |
| `FichierConfigIntrouvableError` | `FileNotFoundError` | fichier de configuration absent |

```python
try:
    Simulateur("config.json")
except SimulateurError as erreur:
    print(erreur)
```

En ligne de commande, ces erreurs donnent un message sur `stderr` et le code
de sortie 2 (pas de trace d'appels).

## Tests

```bash
pytest -v                                   # tout : tests + doctests (docstrings et docs/*.rst)
pytest -m smoke -v                          # tests essentiels et rapides
pytest -m "not slow" -v                     # tout sauf les tests lents
pytest -m "integration or regression" -v
pytest -m performance -v
pytest --cov=simulateur_trafic --cov-branch --cov-report=term-missing
coverage run -m pytest && coverage report   # variante du cours
pytest --fixtures-per-test tests/test_fixtures_avancees.py
python -m unittest -v tests.test_unittest_exemple
```

| Fichier | Niveau / objet | Marker |
|---|---|---|
| `test_vehicule.py`, `test_route.py`, `test_reseau.py`, `test_analyseur.py`, `test_export.py`, `test_simulation.py` | unitaires, un fichier par module | |
| `test_smoke.py` | fumée | `smoke` |
| `test_integration.py` | intégration (plusieurs composants, pipeline complet) | `integration` |
| `test_fonctionnel.py` | fonctionnels, boîte noire (règles du simulateur) | `functional` |
| `test_regression.py` | non-régression (résultats de référence, anomalies corrigées) | `regression` |
| `test_acceptation.py` | acceptation (ligne de commande, critères A1 à A5) | `acceptance` |
| `test_performance.py` | performance (budgets de temps) | `performance`, `slow` |
| `test_exceptions.py` | exceptions personnalisées | |
| `test_traffic_lights.py` | feux de circulation : unitaires, paramétrés, véhicule face au feu, non-régression | |
| `test_fixtures_avancees.py` | fixtures : yield, paramétrées, chaînées, scopes | |
| `test_unittest_exemple.py` | version `unittest` (setUp/tearDown) | |
| `test_cli_et_couverture.py` | `main()` en-processus et branches rares | |

Les markers sont déclarés dans `pytest.ini` (`--strict-markers`). Le détail des
résultats, de la couverture et du profilage est dans
[`rapport/RAPPORT.md`](rapport/RAPPORT.md).

## Documentation

```bash
pip install -e ".[docs]"
sphinx-build -b html docs docs/_build/html     # ouvrir docs/_build/html/index.html
```

## Profilage et performances

```bash
python outils/profilage.py temps            # chronométrage
python outils/profilage.py cprofile         # cProfile (+ snakeviz profil.prof)
python outils/profilage.py lignes           # line_profiler
python outils/profilage.py memoire          # tracemalloc
```

## Limite connue

Pour éviter les interblocages, un véhicule qui attend depuis plus de `PATIENCE_S` secondes
s'insère même sur une route saturée : l'occupation peut alors dépasser 100 %. Ces
dépassements sont comptés dans `ReseauRoutier.insertions_forcees`.
