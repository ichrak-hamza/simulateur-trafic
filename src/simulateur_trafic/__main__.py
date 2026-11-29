"""Point d'entrée en ligne de commande du simulateur.

Usage::

    python -m simulateur_trafic                       # config par défaut
    simulateur-trafic data/config_reseau.json --tours 60 --sortie resultats

Les résultats (``historique.csv``, ``resume.json``, ``graphiques.png`` et
``etats/``) sont écrits dans le dossier de sortie.
"""

import argparse
import sys
from pathlib import Path

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.exceptions import SimulateurError
from simulateur_trafic.out import affichage, export


def construire_parseur():
    """Construit l'analyseur d'arguments de la ligne de commande.

    Returns:
        argparse.ArgumentParser: analyseur configuré.

    Example:
        >>> construire_parseur().parse_args([]).tours
        60
    """
    parseur = argparse.ArgumentParser(
        prog="simulateur-trafic", description="Simulateur de trafic routier."
    )
    parseur.add_argument(
        "config",
        nargs="?",
        default="data/config_reseau.json",
        help="fichier JSON de configuration du réseau",
    )
    parseur.add_argument(
        "--tours",
        type=int,
        default=60,
        help="nombre de tours simulés (défaut : 60)",
    )
    parseur.add_argument(
        "--delta-t",
        type=float,
        default=60,
        help="durée d'un tour en secondes (défaut : 60)",
    )
    parseur.add_argument(
        "--intervalle",
        type=int,
        default=20,
        help="affiche/exporte l'état tous les N tours (défaut : 20)",
    )
    parseur.add_argument(
        "--sortie",
        default="resultats",
        help="dossier des résultats (défaut : resultats)",
    )
    return parseur


def main(argv=None):
    """Lance la simulation puis affiche le rapport et exporte les résultats.

    Une erreur du simulateur (configuration invalide, fichier introuvable...)
    n'est pas affichée sous forme de trace d'appels : le message est écrit sur
    la sortie d'erreur et le code de sortie vaut 2.

    Args:
        argv (list[str] | None): arguments de la ligne de commande
            (``sys.argv[1:]`` si ``None``).

    Returns:
        int: 0 si tout s'est bien passé, 2 en cas d'erreur du simulateur.

    Example:
        >>> main(["fichier_inexistant.json"])
        2
    """
    args = construire_parseur().parse_args(argv)
    sortie = Path(args.sortie)
    try:
        simu = Simulateur(fichier_config=args.config)
        analyseur = simu.lancer_simulation(
            n_tours=args.tours,
            delta_t=args.delta_t,
            intervalle_affichage=args.intervalle,
            dossier_export=str(sortie / "etats"),
        )
    except SimulateurError as erreur:
        print(f"Erreur : {erreur}", file=sys.stderr)
        return 2
    affichage.afficher_rapport(analyseur)
    export.export_csv(analyseur, str(sortie / "historique.csv"))
    export.export_json(analyseur, str(sortie / "resume.json"))
    affichage.tracer_graphiques(analyseur, str(sortie / "graphiques.png"))
    print(
        f"\nRésultats écrits dans {sortie}/ "
        "(historique.csv, resume.json, graphiques.png, etats/)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
