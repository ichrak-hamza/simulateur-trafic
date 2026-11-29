"""Modèle d'une route (tronçon orienté entre deux intersections)."""

from simulateur_trafic.exceptions import TypeInvalideError, ValeurInvalideError
from simulateur_trafic.models.validation import (
    valider_entier,
    valider_reel_positif,
    valider_texte,
)
from simulateur_trafic.models.vehicule import Vehicule

ECART_MIN = 0.005  # km (5 m) entre deux véhicules qui se suivent


class Route:
    """Tronçon routier orienté, avec capacité et fluidité dépendant de
    l'occupation.

    Responsabilités : stocker les véhicules présents, calculer le taux
    d'occupation et le facteur de fluidité, indiquer si l'entrée est libre, et
    faire avancer les véhicules de la tête vers la queue sans dépassement
    (écart minimal :data:`ECART_MIN`).

    Attributes:
        nom (str): identifiant de la route.
        longueur (float): longueur en km.
        limite_vitesse (float): limite en km/h.
        origine (str): nom de l'intersection de départ.
        destination (str): nom de l'intersection d'arrivée.
        capacite (int): nombre maximal de véhicules (par défaut un véhicule
            tous les 7 m).
        vehicules (list[Vehicule]): véhicules présents sur la route.

    Example:
        >>> route = Route("R1", longueur=1.0, limite_vitesse=50,
        ...               origine="A", destination="B", capacite=10)
        >>> route
        Route(R1: A->B, 0 veh.)
        >>> route.taux_occupation()
        0.0
        >>> route.est_pleine()
        False
    """

    def __init__(
        self,
        nom,
        longueur,
        limite_vitesse,
        origine,
        destination,
        capacite=None,
    ):
        """Crée une route vide.

        Args:
            nom (str): identifiant non vide.
            longueur (float): longueur en km, finie et strictement positive.
            limite_vitesse (float): limite en km/h, finie et strictement
                positive.
            origine (str): intersection de départ.
            destination (str): intersection d'arrivée, différente de
                ``origine``.
            capacite (int | None): capacité maximale (entier >= 1). ``None`` :
                un véhicule tous les 7 m, avec un minimum de 1.

        Raises:
            TypeInvalideError: si un paramètre a un type incorrect
                (``capacite`` non entière, nom non texte...).
            ValeurInvalideError: si un texte est vide, si ``longueur``,
                ``limite_vitesse`` ou ``capacite`` ne sont pas strictement
                positives, ou si ``origine == destination``.
        """
        self.nom = valider_texte(nom, "nom")
        self.longueur = valider_reel_positif(longueur, "longueur")
        self.limite_vitesse = valider_reel_positif(
            limite_vitesse, "limite_vitesse"
        )
        self.origine = valider_texte(origine, "origine")
        self.destination = valider_texte(destination, "destination")
        if self.origine == self.destination:
            raise ValeurInvalideError(
                f"Route {nom} : origine et destination identiques ({origine})"
            )
        if capacite is None:
            capacite = max(1, int(longueur * 1000 / 7))
        self.capacite = valider_entier(capacite, "capacite", minimum=1)
        self.vehicules = []

    # --- état ---
    def taux_occupation(self):
        """Retourne le rapport nombre de véhicules / capacité (peut dépasser 1
        en cas de surcharge).

        Returns:
            float: taux d'occupation (1.0 = route pleine).

        Example:
            >>> route = Route("R1", 1.0, 50, "A", "B", capacite=4)
            >>> route.ajouter_vehicule(Vehicule("V1"))
            >>> route.taux_occupation()
            0.25
        """
        return len(self.vehicules) / self.capacite

    def est_pleine(self):
        """Indique si la capacité est atteinte.

        Returns:
            bool: ``True`` si le nombre de véhicules est >= à la capacité.
        """
        return len(self.vehicules) >= self.capacite

    def entree_libre(self):
        """Indique si un véhicule peut être déposé en position 0.

        Returns:
            bool: ``True`` si la route n'est pas pleine et si aucun véhicule
            n'est à moins de :data:`ECART_MIN` du départ.
        """
        return not self.est_pleine() and all(
            v.position >= ECART_MIN for v in self.vehicules
        )

    def facteur_fluidite(self):
        """Calcule le coefficient de ralentissement dû à la congestion.

        Returns:
            float: 1.0 jusqu'à 30 % d'occupation, puis décroissance linéaire
            jusqu'à 0.2 à 100 % (plafonné à 0.2 au-delà).
        """
        occ = min(1.0, self.taux_occupation())
        if occ <= 0.3:
            return 1.0
        return 1.0 - 0.8 * (occ - 0.3) / 0.7

    def temps_parcours_libre(self):
        """Calcule le temps de traversée à la limite de vitesse, sans
        congestion.

        Returns:
            float: durée en heures.

        Example:
            >>> route = Route("R1", 1.0, 50, "A", "B")  # 1 km à 50 km/h
            >>> route.temps_parcours_libre()
            0.02
        """
        return self.longueur / self.limite_vitesse

    # --- véhicules ---
    def ajouter_vehicule(self, vehicule):
        """Place un véhicule au début de la route, à l'arrêt.

        Si le véhicule se trouvait sur une autre route, il en est retiré.
        Ajouter deux fois le même véhicule ne le duplique pas. La capacité
        n'est volontairement pas contrôlée ici : c'est au réseau de décider
        (voir ``ReseauRoutier.PATIENCE_S``).

        Args:
            vehicule (Vehicule): véhicule à ajouter.

        Raises:
            TypeInvalideError: si ``vehicule`` n'est pas un :class:`Vehicule`.

        Example:
            >>> route = Route("R1", 1.0, 50, "A", "B")
            >>> v = Vehicule("V1")
            >>> route.ajouter_vehicule(v)
            >>> v.route is route and v.vitesse == 0.0
            True
        """
        if not isinstance(vehicule, Vehicule):
            raise TypeInvalideError(
                "vehicule doit être un Vehicule (reçu : "
                f"{type(vehicule).__name__})"
            )
        ancienne = vehicule.route
        if ancienne is not None and ancienne is not self:
            ancienne.retirer_vehicule(vehicule)
        vehicule.route = self
        vehicule.position = 0.0
        vehicule.vitesse = 0.0  # il n'a pas encore roulé sur cette route
        if vehicule not in self.vehicules:
            self.vehicules.append(vehicule)

    def retirer_vehicule(self, vehicule):
        """Retire un véhicule de la route ; sans effet s'il n'y est pas.

        Args:
            vehicule (Vehicule): véhicule à retirer.
        """
        if vehicule in self.vehicules:
            self.vehicules.remove(vehicule)

    def mettre_a_jour_vehicules(self, delta_t):
        """Fait avancer les véhicules de la tête vers la queue (pas de
        dépassement).

        Chaque véhicule est limité à ``ECART_MIN`` derrière celui qui le
        précède.

        Args:
            delta_t (float): durée du pas en secondes, strictement positive.

        Returns:
            list[Vehicule]: véhicules arrivés en bout de route (le réseau gère
            la suite). Seul le véhicule de tête peut y figurer.

        Raises:
            TypeInvalideError: si ``delta_t`` n'est pas un nombre.
            ValeurInvalideError: si ``delta_t`` n'est pas fini et strictement
                positif.
        """
        valider_reel_positif(delta_t, "delta_t")
        self.vehicules.sort(key=lambda v: v.position, reverse=True)
        arrives = []
        devant = None
        for v in self.vehicules:
            if devant is None:
                limite = self.longueur
            else:
                limite = max(v.position, devant.position - ECART_MIN)
            en_bout = v.avancer(delta_t, limite)
            if devant is None and en_bout:
                arrives.append(v)
            devant = v
        return arrives

    def __repr__(self):
        return (
            f"Route({self.nom}: {self.origine}->{self.destination}, "
            f"{len(self.vehicules)} veh.)"
        )
