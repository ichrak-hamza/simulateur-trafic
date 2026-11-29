"""Tests unitaires du module models.reseau (Intersection et ReseauRoutier)."""

import pytest

from simulateur_trafic.models.reseau import Intersection, ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule


# ------------------------------------------------------------------
# Intersection
class TestIntersection:
    def test_nominal(self):
        i = Intersection("A", capacite_passage=2)
        assert i.peut_laisser_passer()
        i.enregistrer_passage()
        i.enregistrer_passage()
        assert not i.peut_laisser_passer()
        i.nouveau_tour()
        assert i.passages == 0 and i.peut_laisser_passer()

    @pytest.mark.parametrize("cap", [0, -1, 1.5, "3", None])
    def test_capacite_passage_invalide(self, cap):
        with pytest.raises((ValueError, TypeError)):
            Intersection("A", capacite_passage=cap)

    def test_nom_invalide(self):
        with pytest.raises((ValueError, TypeError)):
            Intersection("")


# ------------------------------------------------------------------
# construction
class TestConstruction:
    def test_ajouter_route_cree_les_intersections(self, reseau_simple):
        assert set(reseau_simple.intersections) == {"A", "B", "C"}
        assert [
            r.nom for r in reseau_simple.intersections["B"].routes_entrantes
        ] == ["R1"]
        assert [
            r.nom for r in reseau_simple.intersections["B"].routes_sortantes
        ] == ["R2"]

    def test_depuis_config(self):
        cfg = {
            "intersections": [{"nom": "A", "capacite_passage": 7}],
            "routes": [
                {
                    "nom": "R1",
                    "origine": "A",
                    "destination": "B",
                    "longueur": 2,
                    "limite_vitesse": 40,
                    "capacite": 5,
                }
            ],
        }
        reseau = ReseauRoutier.depuis_config(cfg)
        assert reseau.intersections["A"].capacite_passage == 7
        assert (
            reseau.intersections["B"].capacite_passage == 3
        )  # valeur par défaut
        assert reseau.routes["R1"].capacite == 5

    def test_depuis_config_intersection_declaree_avant_route_garde_routes(
        self,
    ):
        """Une intersection déclarée explicitement ne doit pas être écrasée par
        ajouter_route."""
        reseau = ReseauRoutier()
        reseau.ajouter_intersection("A", 5)
        reseau.ajouter_route(Route("R1", 1, 50, "A", "B"))
        assert reseau.intersections["A"].capacite_passage == 5
        assert len(reseau.intersections["A"].routes_sortantes) == 1

    def test_route_en_double_refusee(self, reseau_simple):
        with pytest.raises(ValueError):
            reseau_simple.ajouter_route(Route("R1", 1, 50, "A", "C"))
        assert len(reseau_simple.intersections["A"].routes_sortantes) == 1

    def test_intersection_en_double_refusee_et_sans_perte_de_routes(
        self, reseau_simple
    ):
        with pytest.raises(ValueError):
            reseau_simple.ajouter_intersection("B")
        assert len(reseau_simple.intersections["B"].routes_sortantes) == 1

    def test_ajouter_route_type_invalide(self):
        with pytest.raises(TypeError):
            ReseauRoutier().ajouter_route("R1")

    @pytest.mark.parametrize(
        "cfg", [{}, {"routes": "x"}, {"routes": [{"nom": "R1"}]}, None]
    )
    def test_depuis_config_invalide(self, cfg):
        with pytest.raises((ValueError, TypeError)):
            ReseauRoutier.depuis_config(cfg)


# ------------------------------------------------------------------ plus court
# chemin
class TestPlusCourtChemin:
    def test_nominal(self, reseau_simple):
        assert [r.nom for r in reseau_simple.plus_court_chemin("A", "C")] == [
            "R1",
            "R2",
        ]

    def test_inatteignable(self, reseau_simple):
        assert reseau_simple.plus_court_chemin("C", "A") is None

    def test_depart_egal_arrivee(self, reseau_simple):
        assert reseau_simple.plus_court_chemin("B", "B") == []

    def test_choisit_le_chemin_le_plus_rapide_pas_le_plus_court(self):
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("direct", 3.0, 30, "A", "C"))  # 0,10 h
        reseau.ajouter_route(Route("a1", 2.0, 90, "A", "B"))  # 0,022 h
        reseau.ajouter_route(Route("a2", 2.0, 90, "B", "C"))  # 0,022 h
        assert [r.nom for r in reseau.plus_court_chemin("A", "C")] == [
            "a1",
            "a2",
        ]

    @pytest.mark.parametrize("dep,arr", [("Z", "A"), ("A", "Z")])
    def test_intersection_inconnue(self, reseau_simple, dep, arr):
        with pytest.raises(ValueError):
            reseau_simple.plus_court_chemin(dep, arr)


# ------------------------------------------------------------------ injection
class TestInjection:
    def test_nominal(self, reseau_simple):
        v = Vehicule("V1", 50, "C")
        assert reseau_simple.injecter_vehicule(v, "R1") is True
        assert v in reseau_simple.routes["R1"].vehicules
        assert v in reseau_simple.vehicules_actifs
        assert [r.nom for r in v.itineraire] == ["R2"]

    def test_entree_occupee_retourne_false(self, reseau_simple):
        assert reseau_simple.injecter_vehicule(Vehicule("V1", 50, "C"), "R1")
        v2 = Vehicule("V2", 50, "C")
        assert reseau_simple.injecter_vehicule(v2, "R1") is False
        assert v2 not in reseau_simple.vehicules_actifs

    def test_destination_inatteignable_retourne_false(self, reseau_simple):
        assert (
            reseau_simple.injecter_vehicule(Vehicule("V1", 50, "A"), "R1")
            is False
        )

    def test_route_inconnue(self, reseau_simple):
        with pytest.raises(ValueError):
            reseau_simple.injecter_vehicule(Vehicule("V1", 50, "C"), "R99")

    def test_destination_inconnue(self, reseau_simple):
        with pytest.raises(ValueError):
            reseau_simple.injecter_vehicule(Vehicule("V1", 50, "Z"), "R1")

    def test_vehicule_deja_actif_refuse(self, reseau_simple):
        v = Vehicule("V1", 50, "C")
        reseau_simple.injecter_vehicule(v, "R1")
        with pytest.raises(ValueError):
            reseau_simple.injecter_vehicule(v, "R2")


# ------------------------------------------------------------------ mise à
# jour
class TestMiseAJour:
    def test_vehicule_arrive_a_destination(self, reseau_simple):
        v = Vehicule("V1", 50, "C")
        assert reseau_simple.injecter_vehicule(v, "R1")
        for _ in range(10):
            reseau_simple.mettre_a_jour(60)
        assert v.arrive and v in reseau_simple.vehicules_arrives
        assert reseau_simple.nombre_vehicules() == 0
        assert v.vitesse == 0.0

    def test_vehicule_destination_en_fin_de_premiere_route(
        self, reseau_simple
    ):
        v = Vehicule("V1", 50, "B")
        assert reseau_simple.injecter_vehicule(v, "R1")
        for _ in range(5):
            reseau_simple.mettre_a_jour(60)
        assert v.arrive

    def test_un_vehicule_n_avance_pas_deux_fois_par_pas(self, reseau_simple):
        v = Vehicule("V1", 3600, "C")  # très rapide mais plafonné à 50 km/h
        reseau_simple.injecter_vehicule(v, "R1")
        v.position = 0.99
        reseau_simple.mettre_a_jour(60)
        assert v.route.nom == "R2" and v.position == 0.0

    def test_intersection_limite_le_debit(self, reseau_simple):
        reseau_simple.intersections["B"].capacite_passage = 1
        for i in range(3):
            v = Vehicule(f"V{i}", 50, "C")
            reseau_simple.injecter_vehicule(v, "R1")
            v.position = 1.0 - 0.01 * i
        reseau_simple.mettre_a_jour(60)
        assert len(reseau_simple.routes["R2"].vehicules) == 1

    def test_vehicule_bloque_accumule_du_temps_d_attente(self, reseau_simple):
        reseau_simple.routes["R2"].capacite = 1
        bloqueur = Vehicule("B", 50, "C")
        reseau_simple.routes["R2"].ajouter_vehicule(bloqueur)
        reseau_simple.vehicules_actifs.append(bloqueur)
        bloqueur.position = 0.0
        v = Vehicule("V1", 50, "C")
        reseau_simple.injecter_vehicule(v, "R1")
        v.position = 1.0
        reseau_simple.mettre_a_jour(60)
        assert v.route.nom == "R1"
        assert v.temps_attente == 60 and v.attente_courante == 60

    def test_interblocage_est_resolu(self):
        """B->E et E->B pleines, chacune pleine de véhicules voulant aller sur
        l'autre."""
        reseau = ReseauRoutier()
        reseau.ajouter_route(Route("BE", 1.0, 30, "B", "E", capacite=3))
        reseau.ajouter_route(Route("EB", 1.0, 30, "E", "B", capacite=3))
        for nom, dest in (("BE", "B"), ("EB", "E")):
            for i in range(3):
                v = Vehicule(f"{nom}{i}", 30, dest)
                reseau.routes[nom].ajouter_vehicule(v)
                v.position = 1.0 - 0.01 * i
                v.itineraire = [reseau.routes["EB" if nom == "BE" else "BE"]]
                reseau.vehicules_actifs.append(v)
        for _ in range(60):
            reseau.mettre_a_jour(60)
        assert reseau.nombre_vehicules() == 0

    def test_insertion_forcee_apres_patience_est_comptabilisee(
        self, reseau_simple
    ):
        reseau_simple.routes["R2"].capacite = 1
        bloqueur = Vehicule("B", 50, "C")
        reseau_simple.routes["R2"].ajouter_vehicule(bloqueur)
        reseau_simple.vehicules_actifs.append(bloqueur)
        v = Vehicule("V1", 50, "C")
        reseau_simple.injecter_vehicule(v, "R1")
        v.position = 1.0
        v.attente_courante = ReseauRoutier.PATIENCE_S
        reseau_simple.mettre_a_jour(60)
        assert v.route.nom == "R2"
        assert reseau_simple.insertions_forcees == 1

    def test_sans_vehicule_ne_fait_rien(self, reseau_simple):
        reseau_simple.mettre_a_jour(60)
        assert reseau_simple.nombre_vehicules() == 0

    @pytest.mark.parametrize("dt", [0, -60])
    def test_delta_t_invalide(self, reseau_simple, dt):
        with pytest.raises(ValueError):
            reseau_simple.mettre_a_jour(dt)


# ------------------------------------------------------------------ cohérence
class TestCoherence:
    def test_conservation_des_vehicules(self, reseau_simple):
        total = 0
        for i in range(8):
            v = Vehicule(f"V{i}", 50, "C")
            if reseau_simple.injecter_vehicule(v, "R1"):
                total += 1
            reseau_simple.mettre_a_jour(60)
            en_route = sum(
                len(r.vehicules) for r in reseau_simple.routes.values()
            )
            assert en_route == reseau_simple.nombre_vehicules()
            assert (
                reseau_simple.nombre_vehicules()
                + len(reseau_simple.vehicules_arrives)
                == total
            )

    def test_un_vehicule_est_sur_une_seule_route(self, reseau_simple):
        for i in range(6):
            reseau_simple.injecter_vehicule(Vehicule(f"V{i}", 50, "C"), "R1")
            reseau_simple.mettre_a_jour(60)
            ids = [
                v.identifiant
                for r in reseau_simple.routes.values()
                for v in r.vehicules
            ]
            assert len(ids) == len(set(ids))

    def test_aucune_surcharge_en_trafic_fluide(self, reseau_simple):
        for i in range(10):
            reseau_simple.injecter_vehicule(Vehicule(f"V{i}", 50, "C"), "R1")
            reseau_simple.mettre_a_jour(30)
            for r in reseau_simple.routes.values():
                assert len(r.vehicules) <= r.capacite
        assert reseau_simple.insertions_forcees == 0
