"""Export des résultats en CSV / JSON."""

import csv
import json
import os

from simulateur_trafic.exceptions import TypeInvalideError, ValeurInvalideError

# Colonnes de l'historique, dans l'ordre d'écriture (identiques aux clés de
# Analyseur.enregistrer).
CHAMPS_HISTORIQUE = [
    "tour",
    "temps_s",
    "route",
    "limite_vitesse",
    "vitesse_libre",
    "nb_vehicules",
    "vitesse_moyenne",
    "taux_occupation",
]


def _preparer(chemin):
    """Valide le chemin de sortie et crée les dossiers manquants.

    Args:
        chemin (str): chemin du fichier à écrire.

    Raises:
        TypeInvalideError: si ``chemin`` n'est pas une chaîne.
        ValeurInvalideError: si ``chemin`` est vide.
    """
    if not isinstance(chemin, str):
        raise TypeInvalideError(
            f"chemin doit être une chaîne (reçu : {type(chemin).__name__})"
        )
    if not chemin.strip():
        raise ValeurInvalideError("chemin ne doit pas être vide")
    dossier = os.path.dirname(chemin)
    if dossier:
        os.makedirs(dossier, exist_ok=True)


def export_csv(analyseur, chemin="resultats/historique.csv"):
    """Exporte l'historique complet : une ligne par route et par tour.

    Le fichier est toujours créé : si l'historique est vide, il ne contient que
    l'en-tête.

    Args:
        analyseur (Analyseur): analyseur dont l'historique est exporté.
        chemin (str): fichier de sortie (dossiers créés au besoin, fichier
            existant écrasé).

    Returns:
        str: chemin du fichier écrit.

    Raises:
        TypeInvalideError: si ``chemin`` n'est pas une chaîne.
        ValeurInvalideError: si ``chemin`` est vide.
    """
    _preparer(chemin)
    champs = (
        list(analyseur.historique[0].keys())
        if analyseur.historique
        else CHAMPS_HISTORIQUE
    )
    with open(chemin, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=champs)
        w.writeheader()
        w.writerows(analyseur.historique)
    return chemin


def export_json(analyseur, chemin="resultats/resume.json"):
    """Exporte le résumé : vitesses moyennes, congestion, temps de parcours par
    véhicule.

    Args:
        analyseur (Analyseur): analyseur à résumer.
        chemin (str): fichier de sortie (dossiers créés au besoin).

    Returns:
        str: chemin du fichier écrit.

    Raises:
        TypeInvalideError: si ``chemin`` n'est pas une chaîne.
        ValeurInvalideError: si ``chemin`` est vide.
    """
    _preparer(chemin)
    donnees = analyseur.resume()
    donnees["temps_parcours_s"] = analyseur.temps_parcours()
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f, indent=2, ensure_ascii=False)
    return chemin


def export_etat(reseau, tour, chemin):
    """Exporte un instantané du réseau (état intermédiaire) à un tour donné.

    Args:
        reseau (ReseauRoutier): réseau à photographier.
        tour (int): numéro du tour, écrit dans le fichier.
        chemin (str): fichier de sortie (dossiers créés au besoin).

    Returns:
        str: chemin du fichier écrit.

    Raises:
        TypeInvalideError: si ``chemin`` n'est pas une chaîne.
        ValeurInvalideError: si ``chemin`` est vide.
    """
    _preparer(chemin)
    etat = {
        "tour": tour,
        "en_circulation": reseau.nombre_vehicules(),
        "arrives": len(reseau.vehicules_arrives),
        "routes": {
            r.nom: {
                "vehicules": [
                    {
                        "id": v.identifiant,
                        "position_km": round(v.position, 3),
                        "vitesse_kmh": round(v.vitesse, 1),
                    }
                    for v in r.vehicules
                ],
                "occupation": round(r.taux_occupation(), 3),
            }
            for r in reseau.routes.values()
        },
    }
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(etat, f, indent=2, ensure_ascii=False)
    return chemin
