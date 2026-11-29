"""Noyaux de calcul accélérés (cours, chapitre 3 : Cython et Numba).

Le même calcul, le déplacement d'une file de véhicules sur une route, est
fourni en trois versions interchangeables :

* ``deplacer_file_python`` : version de référence (Python pur, NumPy) ;
* ``deplacer_file_numba`` : même code, compilé à la volée par Numba ;
* ``deplacer_file_cython`` : version Cython (``_noyau_cython.pyx``).

Numba et Cython sont facultatifs : si l'un manque, la version Python reste
disponible (voir ``DISPONIBLES``).
"""

from .noyau import ECART_MIN, DISPONIBLES, deplacer_file_python

__all__ = ["ECART_MIN", "DISPONIBLES", "deplacer_file_python"]
