"""Démonstration : un véhicule face à un feu (rouge, vert, orange).

Usage : python outils/demo_feux.py
"""

from simulateur_trafic import ReseauRoutier, Route, TrafficLight, Vehicule

reseau = ReseauRoutier()
reseau.ajouter_route(Route("R1", 0.3, 50, "A", "B"))   # 300 m jusqu'au feu
reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C"))

# feu à l'intersection B : rouge 60 s, vert 20 s, orange 5 s
feu = TrafficLight("F-B", red_duration=60, green_duration=20,
                   orange_duration=5)
reseau.ajouter_feu("B", feu)

v = Vehicule("V1", vitesse_desiree=50, destination="C")
reseau.injecter_vehicule(v, "R1")

print(f"{'t (s)':>6} | {'feu':<7} | {'route':<5} | {'position':>9} | "
      f"{'vitesse':>9} | situation")
print("-" * 70)
for tour in range(1, 11):
    reseau.mettre_a_jour(10)                    # pas de 10 s
    route = v.route.nom if v.route else "-"
    if v.arrive:
        situation = "arrivé"
    elif route == "R1" and v.position >= 0.3 - 1e-9:
        situation = "ARRÊTÉ au feu"
    elif route == "R1":
        situation = "roule vers le feu"
    else:
        situation = "a traversé, roule"
    print(f"{tour * 10:>6} | {feu.get_state():<7} | {route:<5} | "
          f"{v.position:>6.3f} km | {v.vitesse:>5.1f} km/h | {situation}")
