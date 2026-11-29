"""Tests des feux de circulation (TP5).

Organisation : nominal, limites, invalides, cohérence pour ``TrafficLight``,
puis le comportement d'un véhicule face à un feu dans le réseau, et enfin la
non-régression (un réseau sans feu fonctionne comme avant).
"""

import math

import pytest

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.exceptions import (
    ConfigurationInvalideError,
    ElementInconnuError,
    TypeInvalideError,
    ValeurInvalideError,
)
from simulateur_trafic.models.reseau import Intersection, ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.traffic_lights import (
    ETATS,
    GREEN,
    ORANGE,
    RED,
    TrafficLight,
)
from simulateur_trafic.models.vehicule import Vehicule

# ----------------------------------------------------------------- fixtures


@pytest.fixture
def feu():
    """Feu valide : rouge 10 s, vert 8 s, orange 2 s (cycle de 20 s)."""
    return TrafficLight("F1", red_duration=10, green_duration=8,
                        orange_duration=2)


def feu_a_l_etat(etat, **durees):
    """Construit un feu placé dans l'état demandé (compteur à zéro)."""
    f = TrafficLight("F", **durees)
    while f.get_state() != etat:
        f.change_state()
    return f


def reseau_avec_feu(
    etat, red=10 ** 6, green=10 ** 6, orange=10 ** 6, longueur=0.1
):
    """Réseau A --R1--> B --R2--> C ; un feu à l'intersection B.

    Les durées sont très longues pour que le feu garde l'état demandé
    pendant le test, sauf si le test les modifie.
    """
    reseau = ReseauRoutier()
    reseau.ajouter_route(Route("R1", longueur, 50, "A", "B", capacite=20))
    reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C", capacite=20))
    f = feu_a_l_etat(etat, red_duration=red, green_duration=green,
                     orange_duration=orange)
    reseau.ajouter_feu("B", f)
    v = Vehicule("V1", 50, "C")
    assert reseau.injecter_vehicule(v, "R1") is True
    return reseau, f, v


# ------------------------------------------------------------------ nominal


class TestNominal:
    def test_creation_avec_parametres_valides(self, feu):
        assert feu.light_id == "F1"
        assert feu.state == RED
        assert (feu.red_duration, feu.green_duration,
                feu.orange_duration) == (10, 8, 2)
        assert feu.timer == 0.0

    def test_etats_possibles(self):
        assert set(ETATS) == {"RED", "GREEN", "ORANGE"}
        assert (TrafficLight.RED, TrafficLight.GREEN,
                TrafficLight.ORANGE) == (RED, GREEN, ORANGE)

    def test_cycle_complet_change_state(self, feu):
        etats = []
        for _ in range(6):
            feu.change_state()
            etats.append(feu.get_state())
        assert etats == [GREEN, ORANGE, RED, GREEN, ORANGE, RED]

    @pytest.mark.parametrize(
        "temps, etat, timer",
        [
            (0, RED, 0),          # rien ne se passe
            (9.9, RED, 9.9),      # durée du rouge pas encore atteinte
            (10, GREEN, 0),       # durée exactement atteinte
            (14, GREEN, 4),       # 4 s dans le vert
            (18, ORANGE, 0),      # fin du vert
            (19, ORANGE, 1),
            (20, RED, 0),         # cycle complet
        ],
    )
    def test_update_depuis_l_etat_initial(self, feu, temps, etat, timer):
        feu.update(temps)
        assert feu.get_state() == etat
        assert feu.timer == pytest.approx(timer)

    def test_update_en_plusieurs_fois(self, feu):
        for _ in range(5):
            feu.update(2)           # 10 s en tout : fin du rouge
        assert feu.get_state() == GREEN
        assert feu.timer == pytest.approx(0)

    @pytest.mark.parametrize(
        "etat, attendu",
        [(RED, False), (GREEN, True), (ORANGE, False)],
    )
    def test_can_pass_pour_les_trois_etats(self, etat, attendu):
        assert feu_a_l_etat(etat).can_pass() is attendu

    def test_reset(self, feu):
        feu.update(13)
        assert feu.get_state() == GREEN and feu.timer > 0
        feu.reset()
        assert feu.get_state() == RED
        assert feu.timer == 0.0

    def test_get_state(self, feu):
        assert feu.get_state() == feu.state == RED

    def test_repr(self, feu):
        assert "F1" in repr(feu) and "RED" in repr(feu)


# ------------------------------------------------------------------ limites


class TestLimites:
    def test_durees_tres_petites_acceptees(self):
        f = TrafficLight("F", 0.001, 0.001, 0.001)
        f.update(0.001)
        assert f.get_state() == GREEN

    def test_update_zero_ne_change_rien(self, feu):
        feu.update(0)
        assert (feu.get_state(), feu.timer) == (RED, 0.0)

    def test_surplus_de_temps_reporte_sur_l_etat_suivant(self, feu):
        feu.update(13)          # 10 s de rouge, puis 3 s de vert
        assert feu.get_state() == GREEN
        assert feu.timer == pytest.approx(3)

    def test_update_traverse_plusieurs_etats(self, feu):
        feu.update(19)          # rouge 10 + vert 8 + 1 s d'orange
        assert feu.get_state() == ORANGE
        assert feu.timer == pytest.approx(1)

    @pytest.mark.parametrize("cycles", [1, 3, 1000])
    def test_cycles_complets_ramenent_au_meme_etat(self, feu, cycles):
        feu.update(cycles * feu.cycle_duration())
        assert feu.get_state() == RED
        assert feu.timer == pytest.approx(0)

    def test_tres_grand_temps_est_instantane(self, feu):
        feu.update(1e15)        # ne doit pas boucler indéfiniment
        assert feu.get_state() in ETATS
        assert 0 <= feu.timer < 10

    def test_cycle_duration(self, feu):
        assert feu.cycle_duration() == 20


# ---------------------------------------------------------------- invalides


class TestInvalides:
    @pytest.mark.parametrize("valeur", [0, -1, -0.5, math.nan, math.inf])
    @pytest.mark.parametrize(
        "parametre", ["red_duration", "green_duration", "orange_duration"]
    )
    def test_duree_nulle_negative_ou_non_finie_rejetee(
        self, parametre, valeur
    ):
        with pytest.raises(ValueError):
            TrafficLight("F", **{parametre: valeur})

    @pytest.mark.parametrize(
        "parametre", ["red_duration", "green_duration", "orange_duration"]
    )
    @pytest.mark.parametrize("valeur", ["10", None, True, [5]])
    def test_duree_de_mauvais_type_rejetee(self, parametre, valeur):
        with pytest.raises(TypeError):
            TrafficLight("F", **{parametre: valeur})

    def test_duree_invalide_leve_valeur_invalide_error(self):
        with pytest.raises(ValeurInvalideError, match="red_duration"):
            TrafficLight("F", red_duration=-5)

    @pytest.mark.parametrize("identifiant", ["", "   "])
    def test_identifiant_vide_rejete(self, identifiant):
        with pytest.raises(ValueError):
            TrafficLight(identifiant)

    @pytest.mark.parametrize("identifiant", [None, 12])
    def test_identifiant_de_mauvais_type_rejete(self, identifiant):
        with pytest.raises(TypeError):
            TrafficLight(identifiant)

    @pytest.mark.parametrize("temps", [-1, -0.001, math.nan, math.inf])
    def test_update_temps_invalide_rejete(self, feu, temps):
        with pytest.raises(ValueError, match="elapsed_time"):
            feu.update(temps)

    @pytest.mark.parametrize("temps", ["5", None, True])
    def test_update_temps_de_mauvais_type_rejete(self, feu, temps):
        with pytest.raises(TypeError):
            feu.update(temps)

    def test_update_invalide_ne_modifie_pas_le_feu(self, feu):
        feu.update(4)
        with pytest.raises(ValueError):
            feu.update(-3)
        assert (feu.get_state(), feu.timer) == (RED, 4.0)


# ---------------------------------------------------------------- cohérence


class TestCoherence:
    def test_changement_d_etat_reinitialise_le_compteur(self, feu):
        feu.update(4)
        assert feu.timer == 4.0
        feu.change_state()
        assert feu.timer == 0.0

    def test_passage_automatique_reinitialise_le_compteur(self, feu):
        feu.update(10)
        assert feu.get_state() == GREEN
        assert feu.timer == 0.0

    @pytest.mark.parametrize("temps", [0, 1, 7.5, 10, 13, 19.9, 20, 47, 333])
    def test_etat_toujours_valide_et_timer_borne(self, feu, temps):
        feu.update(temps)
        assert feu.get_state() in ETATS
        assert 0 <= feu.timer < feu._duree_etat(feu.get_state())

    def test_un_seul_etat_autorise_le_passage(self, feu):
        autorises = []
        for _ in range(20):
            feu.update(1)
            autorises.append(feu.can_pass())
        assert sum(autorises) == 8          # 8 s de vert par cycle de 20 s

    def test_le_cycle_est_periodique(self, feu):
        etats = []
        for _ in range(40):
            etats.append(feu.get_state())
            feu.update(1)
        assert etats[:20] == etats[20:]

    def test_le_rouge_dure_exactement_sa_duree(self, feu):
        for seconde in range(10):
            assert feu.get_state() == RED, f"seconde {seconde}"
            feu.update(1)
        assert feu.get_state() == GREEN


# ---------------------------------------- feu associé à une intersection


class TestIntersectionAvecFeu:
    def test_intersection_sans_feu_laisse_passer(self):
        inter = Intersection("A")
        assert inter.feu is None
        assert inter.feu_autorise() is True
        assert inter.peut_laisser_passer() is True

    def test_associer_un_feu(self, feu):
        inter = Intersection("A")
        inter.associer_feu(feu)
        assert inter.feu is feu

    @pytest.mark.parametrize("pas_un_feu", [None, "F1", 3, object()])
    def test_associer_un_objet_qui_n_est_pas_un_feu(self, pas_un_feu):
        with pytest.raises(TypeInvalideError):
            Intersection("A").associer_feu(pas_un_feu)

    @pytest.mark.parametrize(
        "etat, passe", [(RED, False), (GREEN, True), (ORANGE, False)]
    )
    def test_peut_laisser_passer_suit_le_feu(self, etat, passe):
        inter = Intersection("A", capacite_passage=5)
        inter.associer_feu(feu_a_l_etat(etat))
        assert inter.peut_laisser_passer() is passe

    def test_le_debit_limite_aussi_quand_le_feu_est_vert(self):
        inter = Intersection("A", capacite_passage=1)
        inter.associer_feu(feu_a_l_etat(GREEN))
        inter.enregistrer_passage()
        assert inter.peut_laisser_passer() is False

    def test_ajouter_feu_intersection_inconnue(self, feu):
        reseau = ReseauRoutier()
        with pytest.raises(ElementInconnuError):
            reseau.ajouter_feu("Z", feu)

    def test_mettre_a_jour_avance_le_feu(self):
        reseau, f, _ = reseau_avec_feu(RED, red=100)
        reseau.mettre_a_jour(30)
        assert f.timer == pytest.approx(30)


# ----------------------------------- comportement d'un véhicule face au feu


class TestVehiculeFaceAuFeu:
    @pytest.mark.parametrize("etat", [RED, ORANGE])
    def test_le_vehicule_s_arrete_au_rouge_et_a_l_orange(self, etat):
        reseau, _, v = reseau_avec_feu(etat)
        for _ in range(5):
            reseau.mettre_a_jour(60)
        assert v.route.nom == "R1"                      # n'a pas traversé
        assert v.position == pytest.approx(v.route.longueur)
        assert v.vitesse == 0.0
        assert v.arrive is False
        assert v in reseau.vehicules_actifs

    def test_le_vehicule_passe_au_vert(self):
        reseau, _, v = reseau_avec_feu(GREEN)
        reseau.mettre_a_jour(60)
        assert v.route.nom == "R2"

    @pytest.mark.parametrize(
        "etat, route_attendue",
        [(RED, "R1"), (ORANGE, "R1"), (GREEN, "R2")],
    )
    def test_comportement_selon_l_etat(self, etat, route_attendue):
        reseau, _, v = reseau_avec_feu(etat)
        reseau.mettre_a_jour(60)
        assert v.route.nom == route_attendue

    def test_le_temps_d_attente_augmente_pendant_l_arret(self):
        reseau, _, v = reseau_avec_feu(RED)
        reseau.mettre_a_jour(60)    # le véhicule arrive au bout et attend
        avant = v.temps_attente
        reseau.mettre_a_jour(10)
        assert v.temps_attente == pytest.approx(avant + 10)

    def test_le_vehicule_reprend_quand_le_feu_passe_au_vert(self):
        # rouge de 100 s : à 60 s toujours rouge, à 120 s vert
        reseau, f, v = reseau_avec_feu(RED, red=100, green=100)
        reseau.mettre_a_jour(60)
        assert f.get_state() == RED and v.route.nom == "R1"
        reseau.mettre_a_jour(60)
        assert f.get_state() == GREEN
        assert v.route.nom == "R2"

    def test_le_vehicule_s_arrete_quand_le_feu_n_est_plus_vert(self):
        # vert 10 s seulement : le deuxième véhicule arrive trop tard
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 0.1, 50, "A", "B", capacite=20))
        reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C", capacite=20))
        f = TrafficLight("F", red_duration=100, green_duration=10,
                         orange_duration=100)
        f.change_state()                       # vert au départ
        reseau.ajouter_feu("B", f)
        v = Vehicule("V1", 50, "C")
        reseau.injecter_vehicule(v, "R1")
        reseau.mettre_a_jour(5)                # vert : 0,1 km pas encore fait
        assert v.route.nom == "R1"
        reseau.mettre_a_jour(20)               # le feu est passé à l'orange
        assert f.get_state() == ORANGE
        assert v.route.nom == "R1"             # arrivé au bout, arrêté

    def test_un_vehicule_en_attente_bloque_ceux_qui_le_suivent(self):
        reseau, _, v1 = reseau_avec_feu(RED, longueur=1.0)
        reseau.mettre_a_jour(30)               # v1 libère l'entrée de R1
        v2 = Vehicule("V2", 50, "C")
        assert reseau.injecter_vehicule(v2, "R1") is True
        for _ in range(60):
            reseau.mettre_a_jour(60)
        assert v1.route.nom == v2.route.nom == "R1"
        assert v1.position > v2.position           # file d'attente ordonnée
        assert v1.position - v2.position >= 0.005 - 1e-9

    def test_la_patience_ne_force_pas_un_feu_rouge(self):
        reseau, _, v = reseau_avec_feu(RED, red=10 ** 6)
        for _ in range(30):                    # 1800 s >> PATIENCE_S
            reseau.mettre_a_jour(60)
        assert v.attente_courante > reseau.PATIENCE_S
        assert v.route.nom == "R1"
        assert reseau.insertions_forcees == 0

    def test_arrivee_a_destination_non_bloquee_par_le_feu(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 0.1, 50, "A", "B"))
        reseau.ajouter_feu("B", feu_a_l_etat(RED, red_duration=1000))
        v = Vehicule("V1", 50, "B")
        reseau.injecter_vehicule(v, "R1")
        reseau.mettre_a_jour(60)
        assert v.arrive is True

    def test_deux_feux_independants(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 0.1, 50, "A", "B"))
        reseau.ajouter_route(Route("R2", 0.1, 50, "B", "C"))
        reseau.ajouter_route(Route("R3", 1.0, 50, "C", "D"))
        reseau.ajouter_feu("B", feu_a_l_etat(GREEN, green_duration=1000))
        reseau.ajouter_feu("C", feu_a_l_etat(RED, red_duration=1000))
        v = Vehicule("V1", 50, "D")
        reseau.injecter_vehicule(v, "R1")
        for _ in range(5):
            reseau.mettre_a_jour(60)
        assert v.route.nom == "R2"      # passé en B (vert), bloqué en C


# --------------------------------------------------------- configuration


class TestConfigurationDesFeux:
    CONFIG = {
        "intersections": [
            {"nom": "B", "capacite_passage": 2,
             "feu": {"red_duration": 20, "green_duration": 15,
                     "orange_duration": 3, "light_id": "FB"}},
            {"nom": "A"},
        ],
        "routes": [
            {"nom": "R1", "origine": "A", "destination": "B",
             "longueur": 1, "limite_vitesse": 50},
        ],
    }

    def test_feu_construit_depuis_la_configuration(self):
        reseau = ReseauRoutier.depuis_config(self.CONFIG)
        feu = reseau.intersections["B"].feu
        assert feu.light_id == "FB"
        assert (feu.red_duration, feu.green_duration,
                feu.orange_duration) == (20, 15, 3)
        assert feu.get_state() == RED
        assert reseau.intersections["A"].feu is None

    def test_identifiant_par_defaut(self):
        cfg = {
            "intersections": [
                {"nom": "B", "feu": {"red_duration": 5, "green_duration": 5,
                                     "orange_duration": 1}}],
            "routes": self.CONFIG["routes"],
        }
        assert ReseauRoutier.depuis_config(cfg).intersections[
            "B"].feu.light_id == "F-B"

    @pytest.mark.parametrize(
        "feu_cfg",
        [
            {"red_duration": 5, "green_duration": 5},          # orange absente
            "rouge",                                            # pas un objet
            [1, 2, 3],
        ],
    )
    def test_feu_mal_forme_rejete(self, feu_cfg):
        cfg = {
            "intersections": [{"nom": "B", "feu": feu_cfg}],
            "routes": self.CONFIG["routes"],
        }
        with pytest.raises(ConfigurationInvalideError):
            ReseauRoutier.depuis_config(cfg)

    def test_duree_invalide_dans_la_configuration(self):
        cfg = {
            "intersections": [
                {"nom": "B", "feu": {"red_duration": 0, "green_duration": 5,
                                     "orange_duration": 1}}],
            "routes": self.CONFIG["routes"],
        }
        with pytest.raises(ValueError):
            ReseauRoutier.depuis_config(cfg)

    def test_simulation_complete_avec_feux(self, ecrire_config):
        cfg = {
            "intersections": [
                {"nom": "B", "feu": {"red_duration": 60,
                                     "green_duration": 60,
                                     "orange_duration": 10}}],
            "routes": [
                {"nom": "R1", "origine": "A", "destination": "B",
                 "longueur": 0.5, "limite_vitesse": 50},
                {"nom": "R2", "origine": "B", "destination": "C",
                 "longueur": 0.5, "limite_vitesse": 50},
            ],
            "vehicules": [
                {"id": "V1", "route_depart": "R1", "destination": "C",
                 "tour_depart": 0}],
        }
        simu = Simulateur(ecrire_config(cfg))
        simu.lancer_simulation(n_tours=60, delta_t=10)
        v = simu.reseau.vehicules_arrives[0]
        assert v.identifiant == "V1"
        # le feu démarre au rouge (60 s) : le véhicule a forcément attendu
        assert v.temps_attente > 0


# ------------------------------------------------------- non-régression


class TestNonRegression:
    def test_reseau_sans_feu_inchange(self, reseau_simple):
        v = Vehicule("V1", 50, "C")
        assert reseau_simple.injecter_vehicule(v, "R1") is True
        for _ in range(10):
            reseau_simple.mettre_a_jour(60)
        assert v.arrive is True

    def test_un_feu_vert_permanent_equivaut_a_l_absence_de_feu(self):
        def lancer(avec_feu):
            reseau = ReseauRoutier()
            reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
            reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C"))
            if avec_feu:
                f = TrafficLight("F", 1, 10 ** 9, 1)
                f.change_state()                     # vert quasi permanent
                reseau.ajouter_feu("B", f)
            v = Vehicule("V1", 50, "C")
            reseau.injecter_vehicule(v, "R1")
            for _ in range(20):
                reseau.mettre_a_jour(30)
            return v.arrive, round(v.temps_ecoule, 6)

        assert lancer(True) == lancer(False)


class TestConfigurationDuProjet:
    def test_config_feux_du_projet_ralentit_le_trafic(self):
        """data/config_feux.json = config de référence + 2 feux : la
        simulation s'exécute et les véhicules attendent davantage."""
        from pathlib import Path

        racine = Path(__file__).resolve().parent.parent
        avec = Simulateur(str(racine / "data" / "config_feux.json"))
        sans = Simulateur(str(racine / "data" / "config_reseau.json"))
        assert avec.reseau.intersections["B"].feu.light_id == "F-B"
        assert avec.reseau.intersections["D"].feu.light_id == "F-D"
        assert sans.reseau.intersections["B"].feu is None
        avec.lancer_simulation(n_tours=60, delta_t=60)
        sans.lancer_simulation(n_tours=60, delta_t=60)

        def attente(simu):
            tous = (simu.reseau.vehicules_arrives
                    + simu.reseau.vehicules_actifs)
            return sum(v.temps_attente for v in tous)

        assert attente(avec) > attente(sans)
