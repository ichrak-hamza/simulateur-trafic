"""Tests de non-régression : une modification du code ne doit ni réintroduire
une anomalie corrigée, ni changer les résultats de référence.

Deux familles :

* **résultats de référence** de la simulation fournie (valeurs figées après
  les corrections du TP) ;
* **anomalies corrigées** : chacune des 23 anomalies de ``rapport/RAPPORT.md``
  a un test identifié par son numéro (``anomalie_07`` ...).
"""

import warnings

import pytest

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.reseau import Intersection, ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule
from simulateur_trafic.out import affichage, export

pytestmark = pytest.mark.regression


# --------------------------------------------------------------------------
# Résultats de référence
# --------------------------------------------------------------------------
class TestResultatsDeReference:
    """Valeurs mesurées sur ``data/config_reseau.json`` (60 tours de 60 s)."""

    def test_nombre_de_vehicules_arrives(self, simulation_reference):
        assert simulation_reference[1].resume()["vehicules_arrives"] == 178

    def test_temps_de_parcours_moyen(self, simulation_reference):
        assert simulation_reference[1].temps_parcours_moyen() == (
            pytest.approx(772.6, abs=0.05)
        )

    def test_vitesse_moyenne_globale(self, simulation_reference):
        # 27,06 avant correction de l'anomalie 6 (vitesse périmée)
        assert simulation_reference[1].vitesse_moyenne_globale() == (
            pytest.approx(26.27, abs=0.005)
        )

    def test_insertions_forcees(self, simulation_reference):
        assert simulation_reference[0].reseau.insertions_forcees == 9

    def test_etat_final(self, simulation_reference):
        simu, _ = simulation_reference
        assert simu.total_vehicules == 203
        assert simu.reseau.nombre_vehicules() == 21
        assert len(simu.file_attente) == 4

    @pytest.mark.parametrize(
        "route, vitesse",
        [
            ("R1", 37.63),
            ("R2", 41.38),
            ("R3", 42.03),
            ("R4", 41.83),
            ("R5", 12.98),
            ("R6", 19.48),
            ("R7", 16.63),
            ("R8", 28.93),
            ("R9", 21.82),
            ("R10", 32.33),
            ("R11", 8.50),
        ],
    )
    def test_vitesse_moyenne_par_route(
        self, simulation_reference, route, vitesse
    ):
        mesure = simulation_reference[1].vitesses_moyennes()[route]
        assert mesure == pytest.approx(vitesse, abs=0.005)

    def test_route_la_plus_congestionnee(self, simulation_reference):
        zones = simulation_reference[1].zones_congestion()
        assert zones[0]["route"] == "R7"
        assert zones[0]["tours_congestionnes"] == 52

    def test_resultat_identique_d_une_execution_a_l_autre(
        self, config_defaut_chemin, simulation_reference
    ):
        autre = Simulateur(config_defaut_chemin).lancer_simulation(60, 60)
        assert autre.resume() == simulation_reference[1].resume()


# --------------------------------------------------------------------------
# Anomalies corrigées (rapport/RAPPORT.md, section 3)
# --------------------------------------------------------------------------
def _vehicule_sur_route(longueur=10.0, limite=50, desiree=50):
    route = Route("R", longueur, limite, "A", "B")
    v = Vehicule("V", desiree, "B")
    route.ajouter_vehicule(v)
    return v


def _a01():
    Vehicule("", -5)


def _a02():
    _vehicule_sur_route().avancer(0)


def _a03():
    Vehicule("V").avancer(60)


def _a05():
    Vehicule("V").changer_de_route(None)


def _a07():
    Route("R", -1.0, 50, "A", "B")


def _a07b():
    Route("R", 1.0, 0, "A", "B")


def _a07c():
    Route("R", 1.0, 50, "A", "A")


def _a07d():
    Route("R", 1.0, 50, "A", "B", capacite=0)


def _a08():
    Route("R", 1.0, 50, "A", "B").ajouter_vehicule("pas un véhicule")


def _a09():
    Route("R", 1.0, 50, "A", "B").mettre_a_jour_vehicules(-1)


def _a10():
    reseau = ReseauRoutier()
    reseau.ajouter_intersection("A")
    reseau.ajouter_intersection("A")


def _a11():
    reseau = ReseauRoutier()
    reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
    reseau.ajouter_route(Route("R1", 1.0, 50, "B", "C"))


def _a12():
    Intersection("A", capacite_passage=0)


def _a13():
    ReseauRoutier.depuis_config({})


def _a14():
    ReseauRoutier().plus_court_chemin("X", "Y")


def _a15():
    ReseauRoutier().injecter_vehicule(Vehicule("V", 50, "B"), "inconnue")


def _a16():
    ReseauRoutier().mettre_a_jour(0)


def _a20():
    Analyseur().zones_congestion(seuil_occupation=1.5)


def _a22():
    export.export_csv(Analyseur(), None)


ANOMALIES_ERREUR = [
    ("01_vehicule_invalide", _a01, ValueError),
    ("02_delta_t_nul", _a02, ValueError),
    ("03_sans_route", _a03, RuntimeError),
    ("05_changer_de_route_none", _a05, TypeError),
    ("07_longueur_negative", _a07, ValueError),
    ("07_limite_nulle", _a07b, ValueError),
    ("07_origine_egale_destination", _a07c, ValueError),
    ("07_capacite_nulle", _a07d, ValueError),
    ("08_objet_non_vehicule", _a08, TypeError),
    ("09_delta_t_route", _a09, ValueError),
    ("10_intersection_en_double", _a10, ValueError),
    ("11_route_en_double", _a11, ValueError),
    ("12_capacite_passage_nulle", _a12, ValueError),
    ("13_config_vide", _a13, ValueError),
    ("14_intersection_inconnue", _a14, ValueError),
    ("15_route_inconnue", _a15, ValueError),
    ("16_delta_t_reseau", _a16, ValueError),
    ("20_seuil_hors_intervalle", _a20, ValueError),
    ("22_chemin_none", _a22, TypeError),
]


class TestAnomaliesCorrigees:
    @pytest.mark.parametrize(
        "fonction, erreur",
        [pytest.param(f, e, id=i) for i, f, e in ANOMALIES_ERREUR],
    )
    def test_erreur_explicite_au_lieu_d_un_comportement_fautif(
        self, fonction, erreur
    ):
        with pytest.raises(erreur):
            fonction()

    def test_anomalie_02_etat_inchange_apres_delta_t_invalide(self):
        v = _vehicule_sur_route()
        with pytest.raises(ValueError):
            v.avancer(-60)
        assert (v.position, v.temps_ecoule) == (0.0, 0.0)

    def test_anomalie_04_le_vehicule_ne_recule_jamais(self):
        v = _vehicule_sur_route()
        v.avancer(60)
        position = v.position
        v.avancer(60, limite_position=position - 0.5)
        assert v.position >= position
        assert v.vitesse >= 0

    def test_anomalie_06_vitesse_remise_a_zero_en_entrant_sur_une_route(self):
        r1 = Route("R1", 5.0, 80, "A", "B")
        r2 = Route("R2", 5.0, 30, "B", "C")
        v = Vehicule("V", 80, "C")
        r1.ajouter_vehicule(v)
        v.avancer(60)
        assert v.vitesse > 30
        v.changer_de_route(r2)
        assert v.vitesse == 0.0

    def test_anomalie_08_pas_de_doublon_dans_la_route(self):
        route = Route("R", 1.0, 50, "A", "B")
        v = Vehicule("V")
        route.ajouter_vehicule(v)
        route.ajouter_vehicule(v)
        assert route.vehicules.count(v) == 1

    def test_anomalie_08_vehicule_retire_de_l_ancienne_route(self):
        r1, r2 = Route("R1", 1.0, 50, "A", "B"), Route("R2", 1.0, 50, "B", "C")
        v = Vehicule("V")
        r1.ajouter_vehicule(v)
        r2.ajouter_vehicule(v)
        assert v not in r1.vehicules and v in r2.vehicules

    def test_anomalie_10_intersection_existante_garde_ses_routes(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        with pytest.raises(ValueError):
            reseau.ajouter_intersection("A")
        assert len(reseau.intersections["A"].routes_sortantes) == 1

    def test_anomalie_14_inatteignable_different_d_inconnu(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        reseau.ajouter_route(Route("R2", 1.0, 50, "C", "D"))
        assert reseau.plus_court_chemin("A", "D") is None  # inatteignable
        with pytest.raises(ValueError):  # inconnu : erreur, pas None
            reseau.plus_court_chemin("A", "Z")

    def test_anomalie_17_insertions_forcees_comptees(
        self, simulation_reference
    ):
        reseau = simulation_reference[0].reseau
        assert reseau.insertions_forcees > 0
        assert isinstance(reseau.insertions_forcees, int)

    def test_anomalie_17_sans_patience_aucun_depassement(
        self, config_defaut_chemin, monkeypatch
    ):
        monkeypatch.setattr(ReseauRoutier, "PATIENCE_S", float("inf"))
        simu = Simulateur(config_defaut_chemin)
        analyseur = simu.lancer_simulation(60, 60)
        assert simu.reseau.insertions_forcees == 0
        assert max(e["taux_occupation"] for e in analyseur.historique) <= 1.0

    def test_anomalie_18_etat_inchange_si_parametre_invalide(
        self, config_defaut_chemin
    ):
        simu = Simulateur(config_defaut_chemin)
        with pytest.raises(ValueError):
            simu.lancer_simulation(n_tours=5, delta_t=0)
        assert simu.tour_courant == 0 and simu.analyseur.historique == []

    def test_anomalie_21_csv_vide_cree_un_fichier(self, tmp_path):
        chemin = export.export_csv(Analyseur(), str(tmp_path / "vide.csv"))
        assert (tmp_path / "vide.csv").exists()
        assert chemin == str(tmp_path / "vide.csv")

    def test_anomalie_23_graphiques_historique_vide_sans_avertissement(
        self, tmp_path
    ):
        pytest.importorskip("matplotlib")
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            affichage.tracer_graphiques(Analyseur(), str(tmp_path / "g.png"))


class TestLimiteConnue:
    @pytest.mark.xfail(
        strict=True,
        reason="Limite connue (README) : la règle de patience peut dépasser "
        "la capacité d'une route (jusqu'à 110 %).",
    )
    def test_la_capacite_n_est_pas_toujours_respectee(
        self, simulation_reference
    ):
        _, analyseur = simulation_reference
        assert max(e["taux_occupation"] for e in analyseur.historique) <= 1.0
