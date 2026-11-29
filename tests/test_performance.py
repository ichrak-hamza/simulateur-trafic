"""Tests de performance : mesurent le temps d'exécution (cours : « Tests de
performance », profilage).

Les budgets sont **volontairement larges** (5 à 20 fois le temps mesuré) pour
ne pas échouer sur une machine lente : ils détectent une régression
importante (algorithme devenu quadratique, cache perdu...), pas une variation
de quelques pour cent. Mesures et profilage : ``outils/profilage.py``.

Lancer seulement ces tests : ``pytest -m performance`` ;
les exclure : ``pytest -m "not slow"``.
"""

import json
import time

import pytest
from scenarios import config_grille

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule

pytestmark = pytest.mark.performance


def chrono(fonction, *args, repetitions=3):
    """Meilleur temps (s) sur plusieurs exécutions, et dernier résultat."""
    meilleur, resultat = float("inf"), None
    for _ in range(repetitions):
        debut = time.perf_counter()
        resultat = fonction(*args)
        meilleur = min(meilleur, time.perf_counter() - debut)
    return meilleur, resultat


def test_simulation_fournie_sous_une_seconde(config_defaut_chemin):
    duree, analyseur = chrono(
        lambda: Simulateur(config_defaut_chemin).lancer_simulation(60, 60)
    )
    assert analyseur.resume()["vehicules_arrives"] == 178
    assert duree < 1.0


@pytest.mark.slow
def test_grille_de_1500_vehicules(tmp_path):
    chemin = tmp_path / "grille.json"
    chemin.write_text(json.dumps(config_grille(10, 1500)), encoding="utf-8")
    duree, simu = chrono(lambda: _lancer(str(chemin)), repetitions=2)
    assert simu.total_vehicules == 1500
    assert duree < 5.0  # ~0,2 s mesuré


def _lancer(chemin):
    simu = Simulateur(chemin)
    simu.lancer_simulation(60, 60)
    return simu


@pytest.mark.slow
def test_dijkstra_sur_grande_grille_et_cache():
    """Le 2e appel d'un même itinéraire (cache) est bien plus rapide."""
    reseau = ReseauRoutier.depuis_config(config_grille(25, 0))
    premier, chemin = chrono(
        reseau.plus_court_chemin, "N0_0", "N24_24", repetitions=1
    )
    deuxieme, chemin2 = chrono(
        reseau.plus_court_chemin, "N0_0", "N24_24", repetitions=1
    )
    assert len(chemin) == 48  # 24 pas en i + 24 pas en j
    assert [r.nom for r in chemin] == [r.nom for r in chemin2]
    assert premier < 1.0
    assert deuxieme < premier


@pytest.mark.slow
def test_le_temps_croit_a_peu_pres_lineairement_avec_les_vehicules(tmp_path):
    def duree(n):
        chemin = tmp_path / f"g{n}.json"
        chemin.write_text(json.dumps(config_grille(8, n)), encoding="utf-8")
        return chrono(_lancer, str(chemin), repetitions=2)[0]

    petit, grand = duree(400), duree(1600)  # 4 fois plus de véhicules
    assert grand < petit * 12  # bien en dessous d'un comportement quadratique


def test_mettre_a_jour_un_grand_nombre_de_vehicules_sur_une_route():
    route = Route("R", 50.0, 90, "A", "B", capacite=5000)
    for i in range(3000):
        route.ajouter_vehicule(Vehicule(f"V{i}", 60, "B"))
    duree, _ = chrono(route.mettre_a_jour_vehicules, 1.0)
    assert duree < 2.0
