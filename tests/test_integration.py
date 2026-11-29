"""Tests d'intégration : plusieurs composants fonctionnent ensemble.

Contrairement aux tests unitaires (un module isolé), on vérifie ici les
interactions : configuration JSON -> réseau -> véhicules -> intersections ->
analyseur -> exports.
"""

import csv
import json

import pytest

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule
from simulateur_trafic.out import affichage, export

pytestmark = pytest.mark.integration


class TestRouteVehiculeIntersection:
    def test_un_vehicule_change_de_route_a_l_intersection(self, reseau_simple):
        v = Vehicule("V1", 60, "C")
        assert reseau_simple.injecter_vehicule(v, "R1")
        for _ in range(3):
            reseau_simple.mettre_a_jour(60)
        # il a quitté R1, il est passé par B et circule (ou est arrivé) sur R2
        assert v not in reseau_simple.routes["R1"].vehicules
        assert v.arrive or v.route.nom == "R2"

    def test_le_debit_de_l_intersection_limite_les_passages(self):
        reseau = ReseauRoutier()
        reseau.ajouter_intersection("B", capacite_passage=1)
        reseau.ajouter_route(Route("R1", 0.05, 50, "A", "B", capacite=10))
        reseau.ajouter_route(Route("R2", 5.0, 50, "B", "C", capacite=50))
        vehicules = [Vehicule(f"V{i}", 50, "C") for i in range(3)]
        # 3 véhicules en tête de R1 avec un petit décalage
        for i, v in enumerate(vehicules):
            assert reseau.injecter_vehicule(v, "R1")
            reseau.mettre_a_jour(1)  # libère l'entrée pour le suivant
        passes_par_pas = []
        for _ in range(6):
            avant = len(reseau.routes["R2"].vehicules)
            reseau.mettre_a_jour(60)
            passes_par_pas.append(len(reseau.routes["R2"].vehicules) - avant)
        assert max(passes_par_pas) <= 1
        assert sum(passes_par_pas) == 3  # tous finissent par passer

    def test_itineraire_calcule_a_l_injection_est_suivi(self, reseau_losange):
        v = Vehicule("V1", 90, "D")
        assert reseau_losange.injecter_vehicule(v, "AB")
        assert [r.nom for r in v.itineraire] == ["BD"]

    def test_une_route_pleine_bloque_l_injection(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B", capacite=1))
        assert reseau.injecter_vehicule(Vehicule("V1", 50, "B"), "R1")
        assert not reseau.injecter_vehicule(Vehicule("V2", 50, "B"), "R1")


class TestPipelineComplet:
    """configuration JSON -> simulation -> analyse -> exports -> relecture."""

    def test_pipeline_de_bout_en_bout(self, config_defaut_chemin, tmp_path):
        simu = Simulateur(config_defaut_chemin)
        analyseur = simu.lancer_simulation(
            n_tours=30,
            delta_t=60,
            intervalle_affichage=10,
            dossier_export=str(tmp_path / "etats"),
        )
        csv_path = export.export_csv(analyseur, str(tmp_path / "h.csv"))
        json_path = export.export_json(analyseur, str(tmp_path / "r.json"))

        with open(csv_path, encoding="utf-8") as f:
            lignes = list(csv.DictReader(f))
        assert len(lignes) == 30 * len(simu.reseau.routes)

        with open(json_path, encoding="utf-8") as f:
            resume = json.load(f)
        assert resume["vehicules_arrives"] == len(analyseur.vehicules_arrives)

        etats = sorted(p.name for p in (tmp_path / "etats").iterdir())
        assert etats == [
            "etat_tour_10.json",
            "etat_tour_20.json",
            "etat_tour_30.json",
        ]

    def test_analyseur_coherent_avec_le_reseau(self, simulation_reference):
        simu, analyseur = simulation_reference
        assert analyseur.vehicules_arrives is simu.reseau.vehicules_arrives
        total = (
            len(simu.reseau.vehicules_arrives)
            + simu.reseau.nombre_vehicules()
            + len(simu.file_attente)
        )
        # aucun véhicule n'est perdu : arrivés + en route + en attente
        # d'injection + pas encore planifiés = total prévu
        reste_planning = len(simu.planning) - simu._indice_planning
        assert total + reste_planning == simu.total_vehicules

    def test_affichage_apres_simulation(self, simulation_reference, capsys):
        _, analyseur = simulation_reference
        affichage.afficher_rapport(analyseur)
        sortie = capsys.readouterr().out
        assert "Zones de congestion" in sortie

    def test_graphiques_apres_simulation(self, simulation_reference, tmp_path):
        pytest.importorskip("matplotlib")
        _, analyseur = simulation_reference
        fichier = affichage.tracer_graphiques(
            analyseur, str(tmp_path / "g.png")
        )
        assert (tmp_path / "g.png").stat().st_size > 1000
        assert fichier.endswith("g.png")

    def test_simulation_en_deux_fois_equivaut_a_une_fois(
        self, config_defaut_chemin
    ):
        en_une_fois = Simulateur(config_defaut_chemin)
        en_une_fois.lancer_simulation(40, 60)
        en_deux = Simulateur(config_defaut_chemin)
        en_deux.lancer_simulation(25, 60)
        en_deux.lancer_simulation(15, 60)
        assert en_une_fois.analyseur.resume() == en_deux.analyseur.resume()


class TestExportEtRelecture:
    def test_csv_relu_redonne_l_historique(
        self, simulation_reference, tmp_path
    ):
        _, analyseur = simulation_reference
        chemin = export.export_csv(analyseur, str(tmp_path / "h.csv"))
        with open(chemin, encoding="utf-8") as f:
            lues = list(csv.DictReader(f))
        assert len(lues) == len(analyseur.historique)
        assert lues[0]["route"] == analyseur.historique[0]["route"]
        assert float(lues[5]["taux_occupation"]) == pytest.approx(
            analyseur.historique[5]["taux_occupation"]
        )

    def test_analyseur_vide_puis_enregistre(self, reseau_simple, tmp_path):
        analyseur = Analyseur()
        export.export_csv(analyseur, str(tmp_path / "vide.csv"))
        reseau_simple.mettre_a_jour(60)
        analyseur.enregistrer(0, 60, reseau_simple)
        export.export_csv(analyseur, str(tmp_path / "plein.csv"))
        vide = (tmp_path / "vide.csv").read_text(encoding="utf-8").splitlines()
        plein = (
            (tmp_path / "plein.csv").read_text(encoding="utf-8").splitlines()
        )
        assert len(vide) == 1 and len(plein) == 3
