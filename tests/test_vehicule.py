"""Tests unitaires du module models.vehicule (classe Vehicule).

Organisation : cas nominaux, cas limites, cas invalides, cohérence avec les
règles du simulateur.
"""

import pytest

from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule


def creer_route(longueur=10.0, limite=50, capacite=100):
    return Route("R", longueur, limite, "A", "B", capacite=capacite)


def creer_vehicule_sur_route(route=None, vitesse_desiree=50, ident="V1"):
    route = route or creer_route()
    v = Vehicule(ident, vitesse_desiree=vitesse_desiree, destination="B")
    route.ajouter_vehicule(v)
    return v


# ------------------------------------------------------------------ cas
# nominaux
class TestNominal:
    def test_initialisation_valeurs_par_defaut(self):
        v = Vehicule("V1")
        assert v.identifiant == "V1"
        assert v.vitesse_desiree == 50.0
        assert v.position == 0.0 and v.vitesse == 0.0
        assert v.itineraire == [] and v.arrive is False
        assert v.distance_parcourue == 0.0 and v.temps_ecoule == 0.0
        assert v.temps_attente == 0.0 and v.attente_courante == 0.0

    def test_vitesse_cible_route_vide(self):
        v = creer_vehicule_sur_route(vitesse_desiree=40)
        assert v.vitesse_cible() == pytest.approx(40)

    def test_avancer_distance_correcte(self):
        v = creer_vehicule_sur_route(vitesse_desiree=36)  # 36 km/h = 10 m/s
        v.avancer(100)  # 100 s -> 1 km
        assert v.position == pytest.approx(1.0)
        assert v.vitesse == pytest.approx(36)
        assert v.distance_parcourue == pytest.approx(1.0)
        assert v.temps_ecoule == pytest.approx(100)

    def test_vehicule_respecte_la_limite_de_vitesse(self):
        v = creer_vehicule_sur_route(
            creer_route(limite=50), vitesse_desiree=120
        )
        v.avancer(60)
        assert v.position == pytest.approx(50 * 60 / 3600)

    def test_avancer_retourne_false_en_milieu_de_route(self):
        v = creer_vehicule_sur_route()
        assert v.avancer(60) is False

    def test_avancer_retourne_true_en_bout_de_route(self):
        v = creer_vehicule_sur_route(
            creer_route(longueur=0.1), vitesse_desiree=50
        )
        assert v.avancer(600) is True
        assert v.position == pytest.approx(0.1)

    def test_changer_de_route(self, reseau_simple):
        v = Vehicule("V1", 50, "C")
        reseau_simple.routes["R1"].ajouter_vehicule(v)
        v.changer_de_route(reseau_simple.routes["R2"])
        assert v not in reseau_simple.routes["R1"].vehicules
        assert v in reseau_simple.routes["R2"].vehicules
        assert v.route is reseau_simple.routes["R2"] and v.position == 0.0

    def test_changer_de_route_depuis_aucune_route(self):
        v = Vehicule("V1", 50, "B")
        route = creer_route()
        v.changer_de_route(route)
        assert v in route.vehicules and v.route is route

    def test_repr(self):
        v = creer_vehicule_sur_route(ident="V9")
        assert "V9" in repr(v) and "R" in repr(v)
        assert "None" in repr(Vehicule("V0"))


# ------------------------------------------------------------------ cas
# limites
class TestLimites:
    def test_limite_position_egale_a_la_position_aucun_mouvement(self):
        v = creer_vehicule_sur_route()
        v.avancer(60, limite_position=0.0)
        assert v.position == 0.0 and v.vitesse == 0.0

    def test_limite_position_inferieure_ne_fait_jamais_reculer(self):
        v = creer_vehicule_sur_route()
        v.position = 2.0
        v.avancer(60, limite_position=1.0)
        assert v.position >= 2.0
        assert v.vitesse >= 0.0 and v.distance_parcourue >= 0.0

    def test_vehicule_deja_en_bout_de_route_reste_en_bout(self):
        route = creer_route(longueur=1.0)
        v = creer_vehicule_sur_route(route)
        v.position = 1.0
        assert v.avancer(60) is True
        assert v.position == pytest.approx(1.0)

    def test_pas_de_temps_tres_grand_est_plafonne_a_la_longueur(self):
        v = creer_vehicule_sur_route(creer_route(longueur=1.0))
        v.avancer(10**6)
        assert v.position == pytest.approx(1.0)

    def test_pas_de_temps_tres_petit(self):
        v = creer_vehicule_sur_route()
        v.avancer(1e-3)
        assert 0 < v.position < 1e-4

    def test_vitesse_desiree_minimale(self):
        v = creer_vehicule_sur_route(vitesse_desiree=0.1)
        v.avancer(3600)
        assert v.position == pytest.approx(0.1)

    def test_route_saturee_vitesse_reduite_a_20_pourcent(self):
        route = creer_route(limite=50, capacite=2)
        v1 = creer_vehicule_sur_route(route, 50, "V1")
        creer_vehicule_sur_route(
            route, 50, "V2"
        )  # route pleine : occupation 100 %
        assert v1.vitesse_cible() == pytest.approx(50 * 0.2)


# ------------------------------------------------------------------ cas
# invalides
class TestInvalides:
    @pytest.mark.parametrize("ident", ["", "   ", None, 12])
    def test_identifiant_invalide(self, ident):
        with pytest.raises((ValueError, TypeError)):
            Vehicule(ident)

    @pytest.mark.parametrize(
        "vitesse", [0, -10, -0.1, float("nan"), float("inf")]
    )
    def test_vitesse_desiree_valeur_invalide(self, vitesse):
        with pytest.raises(ValueError):
            Vehicule("V1", vitesse_desiree=vitesse)

    @pytest.mark.parametrize("vitesse", ["50", None, True])
    def test_vitesse_desiree_type_invalide(self, vitesse):
        with pytest.raises((TypeError, ValueError)):
            Vehicule("V1", vitesse_desiree=vitesse)

    @pytest.mark.parametrize("dt", [0, -1, -60, float("nan")])
    def test_avancer_delta_t_invalide(self, dt):
        v = creer_vehicule_sur_route()
        with pytest.raises(ValueError):
            v.avancer(dt)

    def test_avancer_delta_t_de_mauvais_type(self):
        v = creer_vehicule_sur_route()
        with pytest.raises((TypeError, ValueError)):
            v.avancer("60")

    def test_avancer_sans_route(self):
        with pytest.raises(RuntimeError):
            Vehicule("V1").avancer(60)

    def test_vitesse_cible_sans_route(self):
        with pytest.raises(RuntimeError):
            Vehicule("V1").vitesse_cible()

    @pytest.mark.parametrize("route", [None, "R1", 42])
    def test_changer_de_route_cible_invalide(self, route):
        v = creer_vehicule_sur_route()
        with pytest.raises(TypeError):
            v.changer_de_route(route)

    def test_un_echec_de_validation_ne_modifie_pas_l_etat(self):
        v = creer_vehicule_sur_route()
        with pytest.raises(ValueError):
            v.avancer(-5)
        assert v.position == 0.0 and v.temps_ecoule == 0.0


# ------------------------------------------------------------------ cohérence
class TestCoherence:
    def test_la_position_ne_depasse_jamais_la_longueur(self):
        route = creer_route(longueur=0.5)
        v = creer_vehicule_sur_route(route, 90)
        for _ in range(100):
            v.avancer(37)
            assert 0.0 <= v.position <= route.longueur + 1e-9

    def test_la_position_est_monotone_croissante(self):
        v = creer_vehicule_sur_route()
        precedente = v.position
        for _ in range(50):
            v.avancer(30)
            assert v.position >= precedente
            precedente = v.position

    def test_distance_parcourue_egale_position_sur_une_route(self):
        v = creer_vehicule_sur_route()
        for _ in range(20):
            v.avancer(45)
        assert v.distance_parcourue == pytest.approx(v.position)

    def test_vitesse_cible_decroit_avec_l_occupation(self):
        route = creer_route(limite=60, capacite=10)
        v = creer_vehicule_sur_route(route, 60, "V0")
        vitesses = [v.vitesse_cible()]
        for i in range(1, 10):
            creer_vehicule_sur_route(route, 60, f"V{i}")
            vitesses.append(v.vitesse_cible())
        assert all(a >= b for a, b in zip(vitesses, vitesses[1:]))
        assert all(0.2 * 60 - 1e-9 <= x <= 60 + 1e-9 for x in vitesses)

    def test_vitesse_cible_jamais_superieure_a_la_limite(self):
        route = creer_route(limite=30)
        v = creer_vehicule_sur_route(route, vitesse_desiree=130)
        assert v.vitesse_cible() <= route.limite_vitesse

    def test_changement_de_route_remet_la_vitesse_a_zero(self, reseau_simple):
        """Un véhicule qui vient d'entrer n'a pas encore roulé sur la nouvelle
        route : il ne doit pas conserver la vitesse (potentiellement > limite)
        de la précédente."""
        r1, r2 = reseau_simple.routes["R1"], reseau_simple.routes["R2"]
        v = Vehicule("V1", 50, "C")
        r1.ajouter_vehicule(v)
        v.avancer(60)
        assert v.vitesse > 0
        v.changer_de_route(r2)
        assert v.vitesse == 0.0
