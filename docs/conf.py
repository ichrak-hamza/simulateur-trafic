"""Configuration de Sphinx pour la documentation de simulateur_trafic."""
import os
import sys

sys.path.insert(0, os.path.abspath("../src"))

import simulateur_trafic  # noqa: E402

project = "simulateur_trafic"
author = "Équipe TP2"
copyright = "2025-2026, Équipe TP2"
release = simulateur_trafic.__version__
version = ".".join(release.split(".")[:2])
language = "fr"

extensions = [
    "sphinx.ext.autodoc",      # documentation générée depuis les docstrings
    "sphinx.ext.napoleon",     # docstrings au style Google (Args / Returns)
    "sphinx.ext.viewcode",     # lien vers le code source
]

napoleon_google_docstring = True
napoleon_numpy_docstring = False
autodoc_member_order = "bysource"
autodoc_default_options = {"members": True, "show-inheritance": True}

templates_path = []
exclude_patterns = ["_build"]
html_theme = "alabaster"
html_static_path = ["_static"]
