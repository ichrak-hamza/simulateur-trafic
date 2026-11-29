"""Version **unittest** de quelques tests (cours : « Présentation de
unittest »).

Le projet utilise surtout pytest (syntaxe plus légère, fixtures, markers),
mais pytest sait aussi exécuter les classes ``unittest.TestCase``. Ce fichier
illustre les points du cours : sous-classe de ``unittest.TestCase``, méthodes
préfixées par ``test``, ``setUp`` / ``tearDown`` et fonctions ``assert*``.

Exécution sans pytest :  ``python -m unittest -v tests.test_unittest_exemple``
"""

import unittest

from simulateur_trafic.exceptions import (
    SimulateurError,
    TypeInvalideError,
    ValeurInvalideError,
)
from simulateur_trafic.models.reseau import Intersection, ReseauRoutier
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule


class TestVehiculeUnittest(unittest.TestCase):
    def setUp(self):
        """Exécutée avant chaque test."""
        self.route = Route("R1", 1.0, 50, "A", "B", capacite=10)
        self.vehicule = Vehicule("V1", vitesse_desiree=36, destination="B")
        self.route.ajouter_vehicule(self.vehicule)

    def tearDown(self):
        """Exécutée après chaque test."""
        del self.vehicule
        del self.route

    def test_vehicule_enregistre_dans_la_route(self):
        self.assertIn(self.vehicule, self.route.vehicules)
        self.assertIs(self.vehicule.route, self.route)

    def test_avancer_calcule_la_bonne_distance(self):
        self.vehicule.avancer(100)  # 36 km/h = 10 m/s -> 1 km en 100 s
        self.assertAlmostEqual(self.vehicule.position, 1.0)
        self.assertEqual(self.vehicule.temps_ecoule, 100)

    def test_vehicule_en_bout_de_route(self):
        self.assertFalse(self.vehicule.avancer(10))
        self.assertTrue(self.vehicule.avancer(1000))

    def test_nouveau_vehicule_n_est_pas_arrive(self):
        self.assertFalse(self.vehicule.arrive)
        self.assertIsNone(Vehicule("V2").route)
        self.assertIsNotNone(self.vehicule.route)

    def test_types_et_valeurs_invalides(self):
        with self.assertRaises(ValeurInvalideError):
            self.vehicule.avancer(0)
        with self.assertRaises(TypeInvalideError):
            Vehicule("V3", vitesse_desiree="rapide")
        with self.assertRaises(ValueError):  # compatibilité ValueError
            Vehicule("")

    def test_exceptions_heritent_de_la_base(self):
        with self.assertRaises(SimulateurError):
            Vehicule("")
        self.assertIsInstance(ValeurInvalideError("x"), ValueError)
        self.assertNotIsInstance(ValeurInvalideError("x"), TypeError)


class TestIntersectionUnittest(unittest.TestCase):
    def setUp(self):
        self.carrefour = Intersection("A", capacite_passage=2)

    def test_debit_limite(self):
        self.assertTrue(self.carrefour.peut_laisser_passer())
        self.carrefour.enregistrer_passage()
        self.carrefour.enregistrer_passage()
        self.assertFalse(self.carrefour.peut_laisser_passer())

    def test_nouveau_tour_remet_le_compteur_a_zero(self):
        self.carrefour.enregistrer_passage()
        self.carrefour.nouveau_tour()
        self.assertEqual(self.carrefour.passages, 0)

    def test_reseau_refuse_les_doublons(self):
        reseau = ReseauRoutier()
        reseau.ajouter_intersection("A")
        with self.assertRaises(ValueError):
            reseau.ajouter_intersection("A")
        self.assertNotIn("Z", reseau.intersections)


if __name__ == "__main__":
    unittest.main()
