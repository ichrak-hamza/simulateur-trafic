"""Démonstration et vérification des fixtures du cours (chapitre 3) :
fixture simple, avec nettoyage (``yield``), paramétrée, en chaîne, scopes
*function / class / module / session*, ``conftest.py`` et fixtures intégrées
(``tmp_path``, ``monkeypatch``, ``capsys``).

Voir les fixtures utilisées par un test :
``pytest --fixtures-per-test tests/test_fixtures_avancees.py``
"""

import pytest

from simulateur_trafic.models.vehicule import Vehicule

compteur_module = {"appels": 0}


@pytest.fixture(scope="module")
def ressource_module():
    compteur_module["appels"] += 1
    return compteur_module["appels"]


@pytest.fixture(scope="class")
def ressource_classe():
    return object()


@pytest.fixture
def ressource_fonction():
    return object()


def test_fixture_avec_nettoyage_yield(dossier_resultats):
    fichier = dossier_resultats / "a.txt"
    fichier.write_text("Test")
    assert fichier.read_text() == "Test"
    # le dossier est supprimé après le test (vérifié dans la fixture)


def test_le_nettoyage_a_bien_eu_lieu(tmp_path):
    assert not (tmp_path / "resultats").exists()  # chaque test a son tmp_path


class TestScopes:
    def test_scope_module_1(self, ressource_module):
        assert ressource_module == 1

    def test_scope_module_2(self, ressource_module):
        assert ressource_module == 1  # même instance : exécutée une fois

    def test_scope_classe_partage(self, ressource_classe, request):
        request.cls.vue = ressource_classe

    def test_scope_classe_meme_objet(self, ressource_classe):
        assert ressource_classe is self.vue

    def test_scope_function_instance_neuve(self, ressource_fonction):
        assert ressource_fonction is not getattr(self, "vue", None)


def test_scope_session_une_seule_simulation(
    simulation_reference, config_defaut_chemin
):
    simu, _ = simulation_reference
    assert simu.tour_courant == 60 and config_defaut_chemin.endswith(".json")


def test_fixture_parametree(limite_vitesse):
    assert limite_vitesse in (30, 50, 90)


def test_fixtures_en_chaine(route_limitee, vehicule_sur_route_limitee):
    assert vehicule_sur_route_limitee.route is route_limitee


@pytest.mark.usefixtures("dans_dossier_temporaire")
def test_usefixtures_change_de_dossier():
    from pathlib import Path

    assert "pytest" in str(Path.cwd())


def test_isolation_les_tests_ne_dependent_pas_les_uns_des_autres(
    reseau_simple,
):
    # reseau_simple est reconstruit à neuf à chaque test (scope function)
    assert reseau_simple.nombre_vehicules() == 0
    reseau_simple.injecter_vehicule(Vehicule("V", 50, "C"), "R1")
    assert reseau_simple.nombre_vehicules() == 1


def test_isolation_second_test(reseau_simple):
    assert reseau_simple.nombre_vehicules() == 0


def test_capsys_capture_l_affichage(capsys, reseau_simple):
    from simulateur_trafic.out import affichage

    affichage.afficher_etat(1, 60, reseau_simple)
    assert "Tour 1" in capsys.readouterr().out
