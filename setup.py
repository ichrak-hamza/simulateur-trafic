"""Compilation facultative de l'extension Cython (chapitre 3).

Par défaut, le package est du Python pur : ``python -m build`` produit une
wheel universelle (``py3-none-any``), installable partout.

Pour compiler en plus le noyau Cython (développement local) ::

    SIMULATEUR_CYTHON=1 python setup.py build_ext --inplace
    SIMULATEUR_CYTHON=1 pip install -e .      # Cython doit être installé
"""

import os

from setuptools import setup

ext = []
if os.environ.get("SIMULATEUR_CYTHON") == "1":
    from Cython.Build import cythonize

    ext = cythonize(
        "src/simulateur_trafic/accel/_noyau_cython.pyx",
        compiler_directives={"language_level": "3"},
    )

setup(ext_modules=ext)
