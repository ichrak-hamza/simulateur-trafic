Tests
=====

Les tests utilisent **pytest** (cours : chapitre 3). Ils sont dans ``tests/``,
un fichier par module, plus des fichiers par *niveau* de test.

.. code-block:: bash

   pytest -v                               # tout (tests + doctests)
   pytest -m smoke -v                      # tests essentiels et rapides
   pytest -m "not slow" -v                 # tout sauf les tests lents
   pytest -m "integration or regression"   # intégration + non-régression
   pytest --cov=simulateur_trafic --cov-report=term-missing
   pytest --fixtures-per-test tests/test_route.py

Le détail des niveaux de tests, des markers et de la couverture se trouve dans
le rapport ``rapport/RAPPORT.md`` et dans le document de documentation fourni
avec le projet.
