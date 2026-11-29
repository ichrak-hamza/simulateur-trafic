"""Comparaison Python / Numba / Cython sur le noyau de déplacement.

``python outils/benchmark_accel.py --vehicules 1000000 --repetitions 5``

Numba est compilé au premier appel : l'appel de chauffe est exclu du chrono.
"""

import argparse
import time

import numpy as np

from simulateur_trafic.accel import DISPONIBLES


def donnees(n, graine=1):
    """Une file de ``n`` véhicules, triée de la tête vers la queue."""
    rng = np.random.default_rng(graine)
    longueur = float(n) * 0.02
    positions = np.sort(rng.uniform(0, longueur * 0.9, n))[::-1].copy()
    vitesses = rng.uniform(20, 90, n)
    return positions, vitesses, longueur


def chronometrer(fonction, n, repetitions, delta_t=60.0):
    positions, vitesses, longueur = donnees(n)
    # appel de chauffe (compilation Numba)
    fonction(positions.copy()[:10], vitesses[:10], longueur, delta_t)
    meilleur = float("inf")
    for _ in range(repetitions):
        pos = positions.copy()
        debut = time.perf_counter()
        fonction(pos, vitesses, longueur, delta_t)
        meilleur = min(meilleur, time.perf_counter() - debut)
    return meilleur


def main(argv=None):
    parseur = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parseur.add_argument("--vehicules", type=int, default=1_000_000)
    parseur.add_argument("--repetitions", type=int, default=5)
    args = parseur.parse_args(argv)
    temps = {
        nom: chronometrer(f, args.vehicules, args.repetitions)
        for nom, f in DISPONIBLES.items()
    }
    base = temps["python"]
    print(f"{args.vehicules} véhicules, meilleur de {args.repetitions}")
    for nom, t in temps.items():
        print(f"  {nom:7s} {t * 1000:10.2f} ms   x{base / t:8.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
