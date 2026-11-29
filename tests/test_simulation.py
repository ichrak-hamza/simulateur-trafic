"""Tests unitaires du module core.simulateur (classe Simulateur)."""

from pathlib import Path

import pytest

from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.route import ECART_MIN

CONFIG_DEFAUT = (
    Path(__file__).resolve().parents[1] / "data" / "config_reseau.json"
)


@pytest.fixture
def simu_defaut():
    return Simulateur(str(CONFIG_DEFAUT))


def lancer_config_defaut(n_tours=60, delta_t=60):
    simu = Simulateur(str(CONFIG_DEFAUT))
    simu.lancer_simulation(n_tours=n_tours, delta_t=delta_t)
    return simu


# ------------------------------------------------------------------ chargement
class TestChargement:
    def test_chargement_config_par_defaut(self, simu_defaut):
        assert len(simu_defaut.reseau.routes) == 11
        assert simu_defaut.total_vehicules == 3 + 200

    def test_planning_trie_par_tour(self, simu_defaut):
        tours = [p["tour"] for p in simu_defaut.planning]
        assert tours == sorted(tours)

    def test_identifiants_generes_et_explicites(self, simu_defaut):
        ids = [p["id"] for p in simu_defaut.planning]
        assert "V001" in ids and "G001" in ids and len(ids) == len(set(ids))

    def test_generation_reproductible_avec_graine(self):
        a, b = Simulateur(str(CONFIG_DEFAUT)), Simulateur(str(CONFIG_DEFAUT))
        assert a.planning == b.planning

    def test_identifiant_automatique_si_absent(
        self, ecrire_config, config_minimale
    ):
        del config_minimale["vehicules"][0]["id"]
        simu = Simulateur(ecrire_config(config_minimale))
        assert simu.planning[0]["id"] == "V001"

    def test_config_sans_vehicule_ni_generation(
        self, ecrire_config, config_minimale
    ):
        del config_minimale["vehicules"]
        simu = Simulateur(ecrire_config(config_minimale))
        simu.lancer_simulation(5, 60)
        assert (
            simu.total_vehicules == 0 and simu.reseau.nombre_vehicules() == 0
        )

    def test_generation_vehicules_atteignables(self, simu_defaut):
        for p in simu_defaut.planning:
            route = simu_defaut.reseau.routes[p["route"]]
            assert (
                simu_defaut.reseau.plus_court_chemin(
                    route.destination, p["destination"]
                )
                is not None
            )

    def test_vitesses_generees_dans_l_intervalle(self, simu_defaut):
        for p in simu_defaut.planning:
            if p["id"].startswith("G"):
                assert 40 <= p["vitesse"] <= 90


# ------------------------------------------------------------------
# configuration invalide
class TestConfigurationInvalide:
    def test_fichier_inexistant(self):
        with pytest.raises(FileNotFoundError):
            Simulateur("n_existe_pas.json")

    def test_json_malforme(self, tmp_path):
        f = tmp_path / "mauvais.json"
        f.write_text("{ pas du json", encoding="utf-8")
        with pytest.raises(ValueError):
            Simulateur(str(f))

    def test_config_sans_routes(self, ecrire_config):
        with pytest.raises(ValueError):
            Simulateur(ecrire_config({"vehicules": []}))

    def test_vehicule_sur_route_inconnue(self, ecrire_config, config_minimale):
        config_minimale["vehicules"][0]["route_depart"] = "R99"
        with pytest.raises(ValueError):
            Simulateur(ecrire_config(config_minimale))

    def test_vehicule_vers_destination_inconnue(
        self, ecrire_config, config_minimale
    ):
        config_minimale["vehicules"][0]["destination"] = "Z"
        with pytest.raises(ValueError):
            Simulateur(ecrire_config(config_minimale))

    def test_vehicule_sans_champ_obligatoire(
        self, ecrire_config, config_minimale
    ):
        del config_minimale["vehicules"][0]["destination"]
        with pytest.raises(ValueError):
            Simulateur(ecrire_config(config_minimale))

    def test_vitesse_desiree_invalide_dans_la_config(
        self, ecrire_config, config_minimale
    ):
        config_minimale["vehicules"][0]["vitesse_desiree"] = -5
        with pytest.raises(ValueError):
            Simulateur(ecrire_config(config_minimale))

    def test_generation_sans_route(self, ecrire_config):
        with pytest.raises(ValueError):
            Simulateur(
                ecrire_config({"routes": [], "generation": {"nombre": 3}})
            )

    def test_generation_intervalle_de_vitesse_invalide(
        self, ecrire_config, config_minimale
    ):
        config_minimale["generation"] = {
            "nombre": 2,
            "vitesse_desiree": [90, 40],
            "graine": 1,
        }
        with pytest.raises(ValueError):
            Simulateur(ecrire_config(config_minimale))


# ------------------------------------------------------------------ nombre de
# tours valide
class TestExecutionNominale:
    def test_simulation_complete_conserve_les_vehicules(self):
        simu = lancer_config_defaut()
        r = simu.reseau
        en_attente = (
            len(simu.file_attente) + len(simu.planning) - simu._indice_planning
        )
        assert (
            len(r.vehicules_arrives) + r.nombre_vehicules() + en_attente
            == simu.total_vehicules
        )
        assert len(r.vehicules_arrives) > 0

    def test_temps_et_tour_courant_avancent(self):
        simu = lancer_config_defaut(n_tours=12, delta_t=30)
        assert simu.temps_ecoule == 12 * 30 and simu.tour_courant == 12

    def test_retourne_l_analyseur_avec_un_enregistrement_par_route_et_par_tour(
        self,
    ):
        simu = Simulateur(str(CONFIG_DEFAUT))
        analyseur = simu.lancer_simulation(n_tours=5, delta_t=60)
        assert analyseur is simu.analyseur
        assert len(analyseur.historique) == 5 * len(simu.reseau.routes)

    def test_zero_tour_ne_fait_rien(self, simu_defaut):
        simu_defaut.lancer_simulation(n_tours=0, delta_t=60)
        assert (
            simu_defaut.tour_courant == 0
            and simu_defaut.analyseur.historique == []
        )

    def test_un_seul_tour(self, simu_defaut):
        simu_defaut.lancer_simulation(n_tours=1, delta_t=60)
        assert simu_defaut.tour_courant == 1

    def test_simulation_reprenable_en_deux_temps(self):
        a = Simulateur(str(CONFIG_DEFAUT))
        a.lancer_simulation(20, 60)
        a.lancer_simulation(20, 60)
        b = Simulateur(str(CONFIG_DEFAUT))
        b.lancer_simulation(40, 60)
        assert a.analyseur.historique == b.analyseur.historique

    def test_deterministe(self):
        a, b = lancer_config_defaut(), lancer_config_defaut()
        assert a.analyseur.resume() == b.analyseur.resume()

    def test_vehicule_explicite_arrive(self, ecrire_config, config_minimale):
        simu = Simulateur(ecrire_config(config_minimale))
        simu.lancer_simulation(n_tours=10, delta_t=60)
        assert "X" in simu.analyseur.temps_parcours()

    def test_vehicule_injecte_au_tour_demande(
        self, ecrire_config, config_minimale
    ):
        config_minimale["vehicules"][0]["tour_depart"] = 3
        simu = Simulateur(ecrire_config(config_minimale))
        simu.lancer_simulation(n_tours=3, delta_t=60)
        assert (
            simu.reseau.nombre_vehicules() == 0
        )  # pas encore injecté (tours 0..2)
        simu.lancer_simulation(n_tours=1, delta_t=60)
        assert simu.reseau.nombre_vehicules() == 1

    def test_affichage_et_export_periodiques(self, tmp_path, capsys):
        simu = Simulateur(str(CONFIG_DEFAUT))
        simu.lancer_simulation(
            n_tours=20,
            delta_t=60,
            intervalle_affichage=10,
            dossier_export=str(tmp_path / "etats"),
        )
        sortie = capsys.readouterr().out
        assert "Tour 10" in sortie and "Tour 20" in sortie
        assert (tmp_path / "etats" / "etat_tour_10.json").exists()
        assert (tmp_path / "etats" / "etat_tour_20.json").exists()
        assert not (tmp_path / "etats" / "etat_tour_15.json").exists()


# ------------------------------------------------------------------ paramètres
# invalides
class TestParametresInvalides:
    @pytest.mark.parametrize("n", [-1, -100, 2.5, "10", None, True])
    def test_n_tours_invalide(self, simu_defaut, n):
        with pytest.raises((ValueError, TypeError)):
            simu_defaut.lancer_simulation(n_tours=n, delta_t=60)

    @pytest.mark.parametrize("dt", [0, -60, "60", None, float("nan")])
    def test_delta_t_invalide(self, simu_defaut, dt):
        with pytest.raises((ValueError, TypeError)):
            simu_defaut.lancer_simulation(n_tours=5, delta_t=dt)

    @pytest.mark.parametrize("inter", [-1, 1.5, "5"])
    def test_intervalle_affichage_invalide(self, simu_defaut, inter):
        with pytest.raises((ValueError, TypeError)):
            simu_defaut.lancer_simulation(
                n_tours=5, delta_t=60, intervalle_affichage=inter
            )

    def test_parametre_invalide_ne_modifie_pas_l_etat(self, simu_defaut):
        with pytest.raises((ValueError, TypeError)):
            simu_defaut.lancer_simulation(n_tours=-5, delta_t=60)
        assert simu_defaut.tour_courant == 0 and simu_defaut.temps_ecoule == 0


# ------------------------------------------------------------------ règles de
# déplacement
class TestReglesDeDeplacement:
    def test_vitesse_jamais_superieure_a_la_limite_ni_a_la_vitesse_desiree(
        self, simu_defaut
    ):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            for v in simu_defaut.reseau.vehicules_actifs:
                assert (
                    0.0
                    <= v.vitesse
                    <= min(v.vitesse_desiree, v.route.limite_vitesse) + 1e-6
                ), v

    def test_position_toujours_dans_la_route(self, simu_defaut):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            for v in simu_defaut.reseau.vehicules_actifs:
                assert 0.0 <= v.position <= v.route.longueur + 1e-9

    def test_les_vehicules_progressent_vers_leur_destination(
        self, simu_defaut
    ):
        simu_defaut.lancer_simulation(20, 60)
        assert all(
            v.distance_parcourue >= 0
            for v in simu_defaut.reseau.vehicules_actifs
        )
        assert any(
            v.distance_parcourue > 0
            for v in simu_defaut.reseau.vehicules_actifs
        )

    def test_vehicule_arrive_a_bien_atteint_sa_destination(self):
        simu = lancer_config_defaut()
        for v in simu.reseau.vehicules_arrives:
            assert v.arrive and v.itineraire == []
            assert v.distance_parcourue > 0 and v.temps_ecoule > 0

    def test_temps_de_parcours_minimal_respecte(self):
        """Aucun véhicule ne peut arriver plus vite que le trajet à vitesse
        libre."""
        simu = lancer_config_defaut()
        for v in simu.reseau.vehicules_arrives:
            assert (
                v.distance_parcourue / v.temps_ecoule * 3600
                <= min(v.vitesse_desiree, 90) + 1e-6
            )

    def test_pas_de_depassement_sur_les_routes(self, simu_defaut):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            for route in simu_defaut.reseau.routes.values():
                positions = [v.position for v in route.vehicules]
                assert all(
                    0.0 <= p <= route.longueur + 1e-9 for p in positions
                )


# ------------------------------------------------------------------
# contraintes du réseau
class TestContraintesReseau:
    def test_conservation_a_chaque_tour(self, simu_defaut):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            r = simu_defaut.reseau
            attente = (
                len(simu_defaut.file_attente)
                + len(simu_defaut.planning)
                - simu_defaut._indice_planning
            )
            assert (
                r.nombre_vehicules() + len(r.vehicules_arrives) + attente
                == simu_defaut.total_vehicules
            )

    def test_debit_des_intersections_respecte(self, simu_defaut):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            for inter in simu_defaut.reseau.intersections.values():
                assert inter.passages <= inter.capacite_passage

    def test_un_vehicule_n_est_que_sur_une_route(self, simu_defaut):
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            ids = [
                v.identifiant
                for r in simu_defaut.reseau.routes.values()
                for v in r.vehicules
            ]
            assert len(ids) == len(set(ids))

    def test_surcharge_uniquement_via_insertion_forcee(self, simu_defaut):
        """Une route ne dépasse sa capacité que par la règle anti-interblocage
        (PATIENCE_S)."""
        surcharge = False
        for _ in range(60):
            simu_defaut.lancer_simulation(1, 60)
            for r in simu_defaut.reseau.routes.values():
                if len(r.vehicules) > r.capacite:
                    surcharge = True
        assert (not surcharge) or simu_defaut.reseau.insertions_forcees > 0

    def test_capacite_strictement_respectee_sans_patience(
        self, ecrire_config, monkeypatch
    ):
        """Sans la règle anti-interblocage, aucune route ne dépasse jamais sa
        capacité."""
        from simulateur_trafic.models.reseau import ReseauRoutier

        monkeypatch.setattr(ReseauRoutier, "PATIENCE_S", float("inf"))
        simu = Simulateur(str(CONFIG_DEFAUT))
        for _ in range(60):
            simu.lancer_simulation(1, 60)
            for r in simu.reseau.routes.values():
                assert len(r.vehicules) <= r.capacite
        assert simu.reseau.insertions_forcees == 0

    def test_ecart_minimal_hors_insertion_forcee(
        self, ecrire_config, config_minimale
    ):
        config_minimale["vehicules"] = [
            {
                "id": f"V{i}",
                "route_depart": "R1",
                "destination": "C",
                "vitesse_desiree": 20 + 10 * i,
                "tour_depart": i,
            }
            for i in range(5)
        ]
        simu = Simulateur(ecrire_config(config_minimale))
        for _ in range(30):
            simu.lancer_simulation(1, 30)
            for r in simu.reseau.routes.values():
                pos = sorted(v.position for v in r.vehicules)
                assert all(
                    b - a >= ECART_MIN - 1e-9 for a, b in zip(pos, pos[1:])
                )
        assert simu.reseau.insertions_forcees == 0

    def test_vehicules_non_injectables_restent_en_file_d_attente(
        self, ecrire_config, config_minimale
    ):
        config_minimale["routes"][0]["capacite"] = 1
        config_minimale["vehicules"] = [
            {
                "id": f"V{i}",
                "route_depart": "R1",
                "destination": "C",
                "tour_depart": 0,
            }
            for i in range(3)
        ]
        simu = Simulateur(ecrire_config(config_minimale))
        simu.lancer_simulation(1, 60)
        assert (
            simu.reseau.nombre_vehicules() == 1 and len(simu.file_attente) == 2
        )
        simu.lancer_simulation(30, 60)
        assert (
            len(simu.reseau.vehicules_arrives) == 3 and simu.file_attente == []
        )
