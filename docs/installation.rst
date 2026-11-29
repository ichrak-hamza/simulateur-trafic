Installation
============

Prérequis : Python 3.10 ou supérieur.

.. code-block:: bash

   python -m venv .venv
   source .venv/bin/activate        # Windows : .venv\Scripts\activate

   pip install -r requirements.txt  # dépendances seules
   pip install -e ".[dev]"          # package + tests + docs + profilage

Le projet suit l'arborescence recommandée par le cours : le code vit dans
``src/simulateur_trafic/``, les tests dans ``tests/`` et la documentation dans
``docs/``. La version est définie à un seul endroit,
``simulateur_trafic.__version__``.

.. code-block:: python

   >>> import simulateur_trafic
   >>> simulateur_trafic.__version__
   '1.0.0'
