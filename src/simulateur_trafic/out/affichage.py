"""Affichage console et graphiques (matplotlib)."""

import os


def afficher_etat(tour, temps_s, reseau):
    """Affiche l'état du réseau : totaux, puis occupation et vitesse des routes
    non vides.

    Args:
        tour (int): numéro du tour affiché.
        temps_s (float): temps simulé écoulé en secondes.
        reseau (ReseauRoutier): réseau à afficher.
    """
    print(
        f"--- Tour {tour} (t = {temps_s / 60:.0f} min) : "
        f"{reseau.nombre_vehicules()} en circulation, "
        f"{len(reseau.vehicules_arrives)} arrivés ---"
    )
    for route in reseau.routes.values():
        if route.vehicules:
            vit = sum(v.vitesse for v in route.vehicules) / len(
                route.vehicules
            )
            print(
                f"  {route.nom:<4} "
                f"{len(route.vehicules):>3}/{route.capacite:<3} veh. "
                f"| occupation {route.taux_occupation():5.0%} | vitesse moy. "
                f"{vit:5.1f} km/h"
            )


def afficher_rapport(analyseur):
    """Affiche le rapport final : arrivées, vitesses, temps de parcours et
    zones de congestion.

    Args:
        analyseur (Analyseur): analyseur dont le résumé est affiché.
    """
    r = analyseur.resume()
    print("\n===== RAPPORT DE SIMULATION =====")
    print(f"Véhicules arrivés        : {r['vehicules_arrives']}")
    print(
        f"Vitesse moyenne globale  : {r['vitesse_moyenne_globale_kmh']} km/h"
    )
    print(
        f"Temps de parcours moyen  : {r['temps_parcours_moyen_s'] / 60:.1f} "
        "min"
    )
    print("Vitesse moyenne par route :")
    for route, v in r["vitesses_moyennes_par_route"].items():
        print(f"  {route:<4} {v:6.1f} km/h")
    zones = r["zones_congestion"]
    if zones:
        print("Zones de congestion :")
        for z in zones:
            print(
                f"  {z['route']:<4} {z['tours_congestionnes']} tours "
                "congestionnés "
                f"(occupation max {z['occupation_max']:.0%})"
            )
    else:
        print("Aucune zone de congestion détectée.")


def tracer_graphiques(
    analyseur, chemin="resultats/graphiques.png", afficher=False
):
    """Trace trois graphiques : occupation dans le temps, vitesse par route,
    temps de parcours.

    Args:
        analyseur (Analyseur): source des données (un historique vide donne des
            axes vides).
        chemin (str): fichier image de sortie (dossiers créés au besoin).
        afficher (bool): si ``True``, ouvre aussi la fenêtre matplotlib.

    Returns:
        str: chemin de l'image écrite.
    """
    import matplotlib

    if not afficher:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    routes = sorted({e["route"] for e in analyseur.historique})
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))

    for nom in routes:
        pts = [
            (e["temps_s"] / 60, e["taux_occupation"] * 100)
            for e in analyseur.historique
            if e["route"] == nom
        ]
        axes[0].plot(*zip(*pts), label=nom)
    axes[0].set(
        title="Occupation des routes",
        xlabel="Temps (min)",
        ylabel="Occupation (%)",
    )
    if routes:
        axes[0].legend(fontsize=7, ncol=2)

    vit = analyseur.vitesses_moyennes()
    axes[1].bar(list(vit.keys()), list(vit.values()))
    axes[1].set(title="Vitesse moyenne par route", ylabel="km/h")
    axes[1].tick_params(axis="x", rotation=45)

    temps = [t / 60 for t in analyseur.temps_parcours().values()]
    if temps:
        axes[2].hist(temps, bins=10)
    axes[2].set(
        title="Temps de parcours", xlabel="Minutes", ylabel="Nb véhicules"
    )

    fig.tight_layout()
    dossier = os.path.dirname(chemin)
    if dossier:
        os.makedirs(dossier, exist_ok=True)
    fig.savefig(chemin, dpi=130)
    if afficher:
        plt.show()
    plt.close(fig)
    return chemin
