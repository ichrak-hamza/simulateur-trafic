"""Fixtures partagées par tous les tests."""

import json
import shutil
from pathlib import Path

import pytest

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule


@pytest.fixture
def reseau_simple():
    """Réseau minimal : A --R1--> B --R2--> C (deux routes de 1 km à 50
    km/h)."""
    reseau = ReseauRoutier()
    reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B", capacite=20))
    reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C", capacite=20))
    return reseau


@pytest.fixture
def config_minimale():
    """Configuration JSON minimale (dictionnaire) avec un véhicule
    explicite."""
    return {
        "routes": [
            {
                "nom": "R1",
                "origine": "A",
                "destination": "B",
                "longueur": 1,
                "limite_vitesse": 60,
            },
            {
                "nom": "R2",
                "origine": "B",
                "destination": "C",
                "longueur": 1,
                "limite_vitesse": 60,
            },
        ],
        "vehicules": [{"id": "X", "route_depart": "R1", "destination": "C"}],
    }


@pytest.fixture
def ecrire_config(tmp_path):
    """Retourne une fonction qui écrit un dictionnaire de config et renvoie son
    chemin."""

    def _ecrire(cfg, nom="cfg.json"):
        fichier = tmp_path / nom
        fichier.write_text(json.dumps(cfg), encoding="utf-8")
        return str(fichier)

    return _ecrire


# ---------------------------------------------------------------------------
# Fixtures avancées (cours, chapitre 3) : scopes, yield, paramétrées, chaînées
# ---------------------------------------------------------------------------
RACINE = Path(__file__).resolve().parents[1]
CONFIG_DEFAUT = RACINE / "data" / "config_reseau.json"


@pytest.fixture(scope="session")
def config_defaut_chemin():
    """Chemin de la configuration fournie (scope *session* : calculé une
    seule fois pour toute l'exécution)."""
    assert CONFIG_DEFAUT.exists(), f"configuration absente : {CONFIG_DEFAUT}"
    return str(CONFIG_DEFAUT)


@pytest.fixture(scope="session")
def simulation_reference(config_defaut_chemin):
    """Simulation complète de référence : 60 tours de 60 s.

    Scope *session* : la simulation (la partie la plus coûteuse de la suite)
    n'est exécutée qu'une fois. Les tests qui l'utilisent doivent la lire sans
    la modifier, pour rester indépendants les uns des autres.
    """
    simu = Simulateur(config_defaut_chemin)
    analyseur = simu.lancer_simulation(n_tours=60, delta_t=60)
    return simu, analyseur


@pytest.fixture(scope="module")
def reseau_losange():
    """Réseau en losange A->B->D et A->C->D (scope *module*, lecture seule).

    Le chemin par B (2 x 1 km à 90 km/h) est plus rapide que celui par C
    (2 x 1 km à 30 km/h).
    """
    reseau = ReseauRoutier()
    reseau.ajouter_route(Route("AB", 1.0, 90, "A", "B"))
    reseau.ajouter_route(Route("BD", 1.0, 90, "B", "D"))
    reseau.ajouter_route(Route("AC", 1.0, 30, "A", "C"))
    reseau.ajouter_route(Route("CD", 1.0, 30, "C", "D"))
    return reseau


@pytest.fixture
def dossier_resultats(tmp_path):
    """Fixture avec préparation *et* nettoyage (``yield``).

    Crée un dossier de sortie, le fournit au test, puis le supprime et
    vérifie qu'il a bien disparu.
    """
    dossier = tmp_path / "resultats"
    dossier.mkdir()
    yield dossier
    shutil.rmtree(dossier)
    assert not dossier.exists()


@pytest.fixture(params=[30, 50, 90], ids=["30kmh", "50kmh", "90kmh"])
def limite_vitesse(request):
    """Fixture paramétrée : le test qui l'utilise s'exécute 3 fois."""
    return request.param


@pytest.fixture
def route_limitee(limite_vitesse):
    """Fixture dépendante (en chaîne) : une route de 5 km à la limite
    paramétrée."""
    return Route("RL", 5.0, limite_vitesse, "A", "B", capacite=50)


@pytest.fixture
def vehicule_sur_route_limitee(route_limitee):
    """Deuxième maillon de la chaîne : un véhicule rapide posé sur la route."""
    vehicule = Vehicule("VL", vitesse_desiree=120, destination="B")
    route_limitee.ajouter_vehicule(vehicule)
    return vehicule


@pytest.fixture
def dans_dossier_temporaire(tmp_path, monkeypatch):
    """Se place dans un dossier temporaire (à utiliser avec
    ``@pytest.mark.usefixtures``)."""
    monkeypatch.chdir(tmp_path)
    return tmp_path
