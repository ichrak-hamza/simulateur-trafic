Historique des versions
=======================

Versionnement sémantique MAJOR.MINOR.PATCH.

1.1.0 (TP5)
-----------

* Feux de circulation : classe ``TrafficLight`` associée aux intersections
  (``ReseauRoutier.ajouter_feu``, clé ``feu`` de la configuration). Un véhicule
  ne traverse une intersection à feu que si le feu est vert. Réseau sans feu
  inchangé.
* Intégration continue avec GitHub Actions (``.github/workflows/ci.yml``).

2.1.0
-----

* Noyau de déplacement accéléré en trois versions (Python, Numba, Cython) :
  ``simulateur_trafic.accel``. Aucun changement du comportement existant.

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
