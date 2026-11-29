"""Tests unitaires des modules out.export et out.affichage."""

import csv
import json

import pytest

from simulateur_trafic.core.analyseur import Analyseur
from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.models.vehicule import Vehicule
from simulateur_trafic.out import affichage, export


@pytest.fixture
def analyseur_rempli(reseau_simple):
    v = Vehicule("V1", 50, "C")
    reseau_simple.injecter_vehicule(v, "R1")
    a = Analyseur()
    for t in range(12):
        reseau_simple.mettre_a_jour(60)
        a.enregistrer(t, 60 * (t + 1), reseau_simple)
    return a


# ------------------------------------------------------------------ export
class TestExport:
    def test_export_csv(self, analyseur_rempli, tmp_path):
        chemin = export.export_csv(analyseur_rempli, str(tmp_path / "h.csv"))
        with open(chemin, encoding="utf-8", newline="") as f:
            lignes = list(csv.DictReader(f))
        assert len(lignes) == len(analyseur_rempli.historique) == 24
        assert set(lignes[0]) == set(analyseur_rempli.historique[0])

    def test_export_csv_historique_vide_cree_un_fichier_avec_en_tete(
        self, tmp_path
    ):
        chemin = export.export_csv(Analyseur(), str(tmp_path / "vide.csv"))
        with open(
            chemin, encoding="utf-8"
        ) as f:  # le chemin retourné doit exister
            en_tete = f.readline().strip().split(",")
        assert "route" in en_tete and "taux_occupation" in en_tete

    def test_export_json(self, analyseur_rempli, tmp_path):
        chemin = export.export_json(analyseur_rempli, str(tmp_path / "r.json"))
        with open(chemin, encoding="utf-8") as f:
            donnees = json.load(f)
        assert donnees["vehicules_arrives"] == 1
        assert "V1" in donnees["temps_parcours_s"]

    def test_export_json_analyseur_vide(self, tmp_path):
        chemin = export.export_json(Analyseur(), str(tmp_path / "r.json"))
        with open(chemin, encoding="utf-8") as f:
            assert json.load(f)["vehicules_arrives"] == 0

    def test_export_etat(self, reseau_simple, tmp_path):
        reseau_simple.injecter_vehicule(Vehicule("V1", 50, "C"), "R1")
        reseau_simple.mettre_a_jour(60)
        chemin = export.export_etat(
            reseau_simple, 1, str(tmp_path / "etat.json")
        )
        with open(chemin, encoding="utf-8") as f:
            etat = json.load(f)
        assert (
            etat["tour"] == 1
            and etat["en_circulation"] == 1
            and etat["arrives"] == 0
        )
        assert etat["routes"]["R1"]["vehicules"][0]["id"] == "V1"

    def test_creation_des_dossiers_manquants(self, analyseur_rempli, tmp_path):
        chemin = tmp_path / "a" / "b" / "c" / "h.csv"
        export.export_csv(analyseur_rempli, str(chemin))
        assert chemin.exists()

    def test_chemin_sans_dossier(
        self, analyseur_rempli, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        export.export_json(analyseur_rempli, "r.json")
        assert (tmp_path / "r.json").exists()

    def test_export_ecrase_le_fichier_existant(
        self, analyseur_rempli, tmp_path
    ):
        chemin = tmp_path / "h.csv"
        chemin.write_text("ancien contenu")
        export.export_csv(analyseur_rempli, str(chemin))
        assert "ancien" not in chemin.read_text()

    @pytest.mark.parametrize("chemin", ["", None])
    def test_chemin_invalide(self, analyseur_rempli, chemin):
        with pytest.raises((ValueError, TypeError, OSError)):
            export.export_json(analyseur_rempli, chemin)


# ------------------------------------------------------------------ affichage
class TestAffichage:
    def test_afficher_etat(self, reseau_simple, capsys):
        reseau_simple.injecter_vehicule(Vehicule("V1", 50, "C"), "R1")
        reseau_simple.mettre_a_jour(60)
        affichage.afficher_etat(1, 60, reseau_simple)
        sortie = capsys.readouterr().out
        assert "Tour 1" in sortie and "R1" in sortie and "R2" not in sortie

    def test_afficher_rapport_avec_et_sans_congestion(
        self, analyseur_rempli, capsys
    ):
        affichage.afficher_rapport(analyseur_rempli)
        assert "RAPPORT" in capsys.readouterr().out
        affichage.afficher_rapport(Analyseur())
        assert "Aucune zone de congestion" in capsys.readouterr().out

    def test_tracer_graphiques(self, tmp_path):
        pytest.importorskip("matplotlib")
        simu = Simulateur("data/config_reseau.json")
        a = simu.lancer_simulation(15, 60)
        chemin = affichage.tracer_graphiques(a, str(tmp_path / "g.png"))
        assert (tmp_path / "g.png").stat().st_size > 1000 and chemin.endswith(
            "g.png"
        )

    def test_tracer_graphiques_analyseur_vide(self, tmp_path):
        pytest.importorskip("matplotlib")
        affichage.tracer_graphiques(Analyseur(), str(tmp_path / "vide.png"))
        assert (tmp_path / "vide.png").exists()
