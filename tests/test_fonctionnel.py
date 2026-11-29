"""Tests fonctionnels (boîte noire) : on vérifie les **règles annoncées** du
simulateur (README) à partir de la seule interface publique, sans regarder
l'implémentation.

Règles testées : vitesse plafonnée par la limite, ralentissement par la
congestion (100 % -> 20 %), aucun dépassement, écart minimal de 5 m, débit des
intersections, itinéraire le plus rapide, reproductibilité (graine), unités,
capacité par défaut (un véhicule tous les 7 m).
"""

import pytest

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.route import ECART_MIN, Route
from simulateur_trafic.models.vehicule import Vehicule

pytestmark = pytest.mark.functional


class TestVitesse:
    @pytest.mark.parametrize(
        "desiree, limite, attendue",
        [
            (30, 50, 30),  # conducteur lent : sa vitesse désirée
            (50, 50, 50),
            (120, 50, 50),  # conducteur rapide : plafonné par la limite
            (200, 90, 90),
        ],
    )
    def test_vitesse_plafonnee_par_la_limite(self, desiree, limite, attendue):
        route = Route("R", 10.0, limite, "A", "B")
        v = Vehicule("V", desiree, "B")
        route.ajouter_vehicule(v)
        v.avancer(60)
        assert v.vitesse == pytest.approx(attendue)

    def test_fixtures_parametree_et_chainees(
        self, vehicule_sur_route_limitee, limite_vitesse
    ):
        """Fixtures paramétrée + chaînées : 3 exécutions (30, 50, 90 km/h)."""
        vehicule_sur_route_limitee.avancer(60)
        assert vehicule_sur_route_limitee.vitesse == pytest.approx(
            limite_vitesse
        )

    @pytest.mark.parametrize(
        "vitesse_kmh, duree_s, distance_km",
        [(36, 100, 1.0), (60, 60, 1.0), (90, 40, 1.0), (50, 3600, 50.0)],
    )
    def test_unites_km_kmh_secondes(self, vitesse_kmh, duree_s, distance_km):
        route = Route("R", 100.0, 200, "A", "B")
        v = Vehicule("V", vitesse_kmh, "B")
        route.ajouter_vehicule(v)
        v.avancer(duree_s)
        assert v.position == pytest.approx(distance_km)


class TestCongestion:
    @staticmethod
    def _route_remplie(taux, capacite=20):
        route = Route("R", 2.0, 50, "A", "B", capacite=capacite)
        for i in range(round(taux * capacite)):
            route.ajouter_vehicule(Vehicule(f"V{i}", 50, "B"))
        return route

    @pytest.mark.parametrize(
        "taux, facteur_attendu",
        [(0.0, 1.0), (0.3, 1.0), (1.0, 0.2)],
    )
    def test_bornes_du_ralentissement(self, taux, facteur_attendu):
        assert self._route_remplie(taux).facteur_fluidite() == pytest.approx(
            facteur_attendu
        )

    def test_le_ralentissement_est_progressif(self):
        facteurs = [
            self._route_remplie(t / 10).facteur_fluidite() for t in range(11)
        ]
        assert facteurs == sorted(facteurs, reverse=True)
        assert min(facteurs) >= 0.2 and max(facteurs) <= 1.0

    def test_une_route_dense_va_moins_vite_qu_une_route_libre(self):
        libre, dense = self._route_remplie(0.1), self._route_remplie(0.9)
        v_libre = Vehicule("L", 50, "B")
        libre.ajouter_vehicule(v_libre)
        assert v_libre.vitesse_cible() > dense.vehicules[0].vitesse_cible()


class TestDepassementEtEcart:
    def _route_avec_deux_vehicules(self):
        route = Route("R", 5.0, 90, "A", "B", capacite=50)
        lent = Vehicule("lent", 20, "B")
        rapide = Vehicule("rapide", 90, "B")
        route.ajouter_vehicule(lent)
        lent.position = 0.1  # le lent est devant
        route.ajouter_vehicule(rapide)
        return route, lent, rapide

    def test_aucun_depassement(self):
        route, lent, rapide = self._route_avec_deux_vehicules()
        for _ in range(60):
            route.mettre_a_jour_vehicules(10)
            assert rapide.position <= lent.position

    def test_ecart_minimal_de_5_m_derriere_le_vehicule_precedent(self):
        route, lent, rapide = self._route_avec_deux_vehicules()
        for _ in range(60):
            route.mettre_a_jour_vehicules(10)
        assert lent.position - rapide.position >= ECART_MIN - 1e-9

    def test_l_ecart_minimal_vaut_5_m(self):
        assert ECART_MIN == pytest.approx(0.005)


class TestCapacite:
    @pytest.mark.parametrize(
        "longueur_km, capacite_attendue",
        [(0.7, 100), (1.4, 200), (0.007, 1), (0.001, 1)],
    )
    def test_capacite_par_defaut_un_vehicule_tous_les_7_m(
        self, longueur_km, capacite_attendue
    ):
        assert Route("R", longueur_km, 50, "A", "B").capacite == (
            capacite_attendue
        )

    def test_injection_refusee_si_l_entree_est_occupee(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        assert reseau.injecter_vehicule(Vehicule("V1", 50, "B"), "R1")
        assert not reseau.injecter_vehicule(Vehicule("V2", 50, "B"), "R1")

    def test_injection_refusee_si_destination_inatteignable(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
        reseau.ajouter_route(Route("R2", 1.0, 50, "C", "D"))
        assert not reseau.injecter_vehicule(Vehicule("V1", 50, "D"), "R1")


class TestItineraire:
    def test_chemin_le_plus_rapide_et_non_le_plus_court_en_noeuds(
        self, reseau_losange
    ):
        noms = [r.nom for r in reseau_losange.plus_court_chemin("A", "D")]
        assert noms == ["AB", "BD"]

    def test_depart_egal_arrivee_chemin_vide(self, reseau_losange):
        assert reseau_losange.plus_court_chemin("A", "A") == []

    def test_sens_interdit_destination_inatteignable(self, reseau_losange):
        assert reseau_losange.plus_court_chemin("D", "A") is None


class TestReproductibilite:
    def _config(self, graine):
        return {
            "routes": [
                {
                    "nom": "R1",
                    "origine": "A",
                    "destination": "B",
                    "longueur": 2,
                    "limite_vitesse": 50,
                },
                {
                    "nom": "R2",
                    "origine": "B",
                    "destination": "A",
                    "longueur": 2,
                    "limite_vitesse": 50,
                },
            ],
            "generation": {
                "nombre": 30,
                "etalement_tours": 10,
                "vitesse_desiree": [30, 80],
                "graine": graine,
            },
        }

    def _resume(self, ecrire_config, graine):
        simu = Simulateur(ecrire_config(self._config(graine)))
        return simu.lancer_simulation(30, 60).resume()

    def test_meme_graine_memes_resultats(self, ecrire_config):
        assert self._resume(ecrire_config, 7) == self._resume(ecrire_config, 7)

    def test_graine_differente_resultats_differents(self, ecrire_config):
        assert self._resume(ecrire_config, 7) != self._resume(ecrire_config, 8)
