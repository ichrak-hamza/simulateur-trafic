"""Tests de fumée (*smoke*) : vérifient en quelques millisecondes que
l'essentiel fonctionne. À lancer en premier : ``pytest -m smoke``."""

import pytest

import simulateur_trafic as st

pytestmark = pytest.mark.smoke


def test_le_package_s_importe_et_expose_sa_version():
    assert isinstance(st.__version__, str)
    assert st.__version__.count(".") == 2


@pytest.mark.parametrize(
    "nom",
    [
        "Simulateur",
        "Analyseur",
        "ReseauRoutier",
        "Route",
        "Vehicule",
        "Intersection",
        "SimulateurError",
    ],
)
def test_les_elements_principaux_sont_exportes(nom):
    assert hasattr(st, nom)
    assert nom in st.__all__


def test_un_vehicule_traverse_un_reseau_minimal():
    reseau = st.ReseauRoutier()
    reseau.ajouter_route(st.Route("R1", 1.0, 60, "A", "B"))
    vehicule = st.Vehicule("V1", 60, "B")
    assert reseau.injecter_vehicule(vehicule, "R1") is True
    for _ in range(3):
        reseau.mettre_a_jour(60)
    assert vehicule.arrive


def test_une_simulation_complete_se_termine(simulation_reference):
    simu, analyseur = simulation_reference
    assert simu.tour_courant == 60
    assert analyseur.resume()["vehicules_arrives"] > 0
