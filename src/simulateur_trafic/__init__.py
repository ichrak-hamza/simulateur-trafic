"""Simulateur de trafic routier.

Package qui simule le déplacement de véhicules sur un réseau routier (routes à
capacité limitée, intersections à débit limité, calcul d'itinéraires,
congestion), puis analyse et exporte les résultats.

Les classes principales sont importables directement depuis la racine du
package :

>>> import simulateur_trafic as st
>>> reseau = st.ReseauRoutier()
>>> route = st.Route("R1", 1.0, 50, origine="A", destination="B")
>>> reseau.ajouter_route(route)
>>> v = st.Vehicule("V1", vitesse_desiree=60, destination="B")
>>> reseau.injecter_vehicule(v, "R1")
True
>>> st.__version__ >= "1"
True

Sous-packages :

* :mod:`simulateur_trafic.models` : véhicules, routes, intersections, réseau ;
* :mod:`simulateur_trafic.core` : simulateur et analyseur de statistiques ;
* :mod:`simulateur_trafic.out` : affichage console, graphiques et exports ;
* :mod:`simulateur_trafic.exceptions` : exceptions personnalisées.
"""

__version__ = "1.1.0"

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.exceptions import (
    ConfigurationInvalideError,
    ElementDejaExistantError,
    ElementInconnuError,
    EtatInvalideError,
    FichierConfigIntrouvableError,
    SimulateurError,
    TypeInvalideError,
    ValeurInvalideError,
)
from simulateur_trafic.models.reseau import Intersection, ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.traffic_lights import TrafficLight
from simulateur_trafic.models.vehicule import Vehicule

__all__ = [
    "__version__",
    "Analyseur",
    "Simulateur",
    "Intersection",
    "ReseauRoutier",
    "Route",
    "TrafficLight",
    "Vehicule",
    "SimulateurError",
    "TypeInvalideError",
    "ValeurInvalideError",
    "ConfigurationInvalideError",
    "ElementInconnuError",
    "ElementDejaExistantError",
    "EtatInvalideError",
    "FichierConfigIntrouvableError",
]
