# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
"""Version Cython du noyau de déplacement (types C statiques)."""


def deplacer_file_cython(double[::1] positions, double[::1] vitesses_cibles,
                         double longueur, double delta_t,
                         double ecart_min=0.005):
    """Même calcul que ``deplacer_file_python``, compilé en C."""
    cdef Py_ssize_t i, n = positions.shape[0]
    cdef int arrives = 0
    cdef double p, limite, nouvelle, devant = -1.0
    for i in range(n):
        p = positions[i]
        if i == 0:
            limite = longueur
        else:
            limite = devant - ecart_min
            if limite < p:
                limite = p
        if limite < p:
            limite = p
        nouvelle = p + vitesses_cibles[i] * delta_t / 3600.0
        if nouvelle > limite:
            nouvelle = limite
        positions[i] = nouvelle
        if i == 0 and nouvelle >= longueur - 1e-9:
            arrives += 1
        devant = nouvelle
    return arrives
