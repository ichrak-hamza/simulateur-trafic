"""Tests des exceptions personnalisées (cours : « Gestion des exceptions et
erreurs », bonnes pratiques : noms clairs, messages informatifs,
exceptions regroupées dans ``exceptions.py``)."""

import inspect

import pytest

import simulateur_trafic.exceptions as exc
from simulateur_trafic import (
    ReseauRoutier,
    Route,
    Simulateur,
    Vehicule,
)
from simulateur_trafic.exceptions import SimulateurError

TOUTES = [
    (exc.TypeInvalideError, TypeError),
    (exc.ValeurInvalideError, ValueError),
    (exc.ConfigurationInvalideError, ValueError),
    (exc.ElementInconnuError, ValueError),
    (exc.ElementDejaExistantError, ValueError),
    (exc.EtatInvalideError, RuntimeError),
    (exc.FichierConfigIntrouvableError, FileNotFoundError),
]


class TestHierarchie:
    @pytest.mark.parametrize("classe, standard", TOUTES)
    def test_herite_de_la_base_et_de_l_exception_standard(
        self, classe, standard
    ):
        assert issubclass(classe, SimulateurError)
        assert issubclass(classe, standard)

    def test_la_base_herite_d_exception(self):
        assert issubclass(SimulateurError, Exception)

    def test_toutes_les_exceptions_du_module_sont_testees(self):
        definies = {
            c
            for _, c in inspect.getmembers(exc, inspect.isclass)
            if issubclass(c, SimulateurError) and c is not SimulateurError
        }
        assert definies == {c for c, _ in TOUTES}

    @pytest.mark.parametrize("classe, _", TOUTES)
    def test_chaque_exception_est_documentee(self, classe, _):
        assert classe.__doc__ and len(classe.__doc__) > 10

    @pytest.mark.parametrize("classe, _", TOUTES)
    def test_le_message_est_conserve(self, classe, _):
        assert str(classe("message précis")) == "message précis"

    def test_les_sous_classes_de_valeur_sont_des_valeur_invalide(self):
        for classe in (
            exc.ConfigurationInvalideError,
            exc.ElementInconnuError,
            exc.ElementDejaExistantError,
        ):
            assert issubclass(classe, exc.ValeurInvalideError)


class TestLeveesParLePackage:
    """Chaque situation lève *la bonne* exception, avec un message utile."""

    def test_type_invalide(self):
        with pytest.raises(exc.TypeInvalideError, match="identifiant"):
            Vehicule(42)

    def test_valeur_invalide(self):
        with pytest.raises(exc.ValeurInvalideError, match="vitesse_desiree"):
            Vehicule("V", vitesse_desiree=-1)

    def test_element_inconnu_route(self):
        with pytest.raises(exc.ElementInconnuError, match="inconnue"):
            ReseauRoutier().injecter_vehicule(Vehicule("V", 50, "B"), "Zz")

    def test_element_inconnu_intersection(self):
        with pytest.raises(exc.ElementInconnuError, match="'Q'"):
            ReseauRoutier().plus_court_chemin("Q", "R")

    def test_element_deja_existant_route(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        with pytest.raises(exc.ElementDejaExistantError, match="R1"):
            reseau.ajouter_route(Route("R1", 1.0, 50, "B", "C"))

    def test_vehicule_deja_en_circulation(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        v = Vehicule("V1", 50, "B")
        reseau.injecter_vehicule(v, "R1")
        with pytest.raises(exc.ElementDejaExistantError, match="V1"):
            reseau.injecter_vehicule(v, "R1")

    def test_etat_invalide_vehicule_sans_route(self):
        with pytest.raises(exc.EtatInvalideError, match="aucune route"):
            Vehicule("V1").vitesse_cible()

    def test_configuration_invalide(self):
        with pytest.raises(exc.ConfigurationInvalideError, match="routes"):
            ReseauRoutier.depuis_config({"routes": []})

    def test_fichier_introuvable(self, tmp_path):
        with pytest.raises(exc.FichierConfigIntrouvableError) as info:
            Simulateur(str(tmp_path / "absent.json"))
        assert "absent.json" in str(info.value)
        assert isinstance(info.value.__cause__, FileNotFoundError)

    def test_json_malforme(self, tmp_path):
        chemin = tmp_path / "x.json"
        chemin.write_text("{oups", encoding="utf-8")
        with pytest.raises(exc.ConfigurationInvalideError, match="JSON"):
            Simulateur(str(chemin))


class TestUtilisationParLeClient:
    def test_un_seul_except_suffit(self, tmp_path):
        """Un utilisateur intercepte toute erreur du simulateur d'un coup."""
        erreurs = 0
        for action in (
            lambda: Vehicule(""),
            lambda: Route("R", 0, 50, "A", "B"),
            lambda: Simulateur(str(tmp_path / "nope.json")),
            lambda: ReseauRoutier().plus_court_chemin("A", "B"),
        ):
            try:
                action()
            except SimulateurError:
                erreurs += 1
        assert erreurs == 4

    def test_compatibilite_avec_les_except_standard(self):
        with pytest.raises(ValueError):
            Vehicule("V", -1)
        with pytest.raises(TypeError):
            Vehicule(3)
        with pytest.raises(RuntimeError):
            Vehicule("V").avancer(1)

    def test_la_cause_d_origine_est_conservee(self):
        with pytest.raises(exc.ConfigurationInvalideError) as info:
            ReseauRoutier.depuis_config({"routes": [{"nom": "R"}]})
        assert isinstance(info.value.__cause__, KeyError)
