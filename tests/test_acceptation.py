"""Tests d'acceptation : le produit **tel que livré** (ligne de commande)
répond aux exigences de l'utilisateur, sans rien connaître du code.

Critères d'acceptation :

* A1 : ``python -m simulateur_trafic <config>`` se termine sans erreur et
  produit ``historique.csv``, ``resume.json``, ``graphiques.png`` et les
  états intermédiaires ;
* A2 : le rapport affiché contient les arrivées, les vitesses et les zones de
  congestion ;
* A3 : une configuration invalide ou absente donne un message clair, sans
  trace d'appels, et un code de sortie non nul ;
* A4 : l'aide (``--help``) décrit les options ;
* A5 : la simulation fournie s'exécute en moins de 30 secondes.
"""

import json
import os
import shutil
import subprocess
import sys
import time
from importlib.util import find_spec
from pathlib import Path

import pytest

pytestmark = pytest.mark.acceptance

RACINE = Path(__file__).resolve().parents[1]
HAS_MATPLOTLIB = find_spec("matplotlib") is not None


def lancer(*args, cwd):
    """Exécute ``python -m simulateur_trafic`` dans un processus séparé."""
    env = dict(os.environ, PYTHONPATH=str(RACINE / "src"), MPLBACKEND="Agg")
    return subprocess.run(
        [sys.executable, "-m", "simulateur_trafic", *map(str, args)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.fixture(scope="module")
def execution_nominale(tmp_path_factory, config_defaut_chemin):
    """Une exécution complète, partagée par les tests du module."""
    dossier = tmp_path_factory.mktemp("acceptation")
    debut = time.perf_counter()
    res = lancer(config_defaut_chemin, "--sortie", "sortie", cwd=dossier)
    return res, dossier / "sortie", time.perf_counter() - debut


class TestExecutionNominale:
    def test_a1_code_de_sortie_zero(self, execution_nominale):
        res, _, _ = execution_nominale
        assert res.returncode == 0, res.stderr

    def test_a1_fichiers_produits(self, execution_nominale):
        _, sortie, _ = execution_nominale
        assert (sortie / "historique.csv").stat().st_size > 0
        assert (sortie / "resume.json").stat().st_size > 0
        assert sorted(p.name for p in (sortie / "etats").iterdir()) == [
            "etat_tour_20.json",
            "etat_tour_40.json",
            "etat_tour_60.json",
        ]

    @pytest.mark.skipif(not HAS_MATPLOTLIB, reason="matplotlib absent")
    def test_a1_graphiques_produits(self, execution_nominale):
        _, sortie, _ = execution_nominale
        assert (sortie / "graphiques.png").stat().st_size > 1000

    def test_a2_rapport_affiche(self, execution_nominale):
        res, _, _ = execution_nominale
        assert "Zones de congestion" in res.stdout
        assert "Résultats écrits dans sortie/" in res.stdout

    def test_resume_conforme_aux_attentes(self, execution_nominale):
        _, sortie, _ = execution_nominale
        resume = json.loads((sortie / "resume.json").read_text("utf-8"))
        assert resume["vehicules_arrives"] == 178
        assert 20 < resume["vitesse_moyenne_globale_kmh"] < 50

    def test_a5_duree_inferieure_a_30_secondes(self, execution_nominale):
        _, _, duree = execution_nominale
        assert duree < 30


class TestErreursUtilisateur:
    def test_a3_fichier_introuvable(self, tmp_path):
        res = lancer("absent.json", cwd=tmp_path)
        assert res.returncode == 2
        assert "introuvable" in res.stderr
        assert "Traceback" not in res.stderr

    def test_a3_json_malforme(self, tmp_path):
        (tmp_path / "cassee.json").write_text("{ pas du json", "utf-8")
        res = lancer("cassee.json", cwd=tmp_path)
        assert res.returncode == 2
        assert "JSON malformé" in res.stderr
        assert "Traceback" not in res.stderr

    def test_a3_configuration_sans_routes(self, tmp_path):
        (tmp_path / "vide.json").write_text("{}", "utf-8")
        res = lancer("vide.json", cwd=tmp_path)
        assert res.returncode == 2
        assert "routes" in res.stderr

    @pytest.mark.parametrize("option", ["--tours", "--delta-t"])
    def test_a3_option_non_numerique_refusee_par_argparse(
        self, tmp_path, option
    ):
        res = lancer("x.json", option, "abc", cwd=tmp_path)
        assert res.returncode == 2
        assert "invalid" in res.stderr


def test_a4_aide_en_ligne_de_commande(tmp_path):
    res = lancer("--help", cwd=tmp_path)
    assert res.returncode == 0
    for option in ("--tours", "--delta-t", "--intervalle", "--sortie"):
        assert option in res.stdout


@pytest.mark.skipif(
    shutil.which("simulateur-trafic") is None,
    reason="package non installé (pip install -e .)",
)
def test_commande_installee_simulateur_trafic(tmp_path):
    res = subprocess.run(
        ["simulateur-trafic", "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert res.returncode == 0
