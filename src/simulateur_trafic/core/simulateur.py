"""Simulateur : charge la configuration, injecte les véhicules et fait tourner
le réseau."""

import json
import os
import random

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.exceptions import (
    ConfigurationInvalideError,
    ElementInconnuError,
    FichierConfigIntrouvableError,
)
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.validation import (
    valider_entier,
    valider_reel_positif,
    valider_texte,
)
from simulateur_trafic.models.vehicule import Vehicule
from simulateur_trafic.out import affichage, export


class Simulateur:
    """Chef d'orchestre : réseau + planning d'injection + analyse.

    Responsabilités : lire et valider le fichier de configuration JSON,
    construire le planning des véhicules (explicites et générés aléatoirement
    avec graine), les injecter au bon tour (ou les mettre en file d'attente si
    l'entrée est occupée), exécuter les pas de simulation et alimenter
    l':class:`~simulateur_trafic.core.analyseur.Analyseur`.

    Attributes:
        config (dict): configuration chargée.
        reseau (ReseauRoutier): réseau simulé.
        analyseur (Analyseur): collecteur de statistiques.
        planning (list[dict]): véhicules à injecter, triés par tour de départ.
        total_vehicules (int): nombre de véhicules prévus au planning.
        file_attente (list[dict]): véhicules prévus dont l'entrée est
            actuellement bloquée.
        tour_courant (int): nombre de tours déjà simulés.
        temps_ecoule (float): temps simulé en secondes.

    Example:
        >>> import json, os, tempfile
        >>> config = {
        ...     "routes": [{"nom": "R1", "origine": "A", "destination": "B",
        ...                 "longueur": 1, "limite_vitesse": 50}],
        ...     "vehicules": [{"id": "V1", "route_depart": "R1",
        ...                    "destination": "B"}],
        ... }
        >>> with tempfile.TemporaryDirectory() as dossier:
        ...     chemin = os.path.join(dossier, "config.json")
        ...     with open(chemin, "w", encoding="utf-8") as f:
        ...         json.dump(config, f)
        ...     simu = Simulateur(chemin)
        >>> analyseur = simu.lancer_simulation(n_tours=5, delta_t=60)
        >>> analyseur.resume()["vehicules_arrives"]
        1
    """

    def __init__(self, fichier_config):
        """Charge et valide la configuration, puis prépare le réseau et le
        planning.

        Args:
            fichier_config (str): chemin d'un fichier JSON de configuration.

        Raises:
            FichierConfigIntrouvableError: si le fichier n'existe pas.
            ConfigurationInvalideError: si le JSON est malformé ou si la
                configuration est invalide (routes absentes, véhicule sur une
                route ou vers une destination inconnue, vitesse invalide,
                identifiants en double, intervalle de génération incorrect...).
        """
        try:
            with open(fichier_config, encoding="utf-8") as f:
                self.config = json.load(f)
        except FileNotFoundError as erreur:
            raise FichierConfigIntrouvableError(
                f"Fichier de configuration introuvable : {fichier_config!r}"
            ) from erreur
        except json.JSONDecodeError as erreur:
            raise ConfigurationInvalideError(
                f"Fichier de configuration {fichier_config!r} : JSON malformé "
                f"({erreur})"
            ) from erreur
        self.reseau = ReseauRoutier.depuis_config(self.config)
        self.analyseur = Analyseur()
        self.planning = (
            self._construire_planning()
        )  # véhicules à injecter, triés par tour
        self.total_vehicules = len(self.planning)
        self.file_attente = []
        self._indice_planning = 0
        self.tour_courant = 0
        self.temps_ecoule = 0

    def _verifier_trajet(self, route, destination):
        """Vérifie qu'une route de départ et une destination existent dans le
        réseau.

        Args:
            route (str): nom de la route de départ.
            destination (str): nom de l'intersection de destination.

        Raises:
            ElementInconnuError: si l'une des deux est inconnue.
        """
        if route not in self.reseau.routes:
            raise ElementInconnuError(f"Route de départ inconnue : {route!r}")
        if destination not in self.reseau.intersections:
            raise ElementInconnuError(
                f"Destination inconnue : {destination!r}"
            )

    def _construire_planning(self):
        """Construit le planning d'injection à partir de la configuration.

        Les véhicules explicites (clé ``vehicules``) puis les véhicules générés
        (clé ``generation``, reproductibles grâce à ``graine``) sont fusionnés
        et triés par tour.

        Returns:
            list[dict]: entrées ``{id, tour, route, destination, vitesse}``
            triées par tour.

        Raises:
            ConfigurationInvalideError: si une entrée est incomplète ou
                invalide, si deux véhicules ont le même identifiant ou si la
                génération est mal paramétrée.
        """
        planning = []
        for i, v in enumerate(self.config.get("vehicules", [])):
            if (
                not isinstance(v, dict)
                or "route_depart" not in v
                or "destination" not in v
            ):
                raise ConfigurationInvalideError(
                    f"Véhicule n°{i + 1} : 'route_depart' et 'destination' "
                    "sont obligatoires"
                )
            self._verifier_trajet(v["route_depart"], v["destination"])
            ident = v.get("id", f"V{i + 1:03d}")
            try:
                valider_texte(ident, "id")
                vitesse = valider_reel_positif(
                    v.get("vitesse_desiree", 50.0), "vitesse_desiree"
                )
                tour = valider_entier(
                    v.get("tour_depart", 0), "tour_depart", minimum=0
                )
            except (
                TypeError
            ) as erreur:  # une config mal typée est une erreur de valeur
                raise ConfigurationInvalideError(
                    f"Véhicule {ident} : {erreur}"
                ) from erreur
            planning.append(
                {
                    "id": ident,
                    "tour": tour,
                    "route": v["route_depart"],
                    "destination": v["destination"],
                    "vitesse": vitesse,
                }
            )
        gen = self.config.get("generation")
        if gen:
            planning.extend(self._generer_vehicules(gen))
        ids = [p["id"] for p in planning]
        if len(ids) != len(set(ids)):
            raise ConfigurationInvalideError(
                "Les identifiants de véhicules doivent être uniques"
            )
        planning.sort(key=lambda p: p["tour"])
        return planning

    def _generer_vehicules(self, gen):
        """Génère des véhicules aléatoires (route, destination atteignable,
        vitesse, tour).

        Args:
            gen (dict): section ``generation`` : ``nombre``,
                ``etalement_tours``, ``vitesse_desiree`` ([min, max]) et
                ``graine``.

        Returns:
            list[dict]: entrées de planning.

        Raises:
            ConfigurationInvalideError: si un paramètre de génération est
                invalide.
        """
        try:
            nombre = valider_entier(
                gen.get("nombre", 0), "generation.nombre", minimum=0
            )
            vmin, vmax = gen.get("vitesse_desiree", [40, 90])
            valider_reel_positif(vmin, "generation.vitesse_desiree[0]")
            valider_reel_positif(vmax, "generation.vitesse_desiree[1]")
        except (TypeError, ValueError, AttributeError) as erreur:
            raise ConfigurationInvalideError(
                f"Section 'generation' invalide : {erreur}"
            ) from erreur
        if vmin > vmax:
            raise ConfigurationInvalideError(
                f"generation.vitesse_desiree : min ({vmin}) > max ({vmax})"
            )
        rng = random.Random(gen.get("graine"))
        routes = list(self.reseau.routes.values())
        noeuds = list(self.reseau.intersections)
        etalement = max(1, gen.get("etalement_tours", 1))
        generes = []
        for k in range(nombre):
            for _ in range(100):
                route, dest = rng.choice(routes), rng.choice(noeuds)
                if (
                    self.reseau.plus_court_chemin(route.destination, dest)
                    is not None
                ):
                    generes.append(
                        {
                            "id": f"G{k + 1:03d}",
                            "tour": rng.randrange(etalement),
                            "route": route.nom,
                            "destination": dest,
                            "vitesse": rng.uniform(vmin, vmax),
                        }
                    )
                    break
        return generes

    def _injecter_vehicules(self, tour):
        """Injecte les véhicules dont le tour de départ est atteint ; les
        autres attendent.

        Args:
            tour (int): numéro du tour courant.
        """
        while (
            self._indice_planning < len(self.planning)
            and self.planning[self._indice_planning]["tour"] <= tour
        ):
            self.file_attente.append(self.planning[self._indice_planning])
            self._indice_planning += 1
        restants = []
        for p in self.file_attente:
            v = Vehicule(p["id"], p["vitesse"], p["destination"])
            if not self.reseau.injecter_vehicule(v, p["route"]):
                restants.append(p)
        self.file_attente = restants

    def lancer_simulation(
        self, n_tours, delta_t, intervalle_affichage=0, dossier_export=None
    ):
        """Simule ``n_tours`` pas de ``delta_t`` secondes (peut être rappelée
        pour continuer).

        Args:
            n_tours (int): nombre de pas à simuler (entier >= 0 ; 0 ne fait
                rien).
            delta_t (float): durée d'un pas en secondes, strictement positive.
            intervalle_affichage (int): affiche l'état tous les N tours (0 :
                jamais).
            dossier_export (str | None): si renseigné, exporte aussi l'état en
                JSON à chaque affichage (``etat_tour_<n>.json``).

        Returns:
            Analyseur: l'analyseur contenant l'historique de la simulation.

        Raises:
            TypeInvalideError: si un paramètre numérique n'a pas le bon type.
            ValeurInvalideError: si ``n_tours`` ou ``intervalle_affichage`` est
                négatif, ou si ``delta_t`` n'est pas fini et strictement
                positif.
        """
        valider_entier(n_tours, "n_tours", minimum=0)
        valider_reel_positif(delta_t, "delta_t")
        valider_entier(intervalle_affichage, "intervalle_affichage", minimum=0)
        for _ in range(n_tours):
            self._injecter_vehicules(self.tour_courant)
            self.reseau.mettre_a_jour(delta_t)
            self.temps_ecoule += delta_t
            self.analyseur.enregistrer(
                self.tour_courant, self.temps_ecoule, self.reseau
            )
            if (
                intervalle_affichage
                and (self.tour_courant + 1) % intervalle_affichage == 0
            ):
                affichage.afficher_etat(
                    self.tour_courant + 1, self.temps_ecoule, self.reseau
                )
                if dossier_export:
                    export.export_etat(
                        self.reseau,
                        self.tour_courant + 1,
                        os.path.join(
                            dossier_export,
                            f"etat_tour_{self.tour_courant + 1}.json",
                        ),
                    )
            self.tour_courant += 1
        return self.analyseur
