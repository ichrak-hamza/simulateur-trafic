"""Fonctions de validation des paramètres partagées par tous les modules.

Convention du package :

* mauvais **type** (ex. ``"50"`` au lieu de ``50``)  -> ``TypeError`` ;
* bonne nature mais **valeur** inacceptable (négative, nulle, NaN, vide...) ->
  ``ValueError``.

Les booléens sont refusés comme nombres (``True`` est un ``int`` en Python mais
n'a aucun sens comme vitesse ou comme longueur).
"""

import math
from numbers import Integral, Real

from simulateur_trafic.exceptions import TypeInvalideError, ValeurInvalideError


def valider_texte(valeur, nom):
    """Vérifie qu'une valeur est une chaîne non vide.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.

    Returns:
        str: la valeur, inchangée.

    Raises:
        TypeInvalideError: si ``valeur`` n'est pas une chaîne.
        ValeurInvalideError: si la chaîne est vide ou ne contient que des
            espaces.

    Example:
        >>> valider_texte("R1", "nom")
        'R1'
        >>> try:
        ...     valider_texte("  ", "nom")
        ... except ValueError as erreur:
        ...     print(erreur)
        nom ne doit pas être vide
    """
    if not isinstance(valeur, str):
        raise TypeInvalideError(
            f"{nom} doit être une chaîne de caractères (reçu : "
            f"{type(valeur).__name__})"
        )
    if not valeur.strip():
        raise ValeurInvalideError(f"{nom} ne doit pas être vide")
    return valeur


def valider_reel_positif(valeur, nom):
    """Vérifie qu'une valeur est un nombre réel fini strictement positif.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.

    Returns:
        int | float: la valeur, inchangée.

    Raises:
        TypeInvalideError: si ``valeur`` n'est pas un nombre réel (ou est un
            booléen).
        ValeurInvalideError: si ``valeur`` est NaN, infinie, nulle ou négative.

    Example:
        >>> valider_reel_positif(50, "vitesse")
        50
        >>> try:
        ...     valider_reel_positif("50", "vitesse")
        ... except TypeError as erreur:
        ...     print(erreur)
        vitesse doit être un nombre (reçu : str)
    """
    if isinstance(valeur, bool) or not isinstance(valeur, Real):
        raise TypeInvalideError(
            f"{nom} doit être un nombre (reçu : {type(valeur).__name__})"
        )
    if not math.isfinite(valeur) or valeur <= 0:
        raise ValeurInvalideError(
            f"{nom} doit être un nombre fini strictement positif (reçu : "
            f"{valeur})"
        )
    return valeur


def valider_entier(valeur, nom, minimum=0):
    """Vérifie qu'une valeur est un entier supérieur ou égal à ``minimum``.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.
        minimum (int): borne inférieure incluse (0 par défaut).

    Returns:
        int: la valeur, inchangée.

    Raises:
        TypeInvalideError: si ``valeur`` n'est pas un entier (ou est un
            booléen).
        ValeurInvalideError: si ``valeur`` est inférieure à ``minimum``.

    Example:
        >>> valider_entier(3, "capacite", minimum=1)
        3
    """
    if isinstance(valeur, bool) or not isinstance(valeur, Integral):
        raise TypeInvalideError(
            f"{nom} doit être un entier (reçu : {type(valeur).__name__})"
        )
    if valeur < minimum:
        raise ValeurInvalideError(
            f"{nom} doit être >= {minimum} (reçu : {valeur})"
        )
    return valeur


def valider_reel_non_negatif(valeur, nom):
    """Vérifie qu'une valeur est un nombre réel fini positif ou nul.

    Args:
        valeur: valeur à contrôler.
        nom (str): nom du paramètre, utilisé dans le message d'erreur.

    Returns:
        int | float: la valeur, inchangée.

    Raises:
        TypeInvalideError: si ``valeur`` n'est pas un nombre réel (ou est un
            booléen).
        ValeurInvalideError: si ``valeur`` est NaN, infinie ou négative.

    Example:
        >>> valider_reel_non_negatif(0, "temps")
        0
        >>> try:
        ...     valider_reel_non_negatif(-1, "temps")
        ... except ValueError as erreur:
        ...     print(erreur)
        temps doit être un nombre fini positif ou nul (reçu : -1)
    """
    if isinstance(valeur, bool) or not isinstance(valeur, Real):
        raise TypeInvalideError(
            f"{nom} doit être un nombre (reçu : {type(valeur).__name__})"
        )
    if not math.isfinite(valeur) or valeur < 0:
        raise ValeurInvalideError(
            f"{nom} doit être un nombre fini positif ou nul (reçu : "
            f"{valeur})"
        )
    return valeur
