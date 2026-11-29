"""Tests unitaires du module models.route (classe Route)."""

import pytest

from simulateur_trafic.models.route import ECART_MIN, Route
from simulateur_trafic.models.vehicule import Vehicule


def route_type(capacite=10, longueur=1.0, limite=50):
    return Route("R", longueur, limite, "A", "B", capacite=capacite)


def remplir(route, n, position=0.5):
    vs = []
    for i in range(n):
        v = Vehicule(f"V{i}", 50, "B")
        route.ajouter_vehicule(v)
        v.position = position
        vs.append(v)
    return vs


# ------------------------------------------------------------------ cas
# nominaux
class TestNominal:
    def test_attributs(self):
        r = Route("R1", 2.5, 50, "A", "B", capacite=30)
        assert (r.nom, r.longueur, r.limite_vitesse) == ("R1", 2.5, 50)
        assert (r.origine, r.destination, r.capacite) == ("A", "B", 30)
        assert r.vehicules == []

    def test_capacite_par_defaut_un_vehicule_tous_les_7_m(self):
        assert Route("R", 1.4, 50, "A", "B").capacite == 200  # 1400 m / 7 m
        assert Route("R", 3.0, 50, "A", "B").capacite == int(3000 / 7)

    def test_taux_occupation(self):
        r = route_type(capacite=10)
        remplir(r, 3)
        assert r.taux_occupation() == pytest.approx(0.3)

    def test_temps_parcours_libre(self):
        assert Route(
            "R", 10, 50, "A", "B"
        ).temps_parcours_libre() == pytest.approx(0.2)

    def test_ajouter_et_retirer_vehicule(self):
        r = route_type()
        v = Vehicule("V1", 50, "B")
        r.ajouter_vehicule(v)
        assert v in r.vehicules and v.route is r and v.position == 0.0
        r.retirer_vehicule(v)
        assert v not in r.vehicules

    def test_retirer_vehicule_absent_est_sans_effet(self):
        r = route_type()
        r.retirer_vehicule(Vehicule("V1"))  # ne doit pas lever d'exception
        assert r.vehicules == []

    def test_entree_libre_route_vide(self):
        assert route_type().entree_libre() is True

    def test_mise_a_jour_fait_avancer_les_vehicules(self):
        r = route_type(longueur=10)
        v = Vehicule("V1", 50, "B")
        r.ajouter_vehicule(v)
        assert r.mettre_a_jour_vehicules(60) == []
        assert v.position == pytest.approx(50 * 60 / 3600)

    def test_mise_a_jour_retourne_les_vehicules_arrives_en_bout(self):
        r = route_type(longueur=0.1)
        v = Vehicule("V1", 50, "B")
        r.ajouter_vehicule(v)
        assert r.mettre_a_jour_vehicules(600) == [v]

    def test_repr(self):
        assert "R" in repr(route_type()) and "A->B" in repr(route_type())


# ------------------------------------------------------------------ cas
# limites
class TestLimites:
    def test_route_tres_courte_capacite_minimale_1(self):
        assert Route("R", 0.001, 50, "A", "B").capacite == 1

    def test_capacite_explicite_de_un(self):
        r = route_type(capacite=1)
        assert r.entree_libre() is True
        remplir(r, 1)
        assert r.est_pleine() and r.entree_libre() is False

    def test_facteur_fluidite_aux_bornes(self):
        r = route_type(capacite=10)
        assert r.facteur_fluidite() == 1.0  # 0 %
        remplir(r, 3)
        assert r.facteur_fluidite() == pytest.approx(1.0)  # 30 % : seuil
        remplir(r, 7)
        assert r.facteur_fluidite() == pytest.approx(0.2)  # 100 %

    def test_facteur_fluidite_plafonne_si_surcharge(self):
        r = route_type(capacite=2)
        remplir(r, 3)
        assert r.taux_occupation() > 1
        assert r.facteur_fluidite() == pytest.approx(0.2)

    def test_entree_bloquee_si_vehicule_trop_pres_du_depart(self):
        r = route_type()
        v = remplir(r, 1, position=ECART_MIN / 2)[0]
        assert r.entree_libre() is False
        v.position = ECART_MIN
        assert r.entree_libre() is True

    def test_est_pleine_exactement_a_la_capacite(self):
        r = route_type(capacite=3)
        remplir(r, 2)
        assert not r.est_pleine()
        remplir(r, 1)
        assert r.est_pleine()

    def test_mise_a_jour_sans_vehicule(self):
        assert route_type().mettre_a_jour_vehicules(60) == []

    def test_ajout_du_meme_vehicule_deux_fois_ne_le_duplique_pas(self):
        r = route_type()
        v = Vehicule("V1")
        r.ajouter_vehicule(v)
        r.ajouter_vehicule(v)
        assert r.vehicules.count(v) == 1


# ------------------------------------------------------------------ cas
# invalides
class TestInvalides:
    @pytest.mark.parametrize("longueur", [0, -1, float("nan"), float("inf")])
    def test_longueur_invalide(self, longueur):
        with pytest.raises(ValueError):
            Route("R", longueur, 50, "A", "B")

    @pytest.mark.parametrize("limite", [0, -50, float("nan")])
    def test_limite_vitesse_invalide(self, limite):
        with pytest.raises(ValueError):
            Route("R", 1, limite, "A", "B")

    @pytest.mark.parametrize("capacite", [0, -3, 2.5, "10", True])
    def test_capacite_invalide(self, capacite):
        with pytest.raises((ValueError, TypeError)):
            Route("R", 1, 50, "A", "B", capacite=capacite)

    @pytest.mark.parametrize("nom", ["", None])
    def test_nom_invalide(self, nom):
        with pytest.raises((ValueError, TypeError)):
            Route(nom, 1, 50, "A", "B")

    @pytest.mark.parametrize(
        "origine,destination", [("", "B"), ("A", ""), (None, "B"), ("A", None)]
    )
    def test_extremites_invalides(self, origine, destination):
        with pytest.raises((ValueError, TypeError)):
            Route("R", 1, 50, origine, destination)

    def test_route_boucle_origine_egale_destination(self):
        with pytest.raises(ValueError):
            Route("R", 1, 50, "A", "A")

    @pytest.mark.parametrize("dt", [0, -1])
    def test_mise_a_jour_delta_t_invalide(self, dt):
        r = route_type()
        remplir(r, 1)
        with pytest.raises(ValueError):
            r.mettre_a_jour_vehicules(dt)

    def test_ajouter_un_non_vehicule(self):
        with pytest.raises(TypeError):
            route_type().ajouter_vehicule("V1")


# ------------------------------------------------------------------ cohérence
class TestCoherence:
    def test_pas_de_depassement(self):
        r = Route("R", 10.0, 90, "A", "B", capacite=100)
        lent, rapide = Vehicule("lent", 10, "B"), Vehicule("rapide", 90, "B")
        r.ajouter_vehicule(lent)
        lent.position = 0.5
        r.ajouter_vehicule(rapide)
        for _ in range(30):
            r.mettre_a_jour_vehicules(60)
            assert rapide.position <= lent.position

    def test_ecart_minimal_respecte_entre_vehicules(self):
        r = Route("R", 10.0, 90, "A", "B", capacite=100)
        lent, rapide = Vehicule("lent", 10, "B"), Vehicule("rapide", 90, "B")
        r.ajouter_vehicule(lent)
        lent.position = 1.0
        r.ajouter_vehicule(rapide)
        for _ in range(40):
            r.mettre_a_jour_vehicules(60)
            assert lent.position - rapide.position >= ECART_MIN - 1e-9

    def test_seul_le_vehicule_de_tete_peut_arriver(self):
        r = route_type(longueur=0.1)
        remplir(r, 2, position=0.0)
        arrives = r.mettre_a_jour_vehicules(3600)
        assert len(arrives) == 1

    def test_vehicule_de_tete_bloque_reste_en_bout_et_est_re_signale(self):
        r = route_type(longueur=0.1)
        v = Vehicule("V1", 50, "B")
        r.ajouter_vehicule(v)
        for _ in range(3):
            assert r.mettre_a_jour_vehicules(600) == [v]
            assert v.position == pytest.approx(0.1)

    def test_taux_occupation_entre_0_et_1_sans_surcharge(self):
        r = route_type(capacite=5)
        for i in range(5):
            remplir(r, 1)
            assert 0.0 <= r.taux_occupation() <= 1.0 + 1e-9

    def test_facteur_fluidite_dans_l_intervalle(self):
        r = route_type(capacite=20)
        for _ in range(20):
            remplir(r, 1)
            assert 0.2 - 1e-9 <= r.facteur_fluidite() <= 1.0
