"""Exceptions personnalisées du package ``simulateur_trafic``.

Toutes les erreurs levées volontairement par le package héritent de
:class:`SimulateurError`. Un utilisateur peut donc écrire un seul ``except
SimulateurError`` pour intercepter toute erreur propre au simulateur.

Chaque exception hérite **aussi** de l'exception standard de même nature
(``ValueError``, ``TypeError``, ``RuntimeError``, ``FileNotFoundError``). Le
code qui interceptait déjà ``ValueError`` ou ``TypeError`` continue donc de
fonctionner (compatibilité ascendante).

Hiérarchie::

    SimulateurError
    ├── TypeInvalideError            (+ TypeError)
    ├── ValeurInvalideError          (+ ValueError)
    │   ├── ConfigurationInvalideError
    │   ├── ElementInconnuError
    │   └── ElementDejaExistantError
    ├── EtatInvalideError            (+ RuntimeError)
    └── FichierConfigIntrouvableError (+ FileNotFoundError)

Exemple:
    >>> from simulateur_trafic.exceptions import (
    ...     SimulateurError, ValeurInvalideError)
    >>> try:
    ...     raise ValeurInvalideError("vitesse négative")
    ... except SimulateurError as erreur:
    ...     print(f"Erreur du simulateur : {erreur}")
    Erreur du simulateur : vitesse négative
    >>> issubclass(ValeurInvalideError, ValueError)
    True
"""


class SimulateurError(Exception):
    """Classe de base de toutes les erreurs propres au simulateur de trafic."""


class TypeInvalideError(SimulateurError, TypeError):
    """Un argument n'a pas le type attendu (ex. ``"50"`` au lieu de ``50``)."""


class ValeurInvalideError(SimulateurError, ValueError):
    """Un argument a le bon type mais une valeur inacceptable (négative, nulle,
    NaN, vide...)."""


class ConfigurationInvalideError(ValeurInvalideError):
    """La configuration du réseau ou de la simulation est incomplète ou
    incohérente."""


class ElementInconnuError(ValeurInvalideError):
    """Une route ou une intersection référencée n'existe pas dans le réseau."""


class ElementDejaExistantError(ValeurInvalideError):
    """Une route, une intersection ou un véhicule existe déjà (doublon
    refusé)."""


class EtatInvalideError(SimulateurError, RuntimeError):
    """Une opération est demandée dans un état incompatible (ex. véhicule sans
    route)."""


class FichierConfigIntrouvableError(SimulateurError, FileNotFoundError):
    """Le fichier de configuration JSON demandé n'existe pas."""
