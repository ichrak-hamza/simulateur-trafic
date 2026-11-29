"""Profilage de la simulation (cours, chapitre 3 : optimisation du code).

Trois outils, du plus global au plus fin :

Profilage de la simulation (cours chapitre 3 : optimisation du code).
   ``python outils/profilage.py cprofile`` écrit ``profil.prof`` qu'on peut
   ouvrir avec SnakeViz : ``snakeviz profil.prof``.
2. **line_profiler** (temps ligne par ligne) :
   ``python outils/profilage.py lignes`` (ou ``kernprof -l -v``).
3. **memory_profiler / tracemalloc** (mémoire) :
   ``python outils/profilage.py memoire``.

Exemple : ``python outils/profilage.py cprofile --tours 60``.
"""

import argparse
import cProfile
import io
import pstats
import sys
import time
import tracemalloc
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
CONFIG = RACINE / "data" / "config_reseau.json"


def simuler(tours=60, config=CONFIG):
    """Lance la simulation sans affichage et renvoie l'analyseur."""
    from simulateur_trafic.core.simulateur import Simulateur

    return Simulateur(str(config)).lancer_simulation(tours, 60)


def profil_cprofile(tours, sortie, top):
    """cProfile : tottime = hors sous-appels ; cumtime = avec sous-appels."""
    profil = cProfile.Profile()
    profil.enable()
    simuler(tours)
    profil.disable()
    profil.dump_stats(str(sortie))
    for tri in ("tottime", "cumulative"):
        flux = io.StringIO()
        stats = pstats.Stats(profil, stream=flux).sort_stats(tri)
        stats.print_stats(top)
        print(f"=== cProfile, tri par {tri} ===")
        print(flux.getvalue())
    print(f"Profil enregistré dans {sortie} (snakeviz {sortie})")


def profil_lignes(tours, top):
    """line_profiler : temps ligne par ligne des fonctions les plus chaudes."""
    from line_profiler import LineProfiler

    from simulateur_trafic.models.reseau import ReseauRoutier
    from simulateur_trafic.models.route import Route

    lp = LineProfiler()
    for fonction in (
        Route.mettre_a_jour_vehicules,
        Route.entree_libre,
        ReseauRoutier.mettre_a_jour,
        ReseauRoutier._gerer_fin_de_route,
    ):
        lp.add_function(fonction)
    lp.enable()
    simuler(tours)
    lp.disable()
    lp.print_stats(output_unit=1e-3)


def profil_memoire(tours):
    """tracemalloc (bibliothèque standard) : pic et principales allocations."""
    tracemalloc.start()
    simuler(tours)
    courant, pic = tracemalloc.get_traced_memory()
    print(f"Mémoire : courante {courant / 1e6:.2f} Mo, pic {pic / 1e6:.2f} Mo")
    for stat in tracemalloc.take_snapshot().statistics("lineno")[:5]:
        print(stat)
    tracemalloc.stop()


def chronometre(tours, repetitions):
    """Temps total moyen (le plus simple des indicateurs)."""
    durees = []
    for _ in range(repetitions):
        debut = time.perf_counter()
        simuler(tours)
        durees.append(time.perf_counter() - debut)
    print(
        f"{tours} tours x {repetitions} : min {min(durees):.3f} s, "
        f"moyenne {sum(durees) / len(durees):.3f} s"
    )


def main(argv=None):
    parseur = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parseur.add_argument(
        "mode", choices=["cprofile", "lignes", "memoire", "temps"]
    )
    parseur.add_argument("--tours", type=int, default=60)
    parseur.add_argument("--top", type=int, default=12)
    parseur.add_argument("--repetitions", type=int, default=5)
    parseur.add_argument("--sortie", default="profil.prof")
    args = parseur.parse_args(argv)
    if args.mode == "cprofile":
        profil_cprofile(args.tours, args.sortie, args.top)
    elif args.mode == "lignes":
        profil_lignes(args.tours, args.top)
    elif args.mode == "memoire":
        profil_memoire(args.tours)
    else:
        chronometre(args.tours, args.repetitions)
    return 0


if __name__ == "__main__":
    sys.exit(main())
