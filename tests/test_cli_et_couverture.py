"""Tests de la ligne de commande (en-processus) et des branches rares,
ajoutés pour la couverture (cours : « La couverture du code »)."""

import pytest

from simulateur_trafic import __main__ as cli
from simulateur_trafic.core.simulateur import Simulateur
from simulateur_trafic.exceptions import ConfigurationInvalideError
from simulateur_trafic.models.reseau import ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.out import affichage


class TestMain:
    def test_main_nominal(self, config_defaut_chemin, tmp_path, capsys):
        code = cli.main(
            [
                config_defaut_chemin,
                "--tours",
                "10",
                "--intervalle",
                "5",
                "--sortie",
                str(tmp_path / "s"),
            ]
        )
        assert code == 0
        assert (tmp_path / "s" / "resume.json").exists()
        assert "Zones de congestion" in capsys.readouterr().out

    def test_main_erreur_propre(self, capsys):
        assert cli.main(["introuvable.json"]) == 2
        assert "Erreur :" in capsys.readouterr().err

    def test_valeurs_par_defaut_du_parseur(self):
        args = cli.construire_parseur().parse_args([])
        assert (args.tours, args.delta_t, args.intervalle) == (60, 60, 20)
        assert args.config == "data/config_reseau.json"
        assert args.sortie == "resultats"

    def test_option_invalide_quitte_avec_le_code_2(self):
        with pytest.raises(SystemExit) as info:
            cli.main(["--tours", "abc"])
        assert info.value.code == 2


class TestBranchesRares:
    def test_tour_depart_mal_type(self, ecrire_config, config_minimale):
        config_minimale["vehicules"][0]["tour_depart"] = "x"
        with pytest.raises(ConfigurationInvalideError, match="X"):
            Simulateur(ecrire_config(config_minimale))

    def test_identifiants_en_double(self, ecrire_config, config_minimale):
        config_minimale["vehicules"].append(
            dict(config_minimale["vehicules"][0])
        )
        with pytest.raises(ConfigurationInvalideError, match="uniques"):
            Simulateur(ecrire_config(config_minimale))

    @pytest.mark.parametrize(
        "generation",
        [
            {"nombre": "x"},
            {"nombre": 2, "vitesse_desiree": [40]},
            {"nombre": 2, "vitesse_desiree": ["a", 50]},
        ],
    )
    def test_generation_invalide(
        self, ecrire_config, config_minimale, generation
    ):
        config_minimale["generation"] = generation
        with pytest.raises(ConfigurationInvalideError, match="generation"):
            Simulateur(ecrire_config(config_minimale))

    def test_dijkstra_ignore_les_entrees_perimees_de_la_file(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("AB_lent", 10.0, 10, "A", "B"))
        reseau.ajouter_route(Route("AC", 1.0, 100, "A", "C"))
        reseau.ajouter_route(Route("CB", 1.0, 100, "C", "B"))
        reseau.ajouter_route(Route("BD", 1.0, 100, "B", "D"))
        noms = [r.nom for r in reseau.plus_court_chemin("A", "D")]
        assert noms == ["AC", "CB", "BD"]

    def test_tracer_graphiques_afficher_true(self, tmp_path, monkeypatch):
        plt = pytest.importorskip("matplotlib.pyplot")
        appels = []
        monkeypatch.setattr(plt, "show", lambda: appels.append(1))
        from simulateur_trafic.core.analyseur import Analyseur

        affichage.tracer_graphiques(
            Analyseur(), str(tmp_path / "g.png"), afficher=True
        )
        assert appels == [1]
