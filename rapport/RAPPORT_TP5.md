# TP5 : feux de circulation et CI/CD

## Ajouts

| Fichier | Contenu |
|---|---|
| `src/simulateur_trafic/models/traffic_lights.py` | classe `TrafficLight` (cycle RED, GREEN, ORANGE) |
| `src/simulateur_trafic/models/reseau.py` | `Intersection.feu`, `associer_feu`, `ReseauRoutier.ajouter_feu`, feux avancés à chaque pas, clé `feu` dans la configuration |
| `src/simulateur_trafic/models/validation.py` | `valider_reel_non_negatif` (pour `elapsed_time >= 0`) |
| `tests/test_traffic_lights.py` | 115 tests (dont de nombreux cas paramétrés) |
| `data/config_feux.json` | réseau de référence avec deux feux (B et D) |
| `.github/workflows/ci.yml` | workflow GitHub Actions |

## Règles d'intégration

* Le feu est associé à une **intersection** ; il avance de `delta_t` au début de chaque `mettre_a_jour`.
* Un véhicule arrivé en bout de route ne traverse que si le feu est **vert** ; rouge ou orange : il reste à l'arrêt (vitesse 0) et son temps d'attente augmente.
* La règle de patience (300 s) ne force pas un feu rouge ; elle ne sert qu'à franchir une route suivante saturée.
* L'arrivée à la destination finale n'est pas bloquée par un feu.
* Intersection sans feu : comportement identique aux versions précédentes.

## Résultats des tests

| Étape | Exécutés | Réussis | Échoués | Autres |
|---|---|---|---|---|
| Avant l'ajout des feux (`pytest_avant_feux.txt`) | 452 | 450 | 0 | 1 skipped, 1 xfail |
| Après l'ajout des feux (`pytest_apres_feux.txt`) | 576 | 574 | 0 | 1 skipped, 1 xfail |

* Nouveaux tests : 115 dans `test_traffic_lights.py` (`pytest_traffic_lights.txt`) et 9 doctests dans les docstrings, soit 124 de plus qu'avant.
* Couverture : 98,9 % (seuil de 95 % respecté), `traffic_lights.py` à 100 %.
* Aucune régression : les 450 tests existants passent toujours.

## Commandes

```bash
pytest -v                                   # tout
pytest tests/test_traffic_lights.py -v      # feux seulement
pytest --cov=simulateur_trafic --cov-branch --cov-report=term-missing
```
