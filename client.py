"""Client indépendant : utilise le package *installé* ``traffic-simulator``.

À exécuter depuis un dossier situé EN DEHORS du projet source, dans un
environnement virtuel où le package a été installé (wheel ou TestPyPI) ::

    python client.py
"""

import json
import tempfile
from pathlib import Path

import simulateur_trafic
from simulateur_trafic import Analyseur, ReseauRoutier, Route, Simulateur, Vehicule
from simulateur_trafic.out import export

print("Package :", simulateur_trafic.__file__)
print("Version :", simulateur_trafic.__version__)

# --- Scénario 1 : réseau construit à la main ---------------------------------
reseau = ReseauRoutier()
reseau.ajouter_route(Route("R1", longueur=1.0, limite_vitesse=50, origine="A", destination="B"))
reseau.ajouter_route(Route("R2", longueur=1.0, limite_vitesse=50, origine="B", destination="C"))

v1 = Vehicule("V1", vitesse_desiree=60, destination="C")
v2 = Vehicule("V2", vitesse_desiree=40, destination="C")
print("Injection V1 :", reseau.injecter_vehicule(v1, "R1"))
reseau.mettre_a_jour(60)  # V1 libère l'entrée de la route
print("Injection V2 :", reseau.injecter_vehicule(v2, "R1"))
for _ in range(15):
    reseau.mettre_a_jour(60)  # pas de 60 s
print("V1 arrivé :", v1.arrive, "| V2 arrivé :", v2.arrive)

# --- Scénario 2 : simulation complète depuis un fichier JSON -----------------
config = {
    "intersections": [{"nom": n, "capacite_passage": 4} for n in "ABC"],
    "routes": [
        {"nom": "R1", "origine": "A", "destination": "B", "longueur": 2.0,
         "limite_vitesse": 50, "capacite": 15},
        {"nom": "R2", "origine": "B", "destination": "C", "longueur": 2.0,
         "limite_vitesse": 50, "capacite": 15},
    ],
    "generation": {"nombre": 30, "etalement_tours": 10,
                   "vitesse_desiree": [40, 80], "graine": 7},
}
with tempfile.TemporaryDirectory() as dossier:
    chemin = Path(dossier) / "config.json"
    chemin.write_text(json.dumps(config), encoding="utf-8")
    simu = Simulateur(str(chemin))
    analyseur = simu.lancer_simulation(n_tours=30, delta_t=60)
    resume = analyseur.resume()
    print("Résumé :", json.dumps(resume, ensure_ascii=False, indent=2))
    export.export_csv(analyseur, str(Path(dossier) / "historique.csv"))
    print("CSV exporté :", (Path(dossier) / "historique.csv").exists())
