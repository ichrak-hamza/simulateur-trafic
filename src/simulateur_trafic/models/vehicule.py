"""Modèle d'un véhicule.

Unités utilisées dans tout le package : position et distances en km, vitesses
en km/h, durées (``delta_t``, temps écoulé, temps d'attente) en secondes.
"""

from simulateur_trafic.exceptions import EtatInvalideError, TypeInvalideError
from simulateur_trafic.models.validation import (
    valider_reel_positif,
    valider_texte,
)


class Vehicule:
    """Véhicule circulant sur le réseau routier.

    Responsabilités : mémoriser son état (route, position, vitesse,
    statistiques de trajet), calculer sa vitesse cible selon la limite et la
    congestion de la route, et avancer sans dépasser une position limite. Les
    décisions de réseau (intersections, itinéraire, arrivée) sont prises par
    :class:`simulateur_trafic.models.reseau.ReseauRoutier`.

    Attributes:
        identifiant (str): identifiant unique du véhicule.
        vitesse_desiree (float): vitesse souhaitée par le conducteur (km/h).
        destination (str | None): nom de l'intersection visée.
        route (Route | None): route actuelle.
        position (float): position depuis le début de la route (km).
        vitesse (float): vitesse effective au dernier pas (km/h).
        itineraire (list): routes restantes à emprunter après la route
            actuelle.
        distance_parcourue (float): distance cumulée (km).
        temps_ecoule (float): temps écoulé depuis l'injection (s).
        temps_attente (float): temps cumulé passé bloqué en bout de route (s).
        attente_courante (float): temps passé bloqué à l'intersection actuelle
            (s).
        arrive (bool): ``True`` une fois la destination atteinte.

    Example:
        >>> from simulateur_trafic.models.route import Route
        >>> route = Route("R1", 1.0, 50, "A", "B")
        >>> v = Vehicule("V1", vitesse_desiree=36, destination="B")
        >>> route.ajouter_vehicule(v)
        >>> v.avancer(60)  # 36 km/h pendant 60 s = 0,6 km
        False
        >>> round(v.position, 2)
        0.6
        >>> v
        Vehicule(V1, route=R1, pos=0.60 km)
    """

    def __init__(
        self, identifiant, vitesse_desiree=50.0, destination=None, route=None
    ):
        """Crée un véhicule immobile, au début de ``route`` (éventuellement
        aucune).

        Args:
            identifiant (str): identifiant non vide.
            vitesse_desiree (float): vitesse souhaitée en km/h, finie et
                strictement positive.
            destination (str | None): nom de l'intersection de destination.
            route (Route | None): route sur laquelle se trouve le véhicule. Ce
                paramètre n'enregistre pas le véhicule dans la route ; utiliser
                :meth:`Route.ajouter_vehicule` ou
                :meth:`ReseauRoutier.injecter_vehicule`.

        Raises:
            TypeInvalideError: si ``identifiant`` n'est pas une chaîne ou
                ``vitesse_desiree`` pas un nombre.
            ValeurInvalideError: si ``identifiant`` est vide ou
                ``vitesse_desiree`` n'est pas strictement positive et finie.
        """
        self.identifiant = valider_texte(identifiant, "identifiant")
        self.vitesse_desiree = valider_reel_positif(
            vitesse_desiree, "vitesse_desiree"
        )
        self.destination = destination
        self.route = route
        self.position = 0.0
        self.vitesse = 0.0
        self.itineraire = []
        self.distance_parcourue = 0.0
        self.temps_ecoule = 0.0
        self.temps_attente = 0.0
        self.attente_courante = 0.0
        self.arrive = False

    def vitesse_cible(self):
        """Calcule la vitesse visée : désirée, plafonnée par la limite,
        ralentie par la congestion.

        Returns:
            float: vitesse cible en km/h, comprise entre 20 % et 100 % du
                plafond.

        Raises:
            EtatInvalideError: si le véhicule n'est sur aucune route.

        Example:
            >>> from simulateur_trafic.models.route import Route
            >>> route = Route("R1", 1.0, 50, origine="A", destination="B")
            >>> v = Vehicule("V1", vitesse_desiree=80)
            >>> route.ajouter_vehicule(v)
            >>> v.vitesse_cible()  # plafonnée par la limite de la route
            50.0
        """
        if self.route is None:
            raise EtatInvalideError(
                f"Le véhicule {self.identifiant} n'est sur aucune route"
            )
        plafond = min(self.vitesse_desiree, self.route.limite_vitesse)
        return plafond * self.route.facteur_fluidite()

    def avancer(self, delta_t, limite_position=None):
        """Avance de ``delta_t`` secondes à la vitesse cible, sans dépasser
        ``limite_position``.

        Le véhicule ne recule jamais : si ``limite_position`` est inférieure à
        la position actuelle, il reste sur place.

        Args:
            delta_t (float): durée du pas en secondes, strictement positive.
            limite_position (float | None): position maximale autorisée (km),
                par exemple derrière le véhicule précédent. Par défaut, la fin
                de la route.

        Returns:
            bool: ``True`` si le véhicule est en bout de route après le
                déplacement.

        Raises:
            TypeInvalideError: si ``delta_t`` n'est pas un nombre.
            ValeurInvalideError: si ``delta_t`` n'est pas fini et strictement
                positif.
            EtatInvalideError: si le véhicule n'est sur aucune route.

        Example:
            >>> from simulateur_trafic.models.route import Route
            >>> route = Route("R1", 0.1, 50, "A", "B")
            >>> v = Vehicule("V1", 50)
            >>> route.ajouter_vehicule(v)
            >>> v.avancer(600)  # arrive en bout de route
            True
            >>> try:
            ...     v.avancer(0)
            ... except ValueError as erreur:
            ...     print(type(erreur).__name__)
            ValeurInvalideError
        """
        valider_reel_positif(delta_t, "delta_t")
        if self.route is None:
            raise EtatInvalideError(
                f"Le véhicule {self.identifiant} n'est sur aucune route"
            )
        limite = (
            self.route.longueur if limite_position is None else limite_position
        )
        limite = max(limite, self.position)  # jamais de marche arrière
        distance = self.vitesse_cible() * delta_t / 3600.0
        nouvelle = min(self.position + distance, limite)
        reel = nouvelle - self.position
        self.position = nouvelle
        self.vitesse = reel * 3600.0 / delta_t
        self.distance_parcourue += reel
        self.temps_ecoule += delta_t
        return self.position >= self.route.longueur - 1e-9

    def changer_de_route(self, nouvelle_route):
        """Quitte la route actuelle et entre au début de ``nouvelle_route``
        (vitesse remise à 0).

        Args:
            nouvelle_route (Route): route d'arrivée.

        Raises:
            TypeInvalideError: si ``nouvelle_route`` n'est pas une route.
        """
        if not hasattr(nouvelle_route, "ajouter_vehicule"):
            raise TypeInvalideError(
                "nouvelle_route doit être une Route (reçu : "
                f"{type(nouvelle_route).__name__})"
            )
        nouvelle_route.ajouter_vehicule(
            self
        )  # retire aussi le véhicule de l'ancienne route

    def __repr__(self):
        nom = self.route.nom if self.route else None
        return (
            f"Vehicule({self.identifiant}, route={nom}, "
            f"pos={self.position:.2f} km)"
        )
