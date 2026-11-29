"""Réseau routier : routes, intersections et logique globale du trafic."""

import heapq

from simulateur_trafic.exceptions import (
    ConfigurationInvalideError,
    ElementDejaExistantError,
    ElementInconnuError,
    TypeInvalideError,
)
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.traffic_lights import TrafficLight
from simulateur_trafic.models.validation import (
    valider_entier,
    valider_reel_positif,
    valider_texte,
)


class Intersection:
    """Nœud du réseau reliant des routes entrantes et sortantes.

    Responsabilités : limiter le débit, c'est-à-dire le nombre de véhicules
    autorisés à la traverser pendant un pas de simulation, et, si un feu de
    circulation lui est associé, n'autoriser le passage que lorsque ce feu est
    vert.

    Attributes:
        nom (str): identifiant de l'intersection.
        capacite_passage (int): nombre de véhicules autorisés à passer par pas.
        routes_entrantes (list[Route]): routes qui arrivent à l'intersection.
        routes_sortantes (list[Route]): routes qui en partent.
        passages (int): véhicules déjà passés pendant le pas courant.
        feu (TrafficLight | None): feu de circulation de l'intersection
            (``None`` : pas de feu, le passage n'est limité que par le débit).

    Example:
        >>> carrefour = Intersection("A", capacite_passage=2)
        >>> carrefour.peut_laisser_passer()
        True
        >>> carrefour.enregistrer_passage()
        >>> carrefour.enregistrer_passage()
        >>> carrefour.peut_laisser_passer()  # débit du pas atteint
        False
        >>> carrefour.nouveau_tour()
        >>> carrefour.peut_laisser_passer()
        True
    """

    def __init__(self, nom, capacite_passage=3):
        """Crée une intersection sans route.

        Args:
            nom (str): identifiant non vide.
            capacite_passage (int): débit par pas, entier >= 1 (0 bloquerait
                définitivement tous les véhicules).

        Raises:
            TypeInvalideError: si ``nom`` n'est pas du texte ou
                ``capacite_passage`` pas un entier.
            ValeurInvalideError: si ``nom`` est vide ou ``capacite_passage`` <
                1.
        """
        self.nom = valider_texte(nom, "nom")
        self.capacite_passage = valider_entier(
            capacite_passage, "capacite_passage", minimum=1
        )
        self.routes_entrantes = []
        self.routes_sortantes = []
        self.passages = 0
        self.feu = None

    def associer_feu(self, feu):
        """Associe un feu de circulation à l'intersection.

        Args:
            feu (TrafficLight): feu qui contrôle le passage.

        Raises:
            TypeInvalideError: si ``feu`` n'est pas un :class:`TrafficLight`.

        Example:
            >>> carrefour = Intersection("A")
            >>> carrefour.associer_feu(TrafficLight("F1"))
            >>> carrefour.peut_laisser_passer()  # le feu démarre au rouge
            False
        """
        if not isinstance(feu, TrafficLight):
            raise TypeInvalideError(
                f"feu doit être un TrafficLight (reçu : {type(feu).__name__})"
            )
        self.feu = feu

    def mettre_a_jour_feu(self, delta_t):
        """Fait avancer le feu de ``delta_t`` secondes (sans effet s'il n'y a
        pas de feu).

        Args:
            delta_t (float): durée du pas en secondes.
        """
        if self.feu is not None:
            self.feu.update(delta_t)

    def feu_autorise(self):
        """Indique si le feu autorise le passage.

        Returns:
            bool: ``True`` s'il n'y a pas de feu ou si le feu est vert.
        """
        return self.feu is None or self.feu.can_pass()

    def nouveau_tour(self):
        """Remet à zéro le compteur de passages au début d'un pas de
        simulation."""
        self.passages = 0

    def peut_laisser_passer(self):
        """Indique si un véhicule supplémentaire peut passer : le feu (s'il y
        en a un) est vert et le débit du pas courant n'est pas atteint.

        Returns:
            bool: ``True`` si un véhicule supplémentaire peut passer.
        """
        return self.feu_autorise() and self.passages < self.capacite_passage

    def enregistrer_passage(self):
        """Comptabilise le passage d'un véhicule pendant le pas courant."""
        self.passages += 1


class ReseauRoutier:
    """Ensemble de routes et d'intersections, avec les règles de circulation.

    Responsabilités : construire le graphe, calculer les itinéraires
    (Dijkstra), injecter les véhicules, faire avancer le trafic pas à pas,
    gérer les passages aux intersections et l'arrivée des véhicules.

    Attributes:
        routes (dict[str, Route]): routes indexées par nom.
        intersections (dict[str, Intersection]): intersections indexées par
            nom.
        vehicules_actifs (list[Vehicule]): véhicules en circulation.
        vehicules_arrives (list[Vehicule]): véhicules ayant atteint leur
            destination.
        insertions_forcees (int): nombre de fois où la règle de patience a fait
            entrer un véhicule sur une route saturée (la capacité est alors
            dépassée).

    Example:
        >>> from simulateur_trafic.models.vehicule import Vehicule
        >>> reseau = ReseauRoutier()
        >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        >>> reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C"))
        >>> v = Vehicule("V1", vitesse_desiree=60, destination="C")
        >>> reseau.injecter_vehicule(v, "R1")
        True
        >>> for _ in range(10):
        ...     reseau.mettre_a_jour(60)
        >>> v.arrive
        True
    """

    # Au-delà de ce temps d'attente à une intersection, un véhicule s'insère
    # même si la route suivante est saturée. Sans cette règle, deux routes
    # pleines qui s'alimentent l'une l'autre (ex. B->E et E->B) restent
    # bloquées indéfiniment (interblocage).
    PATIENCE_S = 300

    def __init__(self):
        """Crée un réseau vide."""
        self.routes = {}
        self.intersections = {}
        self.vehicules_actifs = []
        self.vehicules_arrives = []
        self.insertions_forcees = 0
        # cache des itinéraires : le temps de parcours libre est constant, le
        # résultat ne change que si une route est ajoutée
        self._cache_chemins = {}

    # --- construction ---
    def ajouter_intersection(self, nom, capacite_passage=3):
        """Ajoute une intersection.

        Args:
            nom (str): identifiant, qui ne doit pas déjà exister.
            capacite_passage (int): débit par pas (entier >= 1).

        Raises:
            ElementDejaExistantError: si une intersection de ce nom existe déjà
                (elle perdrait ses routes) ou si les paramètres sont invalides.
            TypeInvalideError: si les paramètres ont un mauvais type.
        """
        intersection = Intersection(nom, capacite_passage)
        if nom in self.intersections:
            raise ElementDejaExistantError(f"L'intersection {nom} existe déjà")
        self.intersections[nom] = intersection

    def ajouter_feu(self, nom_intersection, feu):
        """Associe un feu de circulation à une intersection du réseau.

        Les feux avancent à chaque pas de :meth:`mettre_a_jour` ; un véhicule
        arrivé en bout de route attend tant que le feu n'est pas vert.

        Args:
            nom_intersection (str): nom d'une intersection existante.
            feu (TrafficLight): feu à associer (remplace le précédent).

        Raises:
            ElementInconnuError: si l'intersection n'existe pas.
            TypeInvalideError: si ``feu`` n'est pas un :class:`TrafficLight`.

        Example:
            >>> reseau = ReseauRoutier()
            >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
            >>> reseau.ajouter_feu("B", TrafficLight("F1"))
            >>> reseau.intersections["B"].feu.get_state()
            'RED'
        """
        if nom_intersection not in self.intersections:
            raise ElementInconnuError(
                f"Intersection inconnue : {nom_intersection!r}"
            )
        self.intersections[nom_intersection].associer_feu(feu)

    def ajouter_route(self, route):
        """Ajoute une route et crée ses intersections d'extrémité si elles
        n'existent pas.

        Args:
            route (Route): route à ajouter.

        Raises:
            TypeInvalideError: si ``route`` n'est pas une :class:`Route`.
            ElementDejaExistantError: si une route de même nom existe déjà.
        """
        if not isinstance(route, Route):
            raise TypeInvalideError(
                f"route doit être une Route (reçu : {type(route).__name__})"
            )
        if route.nom in self.routes:
            raise ElementDejaExistantError(f"La route {route.nom} existe déjà")
        for noeud in (route.origine, route.destination):
            if noeud not in self.intersections:
                self.ajouter_intersection(noeud)
        self.routes[route.nom] = route
        self._cache_chemins.clear()
        self.intersections[route.origine].routes_sortantes.append(route)
        self.intersections[route.destination].routes_entrantes.append(route)

    @classmethod
    def depuis_config(cls, config):
        """Construit un réseau à partir d'un dictionnaire de configuration
        (JSON chargé).

        Clés lues : ``intersections`` (optionnel, liste de ``{nom,
        capacite_passage?, feu?}`` où ``feu`` est ``{red_duration,
        green_duration, orange_duration, light_id?}``) et ``routes``
        (obligatoire, liste de ``{nom, longueur, limite_vitesse, origine,
        destination, capacite?}``).

        Args:
            config (dict): configuration du réseau.

        Returns:
            ReseauRoutier: réseau construit.

        Raises:
            TypeInvalideError: si ``config`` n'est pas un dictionnaire.
            ConfigurationInvalideError: si ``routes`` est absente, vide ou mal
                formée, si un champ obligatoire manque, ou si une valeur est
                invalide.
        """
        if not isinstance(config, dict):
            raise TypeInvalideError(
                "La configuration doit être un dictionnaire (reçu : "
                f"{type(config).__name__})"
            )
        routes = config.get("routes")
        if not isinstance(routes, list) or not routes:
            raise ConfigurationInvalideError(
                "La configuration doit contenir une liste 'routes' non vide"
            )
        reseau = cls()
        try:
            for i in config.get("intersections", []):
                reseau.ajouter_intersection(
                    i["nom"], i.get("capacite_passage", 3)
                )
                if "feu" in i:
                    reseau.ajouter_feu(i["nom"], cls._feu_depuis_config(i))
            for r in routes:
                reseau.ajouter_route(
                    Route(
                        r["nom"],
                        r["longueur"],
                        r["limite_vitesse"],
                        r["origine"],
                        r["destination"],
                        r.get("capacite"),
                    )
                )
        except (KeyError, AttributeError) as erreur:
            raise ConfigurationInvalideError(
                "Configuration du réseau incomplète ou mal formée : "
                f"{erreur!r}"
            ) from erreur
        return reseau

    @staticmethod
    def _feu_depuis_config(intersection_config):
        """Construit le feu décrit dans la configuration d'une intersection.

        Args:
            intersection_config (dict): entrée de la liste ``intersections``
                contenant la clé ``feu``.

        Returns:
            TrafficLight: feu construit (identifiant par défaut ``F-<nom>``).

        Raises:
            ConfigurationInvalideError: si ``feu`` n'est pas un dictionnaire.
            KeyError: si une durée manque (convertie par l'appelant).
        """
        cfg = intersection_config["feu"]
        if not isinstance(cfg, dict):
            raise ConfigurationInvalideError(
                "Le champ 'feu' d'une intersection doit être un objet "
                "avec red_duration, green_duration et orange_duration"
            )
        return TrafficLight(
            cfg.get("light_id", f"F-{intersection_config['nom']}"),
            cfg["red_duration"],
            cfg["green_duration"],
            cfg["orange_duration"],
        )

    # --- itinéraires ---
    def plus_court_chemin(self, depart, arrivee):
        """Calcule l'itinéraire le plus rapide (Dijkstra sur le temps de
        parcours libre).

        Args:
            depart (str): nom de l'intersection de départ.
            arrivee (str): nom de l'intersection d'arrivée.

        Returns:
            list[Route] | None: routes à emprunter dans l'ordre (liste vide si
            ``depart == arrivee``), ou ``None`` si ``arrivee`` est
            inatteignable.

        Raises:
            ElementInconnuError: si ``depart`` ou ``arrivee`` n'est pas une
                intersection du réseau.

        Example:
            >>> reseau = ReseauRoutier()
            >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
            >>> reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C"))
            >>> [r.nom for r in reseau.plus_court_chemin("A", "C")]
            ['R1', 'R2']
            >>> reseau.plus_court_chemin("C", "A") is None  # sens interdit
            True
        """
        for noeud in (depart, arrivee):
            if noeud not in self.intersections:
                raise ElementInconnuError(f"Intersection inconnue : {noeud!r}")
        if depart == arrivee:
            return []
        cle = (depart, arrivee)
        if cle in self._cache_chemins:
            memo = self._cache_chemins[cle]
            return None if memo is None else list(memo)
        dist = {depart: 0.0}
        prec = {}
        file = [(0.0, depart)]
        while file:
            d, noeud = heapq.heappop(file)
            if noeud == arrivee:
                break
            if d > dist.get(noeud, float("inf")):
                continue
            for route in self.intersections[noeud].routes_sortantes:
                nd = d + route.temps_parcours_libre()
                if nd < dist.get(route.destination, float("inf")):
                    dist[route.destination] = nd
                    prec[route.destination] = (noeud, route)
                    heapq.heappush(file, (nd, route.destination))
        if arrivee not in prec:
            self._cache_chemins[cle] = None
            return None
        chemin = []
        noeud = arrivee
        while noeud != depart:
            noeud, route = prec[noeud]
            chemin.append(route)
        chemin.reverse()
        self._cache_chemins[cle] = tuple(chemin)
        return chemin

    # --- simulation ---
    def injecter_vehicule(self, vehicule, nom_route):
        """Place un véhicule au début d'une route et calcule son itinéraire.

        Args:
            vehicule (Vehicule): véhicule à injecter (sa ``destination`` doit
                être définie).
            nom_route (str): nom de la route d'entrée.

        Returns:
            bool: ``True`` si le véhicule est injecté ; ``False`` si l'entrée
            est occupée ou si la destination est inatteignable depuis la fin
            de cette route.

        Raises:
            ElementInconnuError: si la route ou la destination est inconnue.
            ElementDejaExistantError: si le véhicule est déjà en circulation.

        Example:
            >>> from simulateur_trafic.models.vehicule import Vehicule
            >>> reseau = ReseauRoutier()
            >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
            >>> reseau.injecter_vehicule(Vehicule("V1", 50, "B"), "R1")
            True
            >>> reseau.nombre_vehicules()
            1
        """
        if vehicule in self.vehicules_actifs:
            raise ElementDejaExistantError(
                f"Le véhicule {vehicule.identifiant} est déjà en circulation"
            )
        if nom_route not in self.routes:
            raise ElementInconnuError(f"Route inconnue : {nom_route!r}")
        route = self.routes[nom_route]
        chemin = self.plus_court_chemin(
            route.destination, vehicule.destination
        )
        if chemin is None or not route.entree_libre():
            return False
        vehicule.itineraire = chemin
        route.ajouter_vehicule(vehicule)
        self.vehicules_actifs.append(vehicule)
        return True

    def mettre_a_jour(self, delta_t):
        """Effectue un pas de simulation : fait avancer les feux, avance sur
        chaque route, puis gère les intersections.

        Un véhicule arrivé en bout de route ne traverse une intersection munie
        d'un feu que si ce feu est vert ; sinon (rouge ou orange) il reste à
        l'arrêt et son temps d'attente augmente.

        Les transitions entre routes ont lieu après tous les déplacements, afin
        qu'un véhicule n'avance pas deux fois dans le même pas.

        Args:
            delta_t (float): durée du pas en secondes, strictement positive.

        Raises:
            TypeInvalideError: si ``delta_t`` n'est pas un nombre.
            ValeurInvalideError: si ``delta_t`` n'est pas fini et strictement
                positif.
        """
        valider_reel_positif(delta_t, "delta_t")
        for inter in self.intersections.values():
            inter.nouveau_tour()
            inter.mettre_a_jour_feu(delta_t)
        arrivees = []
        for route in self.routes.values():
            arrivees.extend(route.mettre_a_jour_vehicules(delta_t))
        for vehicule in arrivees:
            self._gerer_fin_de_route(vehicule, delta_t)

    def _gerer_fin_de_route(self, vehicule, delta_t):
        """Traite un véhicule en bout de route : arrivée, passage à la route
        suivante ou attente.

        Args:
            vehicule (Vehicule): véhicule de tête arrivé en bout de route.
            delta_t (float): durée du pas, ajoutée au temps d'attente si le
                véhicule est bloqué.
        """
        route = vehicule.route
        if not vehicule.itineraire:
            route.retirer_vehicule(vehicule)
            vehicule.arrive = True
            vehicule.vitesse = 0.0
            self.vehicules_actifs.remove(vehicule)
            self.vehicules_arrives.append(vehicule)
            return
        suivante = vehicule.itineraire[0]
        inter = self.intersections[route.destination]
        force = vehicule.attente_courante >= self.PATIENCE_S
        if inter.peut_laisser_passer() and (force or suivante.entree_libre()):
            if not suivante.entree_libre():
                self.insertions_forcees += (
                    1  # la capacité de la route suivante sera dépassée
                )
            vehicule.itineraire.pop(0)
            inter.enregistrer_passage()
            vehicule.attente_courante = 0.0
            vehicule.changer_de_route(suivante)
        else:
            vehicule.temps_attente += delta_t
            vehicule.attente_courante += delta_t

    def nombre_vehicules(self):
        """Retourne le nombre de véhicules en circulation.

        Returns:
            int: taille de ``vehicules_actifs``.
        """
        return len(self.vehicules_actifs)
