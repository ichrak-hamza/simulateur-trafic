"""Calcul des statistiques : vitesses moyennes, congestion, temps de
parcours."""

from numbers import Real

from simulateur_trafic.exceptions import TypeInvalideError, ValeurInvalideError


def _verifier_seuil(valeur, nom):
    """Vérifie qu'un seuil est un nombre dans l'intervalle ]0, 1].

    Args:
        valeur: seuil à contrôler.
        nom (str): nom du paramètre pour le message d'erreur.

    Raises:
        TypeInvalideError: si ``valeur`` n'est pas un nombre.
        ValeurInvalideError: si ``valeur`` n'est pas dans ]0, 1].
    """
    if isinstance(valeur, bool) or not isinstance(valeur, Real):
        raise TypeInvalideError(
            f"{nom} doit être un nombre (reçu : {type(valeur).__name__})"
        )
    if not 0 < valeur <= 1:
        raise ValeurInvalideError(
            f"{nom} doit être dans ]0, 1] (reçu : {valeur})"
        )


class Analyseur:
    """Collecte l'historique de la simulation et en calcule les indicateurs.

    Responsabilités : enregistrer un instantané par route et par tour, puis
    fournir les vitesses moyennes, les zones de congestion, les temps de
    parcours et un résumé global.

    Attributes:
        historique (list[dict]): un enregistrement par route et par tour.
        vehicules_arrives (list[Vehicule]): véhicules arrivés (synchronisé avec
            le réseau).

    Example:
        >>> from simulateur_trafic.models.reseau import ReseauRoutier
        >>> from simulateur_trafic.models.route import Route
        >>> from simulateur_trafic.models.vehicule import Vehicule
        >>> reseau = ReseauRoutier()
        >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        >>> reseau.injecter_vehicule(Vehicule("V1", 50, "B"), "R1")
        True
        >>> analyseur = Analyseur()
        >>> reseau.mettre_a_jour(60)
        >>> analyseur.enregistrer(1, 60, reseau)
        >>> analyseur.vitesse_moyenne_globale()
        50.0
        >>> analyseur.zones_congestion()
        []
    """

    def __init__(self):
        """Crée un analyseur vide."""
        self.historique = []
        self.vehicules_arrives = []

    def enregistrer(self, tour, temps_s, reseau):
        """Ajoute à l'historique un enregistrement par route pour le tour qui
        vient d'être simulé.

        Chaque enregistrement contient : ``tour``, ``temps_s``, ``route``,
        ``limite_vitesse``, ``vitesse_libre`` (vitesse sans congestion :
        désirée plafonnée par la limite), ``nb_vehicules``, ``vitesse_moyenne``
        et ``taux_occupation``. Les routes vides ont des vitesses à 0.

        Args:
            tour (int): numéro du tour.
            temps_s (float): temps simulé écoulé en secondes.
            reseau (ReseauRoutier): réseau à observer.

        Raises:
            TypeInvalideError: si ``reseau`` n'est pas un réseau routier.
        """
        if not hasattr(reseau, "routes") or not hasattr(
            reseau, "vehicules_arrives"
        ):
            raise TypeInvalideError(
                "reseau doit être un ReseauRoutier (reçu : "
                f"{type(reseau).__name__})"
            )
        for route in reseau.routes.values():
            vitesses = [v.vitesse for v in route.vehicules]
            libres = [
                min(v.vitesse_desiree, route.limite_vitesse)
                for v in route.vehicules
            ]
            self.historique.append(
                {
                    "tour": tour,
                    "temps_s": temps_s,
                    "route": route.nom,
                    "limite_vitesse": route.limite_vitesse,
                    "vitesse_libre": sum(libres) / len(libres)
                    if libres
                    else 0.0,
                    "nb_vehicules": len(vitesses),
                    "vitesse_moyenne": sum(vitesses) / len(vitesses)
                    if vitesses
                    else 0.0,
                    "taux_occupation": route.taux_occupation(),
                }
            )
        self.vehicules_arrives = reseau.vehicules_arrives

    def vitesses_moyennes(self):
        """Calcule la vitesse moyenne par route, sur les pas où elle contenait
        des véhicules.

        Returns:
            dict[str, float]: vitesse moyenne (km/h) par nom de route ; les
            routes qui n'ont jamais eu de véhicule sont absentes.
        """
        somme, nb = {}, {}
        for e in self.historique:
            if e["nb_vehicules"]:
                somme[e["route"]] = (
                    somme.get(e["route"], 0.0) + e["vitesse_moyenne"]
                )
                nb[e["route"]] = nb.get(e["route"], 0) + 1
        return {r: somme[r] / nb[r] for r in somme}

    def vitesse_moyenne_globale(self):
        """Calcule la vitesse moyenne sur tous les enregistrements non vides.

        Returns:
            float: vitesse en km/h, ou 0.0 si aucun véhicule n'a circulé.
        """
        vit = [
            e["vitesse_moyenne"] for e in self.historique if e["nb_vehicules"]
        ]
        return sum(vit) / len(vit) if vit else 0.0

    def zones_congestion(self, seuil_occupation=0.7, seuil_vitesse=0.5):
        """Identifie les routes congestionnées.

        Une route est congestionnée à un tour si son occupation est >=
        ``seuil_occupation`` ou si sa vitesse moyenne est < ``seuil_vitesse`` x
        sa vitesse libre. La vitesse libre évite de confondre un conducteur
        lent avec un embouteillage.

        Args:
            seuil_occupation (float): seuil d'occupation, dans ]0, 1].
            seuil_vitesse (float): fraction de la vitesse libre, dans ]0, 1].

        Returns:
            list[dict]: pour chaque route, ``{route, tours_congestionnes,
            occupation_max}``, triée de la plus touchée à la moins touchée.

        Raises:
            TypeInvalideError: si un seuil n'est pas un nombre.
            ValeurInvalideError: si un seuil n'est pas dans ]0, 1].
        """
        _verifier_seuil(seuil_occupation, "seuil_occupation")
        _verifier_seuil(seuil_vitesse, "seuil_vitesse")
        zones = {}
        for e in self.historique:
            if e["nb_vehicules"] == 0:
                continue
            lent = e["vitesse_moyenne"] < seuil_vitesse * e["vitesse_libre"]
            if e["taux_occupation"] >= seuil_occupation or lent:
                z = zones.setdefault(
                    e["route"],
                    {
                        "route": e["route"],
                        "tours_congestionnes": 0,
                        "occupation_max": 0.0,
                    },
                )
                z["tours_congestionnes"] += 1
                z["occupation_max"] = max(
                    z["occupation_max"], e["taux_occupation"]
                )
        return sorted(
            zones.values(),
            key=lambda z: z["tours_congestionnes"],
            reverse=True,
        )

    def temps_parcours(self):
        """Donne le temps de parcours de chaque véhicule arrivé.

        Returns:
            dict[str, float]: secondes écoulées depuis l'injection, par
            identifiant.
        """
        return {v.identifiant: v.temps_ecoule for v in self.vehicules_arrives}

    def temps_parcours_moyen(self):
        """Calcule le temps de parcours moyen des véhicules arrivés.

        Returns:
            float: secondes, ou 0.0 si aucun véhicule n'est arrivé.
        """
        t = list(self.temps_parcours().values())
        return sum(t) / len(t) if t else 0.0

    def resume(self):
        """Synthétise les indicateurs principaux (sérialisable en JSON).

        Returns:
            dict: ``vehicules_arrives``, ``vitesse_moyenne_globale_kmh``,
            ``temps_parcours_moyen_s``, ``vitesses_moyennes_par_route`` et
            ``zones_congestion``.
        """
        return {
            "vehicules_arrives": len(self.vehicules_arrives),
            "vitesse_moyenne_globale_kmh": round(
                self.vitesse_moyenne_globale(), 2
            ),
            "temps_parcours_moyen_s": round(self.temps_parcours_moyen(), 1),
            "vitesses_moyennes_par_route": {
                r: round(v, 2) for r, v in self.vitesses_moyennes().items()
            },
            "zones_congestion": self.zones_congestion(),
        }
