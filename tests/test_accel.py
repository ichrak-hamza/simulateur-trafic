"""Noyaux accélérés (Python, Numba, Cython) : mêmes résultats que le modèle."""

import numpy as np
import pytest

from simulateur_trafic.accel import DISPONIBLES
from simulateur_trafic.models.route import Route
from simulateur_trafic.models.vehicule import Vehicule

NOMS = sorted(DISPONIBLES)


def _reference(positions, desirees, longueur, limite, delta_t):
    """Résultat du modèle objet (Route.mettre_a_jour_vehicules)."""
    route = Route("R", longueur, limite, "A", "B")
    vehicules = []
    for i, (p, vd) in enumerate(zip(positions, desirees)):
        v = Vehicule(f"V{i}", vd)
        route.ajouter_vehicule(v)
        v.position = p
        vehicules.append(v)
    cibles = np.array([v.vitesse_cible() for v in vehicules])
    arrives = route.mettre_a_jour_vehicules(delta_t)
    return cibles, np.array([v.position for v in vehicules]), len(arrives)


@pytest.mark.parametrize("nom", NOMS)
@pytest.mark.parametrize(
    "positions, desirees, delta_t",
    [
        ([0.5, 0.1], [40, 40], 10),                  # nominal
        ([0.99, 0.5, 0.2], [60, 80, 50], 60),         # tête en bout de route
        ([0.3, 0.295, 0.29], [90, 90, 90], 30),       # file serrée, écart min
        ([0.0], [50], 1),                             # un seul véhicule
        ([], [], 5),                                  # file vide
    ],
)
def test_noyau_identique_au_modele(nom, positions, desirees, delta_t):
    cibles, attendu, n_arrives = _reference(
        positions, desirees, 1.0, 50, delta_t
    )
    pos = np.array(positions, dtype=float)
    obtenu_arrives = DISPONIBLES[nom](pos, cibles, 1.0, float(delta_t))
    assert pos == pytest.approx(attendu)
    assert obtenu_arrives == n_arrives


def test_les_versions_donnent_les_memes_positions():
    rng = np.random.default_rng(7)
    base = np.sort(rng.uniform(0, 5, 500))[::-1].copy()
    vit = rng.uniform(20, 90, 500)
    resultats = []
    for nom in NOMS:
        pos = base.copy()
        DISPONIBLES[nom](pos, vit, 6.0, 60.0)
        resultats.append(pos)
    for autre in resultats[1:]:
        assert autre == pytest.approx(resultats[0])


@pytest.mark.parametrize("nom", NOMS)
def test_pas_de_marche_arriere_ni_de_depassement(nom):
    rng = np.random.default_rng(3)
    pos = np.sort(rng.uniform(0, 2, 200))[::-1].copy()
    avant = pos.copy()
    DISPONIBLES[nom](pos, rng.uniform(0, 90, 200), 2.0, 60.0)
    assert (pos >= avant - 1e-12).all()
    assert (pos <= 2.0 + 1e-12).all()
