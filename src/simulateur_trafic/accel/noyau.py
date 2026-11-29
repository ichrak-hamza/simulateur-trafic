"""Noyau de déplacement d'une file de véhicules : Python et Numba.

Le calcul reproduit ``Route.mettre_a_jour_vehicules`` : les véhicules sont
triés de la tête vers la queue ; chacun avance à sa vitesse cible sans
dépasser celui qui le précède, moins ``ECART_MIN``. La boucle a une
dépendance (chaque véhicule dépend de la *nouvelle* position du précédent) :
elle ne se vectorise pas avec NumPy, d'où l'intérêt de la compiler.
"""

from ..models.route import ECART_MIN  # source unique de la constante


def deplacer_file_python(positions, vitesses_cibles, longueur, delta_t,
                         ecart_min=ECART_MIN):
    """Fait avancer une file de véhicules (version Python de référence).

    Args:
        positions (numpy.ndarray): positions en km, triées par ordre
            **décroissant** (tête en premier). Modifié sur place.
        vitesses_cibles (numpy.ndarray): vitesses cibles en km/h.
        longueur (float): longueur de la route en km.
        delta_t (float): pas de temps en secondes.
        ecart_min (float): écart minimal entre deux véhicules en km.

    Returns:
        int: nombre de véhicules arrivés en bout de route (0 ou 1).

    Example:
        >>> import numpy as np
        >>> pos = np.array([0.5, 0.1])
        >>> deplacer_file_python(pos, np.array([36.0, 36.0]), 1.0, 10.0)
        0
        >>> [round(float(p), 3) for p in pos]
        [0.6, 0.2]
    """
    arrives = 0
    devant = -1.0
    for i in range(positions.shape[0]):
        p = positions[i]
        limite = longueur if i == 0 else max(p, devant - ecart_min)
        limite = max(limite, p)
        nouvelle = min(p + vitesses_cibles[i] * delta_t / 3600.0, limite)
        positions[i] = nouvelle
        if i == 0 and nouvelle >= longueur - 1e-9:
            arrives += 1
        devant = nouvelle
    return arrives


DISPONIBLES = {"python": deplacer_file_python}

try:  # Numba : même fonction, compilée à la volée (LLVM)
    from numba import njit

    deplacer_file_numba = njit(cache=True)(deplacer_file_python)
    DISPONIBLES["numba"] = deplacer_file_numba
except ImportError:  # pragma: no cover
    deplacer_file_numba = None

try:  # Cython : module compilé (pip install -e . avec Cython)
    from ._noyau_cython import deplacer_file_cython

    DISPONIBLES["cython"] = deplacer_file_cython
except ImportError:  # pragma: no cover
    deplacer_file_cython = None
