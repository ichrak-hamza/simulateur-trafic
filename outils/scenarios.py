"""Scénarios de charge pour les tests de performance et le profilage."""


def config_grille(n=10, vehicules=1500, tours_etalement=30, graine=1):
    """Construit une configuration de réseau en grille ``n x n``.

    Chaque intersection ``(i, j)`` est reliée à ses voisines par deux routes
    (une par sens). Les véhicules sont générés aléatoirement (graine fixée).

    Args:
        n (int): côté de la grille (``n * n`` intersections).
        vehicules (int): nombre de véhicules générés.
        tours_etalement (int): nombre de tours sur lesquels ils démarrent.
        graine (int): graine du générateur aléatoire.

    Returns:
        dict: configuration pour ``Simulateur`` (après écriture en JSON).

    Example:
        >>> cfg = config_grille(3, vehicules=5)
        >>> len(cfg["routes"])  # 2 sens x 12 liaisons
        24
    """
    routes = []

    def nom(i, j):
        return f"N{i}_{j}"

    for i in range(n):
        for j in range(n):
            for di, dj in ((0, 1), (1, 0)):
                k, m = i + di, j + dj
                if k < n and m < n:
                    for a, b in (((i, j), (k, m)), ((k, m), (i, j))):
                        routes.append(
                            {
                                "nom": f"R{len(routes)}",
                                "origine": nom(*a),
                                "destination": nom(*b),
                                "longueur": 1.0,
                                "limite_vitesse": 50,
                                "capacite": 30,
                            }
                        )
    return {
        "intersections": [
            {"nom": nom(i, j), "capacite_passage": 4}
            for i in range(n)
            for j in range(n)
        ],
        "routes": routes,
        "generation": {
            "nombre": vehicules,
            "etalement_tours": tours_etalement,
            "vitesse_desiree": [40, 90],
            "graine": graine,
        },
    }
