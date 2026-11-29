Historique des versions
=======================

Versionnement sémantique MAJOR.MINOR.PATCH.

1.1.0 (TP5 : feux de circulation et CI)
---------------------------------------

* Nouvelle classe ``TrafficLight`` (``models/traffic_lights.py``) : cycle RED,
  GREEN, ORANGE, durées validées, ``change_state``, ``update``, ``can_pass``,
  ``reset``, ``get_state``.
* ``Intersection.feu`` / ``associer_feu`` et ``ReseauRoutier.ajouter_feu`` : un
  véhicule ne traverse une intersection à feu que si le feu est vert. Les feux
  avancent à chaque ``mettre_a_jour``. Clé ``feu`` facultative dans la
  configuration JSON. Réseau sans feu : comportement inchangé.
* Tests ``tests/test_traffic_lights.py`` ; intégration continue GitHub Actions
  (``.github/workflows/ci.yml``).

1.0.0 (distribution)
--------------------

* Première distribution du projet sous le nom ``traffic-simulator`` (module
  importable ``simulateur_trafic``) : ``pyproject.toml`` complet (setuptools),
  licence MIT, ``MANIFEST.in``, Python >= 3.10, wheel universelle (le noyau
  Cython devient optionnel : ``SIMULATEUR_CYTHON=1``). Aucune fonctionnalité
  modifiée ; la numérotation repart de 1.0.0 pour ce premier paquet publié.
  Les entrées ci-dessous sont l'historique de développement (TP 1 à 3).

2.1.0
-----

* Noyau de déplacement accéléré, en trois versions (Python, Numba, Cython) :
  ``simulateur_trafic.accel``, ``setup.py``, ``outils/benchmark_accel.py``.
  Aucun changement du comportement existant.

2.0.0
-----

* Passage à l'arborescence ``src/simulateur_trafic/`` : un seul package à nom
  unique (les anciens packages ``core``, ``models`` et ``out`` sont devenus
  ``simulateur_trafic.core``, ``.models`` et ``.out``). **Changement
  incompatible** des chemins d'import, d'où la version majeure.
* ``__version__`` et exports dans ``simulateur_trafic/__init__.py``.
* Exceptions personnalisées (``simulateur_trafic.exceptions``).
* Exemples exécutables (doctest) dans les docstrings, documentation Sphinx.
* Nouveaux niveaux de tests : intégration, fonctionnel, régression,
  acceptation, performance ; markers pytest.

1.0.0
-----

* Première version stable : validation des paramètres, docstrings, README.
