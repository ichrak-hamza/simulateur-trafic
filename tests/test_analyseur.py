"""Tests unitaires du module core.analyseur (classe Analyseur)."""

import pytest

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.models.vehicule import Vehicule


def ajouter(route, n, vitesse=0.0, desiree=50):
    for i in range(n):
        v = Vehicule(f"{route.nom}-{len(route.vehicules)}", desiree, "C")
        route.ajouter_vehicule(v)
        v.vitesse = vitesse


# ------------------------------------------------------------------ nominal
class TestNominal:
    def test_enregistrer_une_ligne_par_route(self, reseau_simple):
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert len(a.historique) == 2
        assert {e["route"] for e in a.historique} == {"R1", "R2"}
        assert set(a.historique[0]) == {
            "tour",
            "temps_s",
            "route",
            "limite_vitesse",
            "vitesse_libre",
            "nb_vehicules",
            "vitesse_moyenne",
            "taux_occupation",
        }

    def test_valeurs_enregistrees(self, reseau_simple):
        ajouter(reseau_simple.routes["R1"], 2, vitesse=40, desiree=70)
        a = Analyseur()
        a.enregistrer(3, 240, reseau_simple)
        e = next(x for x in a.historique if x["route"] == "R1")
        assert (
            e["tour"] == 3 and e["temps_s"] == 240 and e["nb_vehicules"] == 2
        )
        assert e["vitesse_moyenne"] == pytest.approx(40)
        assert e["vitesse_libre"] == pytest.approx(
            50
        )  # 70 plafonnée à la limite de 50
        assert e["taux_occupation"] == pytest.approx(2 / 20)

    def test_vitesses_moyennes_par_route(self, reseau_simple):
        ajouter(reseau_simple.routes["R1"], 1, vitesse=30)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        ajouter(
            reseau_simple.routes["R1"], 1, vitesse=50
        )  # moyenne du 2e pas : 40
        a.enregistrer(1, 120, reseau_simple)
        assert a.vitesses_moyennes() == {
            "R1": pytest.approx(35)
        }  # R2 n'a jamais eu de véhicule

    def test_vitesse_moyenne_globale(self, reseau_simple):
        ajouter(reseau_simple.routes["R1"], 1, vitesse=20)
        ajouter(reseau_simple.routes["R2"], 1, vitesse=40)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert a.vitesse_moyenne_globale() == pytest.approx(30)

    def test_temps_parcours_et_moyenne(self, reseau_simple):
        a = Analyseur()
        for ident, t in (("A", 100.0), ("B", 300.0)):
            v = Vehicule(ident)
            v.temps_ecoule = t
            reseau_simple.vehicules_arrives.append(v)
        a.enregistrer(0, 60, reseau_simple)
        assert a.temps_parcours() == {"A": 100.0, "B": 300.0}
        assert a.temps_parcours_moyen() == pytest.approx(200.0)

    def test_resume_contient_les_cles_attendues(self, reseau_simple):
        assert set(Analyseur().resume()) == {
            "vehicules_arrives",
            "vitesse_moyenne_globale_kmh",
            "temps_parcours_moyen_s",
            "vitesses_moyennes_par_route",
            "zones_congestion",
        }


# ------------------------------------------------------------------ limites
class TestLimites:
    def test_analyseur_vide(self):
        a = Analyseur()
        assert (
            a.vitesses_moyennes() == {} and a.vitesse_moyenne_globale() == 0.0
        )
        assert a.zones_congestion() == [] and a.temps_parcours() == {}
        assert a.temps_parcours_moyen() == 0.0

    def test_route_sans_vehicule_vitesse_zero_et_pas_de_division_par_zero(
        self, reseau_simple
    ):
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert all(
            e["vitesse_moyenne"] == 0.0 and e["vitesse_libre"] == 0.0
            for e in a.historique
        )

    def test_occupation_exactement_au_seuil_est_congestionnee(
        self, reseau_simple
    ):
        route = reseau_simple.routes["R1"]
        route.capacite = 10
        ajouter(route, 7, vitesse=50)  # 70 %, vitesse normale
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert [
            z["route"] for z in a.zones_congestion(seuil_occupation=0.7)
        ] == ["R1"]

    def test_occupation_juste_sous_le_seuil_non_congestionnee(
        self, reseau_simple
    ):
        route = reseau_simple.routes["R1"]
        route.capacite = 10
        ajouter(route, 6, vitesse=50)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert a.zones_congestion(seuil_occupation=0.7) == []

    def test_vitesse_exactement_au_seuil_non_congestionnee(
        self, reseau_simple
    ):
        ajouter(
            reseau_simple.routes["R1"], 1, vitesse=25, desiree=50
        )  # 50 % de la vitesse libre
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert a.zones_congestion(seuil_vitesse=0.5) == []

    def test_conducteur_lent_n_est_pas_un_embouteillage(self, reseau_simple):
        ajouter(
            reseau_simple.routes["R1"], 1, vitesse=10, desiree=10
        )  # il roule à sa vitesse désirée
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert a.zones_congestion() == []

    def test_vehicules_arrives_est_synchronise_avec_le_reseau(
        self, reseau_simple
    ):
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        v = Vehicule("Z")
        reseau_simple.vehicules_arrives.append(v)
        a.enregistrer(1, 120, reseau_simple)
        assert a.vehicules_arrives == [v]


# ------------------------------------------------------------------ invalides
class TestInvalides:
    @pytest.mark.parametrize("seuil", [0, -0.1, 1.5, "0.7", None])
    def test_seuil_occupation_invalide(self, seuil):
        with pytest.raises((ValueError, TypeError)):
            Analyseur().zones_congestion(seuil_occupation=seuil)

    @pytest.mark.parametrize("seuil", [0, -0.1, 1.5, "0.5", None])
    def test_seuil_vitesse_invalide(self, seuil):
        with pytest.raises((ValueError, TypeError)):
            Analyseur().zones_congestion(seuil_vitesse=seuil)

    def test_enregistrer_reseau_invalide(self):
        with pytest.raises((AttributeError, TypeError)):
            Analyseur().enregistrer(0, 60, None)


# ------------------------------------------------------------------ cohérence
class TestCoherence:
    def test_detecte_la_congestion(self, reseau_simple):
        route = reseau_simple.routes["R1"]
        route.capacite = 4
        ajouter(route, 4, vitesse=0)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        zones = a.zones_congestion()
        assert (
            zones
            and zones[0]["route"] == "R1"
            and zones[0]["occupation_max"] == pytest.approx(1.0)
        )

    def test_zones_triees_de_la_plus_touchee_a_la_moins_touchee(
        self, reseau_simple
    ):
        for r in reseau_simple.routes.values():
            r.capacite = 2
        ajouter(reseau_simple.routes["R1"], 2, vitesse=0)
        ajouter(reseau_simple.routes["R2"], 2, vitesse=0)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        reseau_simple.routes["R2"].vehicules.clear()
        a.enregistrer(1, 120, reseau_simple)
        zones = a.zones_congestion()
        assert [z["route"] for z in zones] == ["R1", "R2"]
        assert (
            zones[0]["tours_congestionnes"] == 2
            and zones[1]["tours_congestionnes"] == 1
        )

    def test_moyenne_globale_comprise_entre_min_et_max(self, reseau_simple):
        ajouter(reseau_simple.routes["R1"], 1, vitesse=10)
        ajouter(reseau_simple.routes["R2"], 1, vitesse=45)
        a = Analyseur()
        a.enregistrer(0, 60, reseau_simple)
        assert 10 <= a.vitesse_moyenne_globale() <= 45
