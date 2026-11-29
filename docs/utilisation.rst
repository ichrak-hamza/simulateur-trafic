Utilisation
===========

En ligne de commande
--------------------

.. code-block:: bash

   python -m simulateur_trafic data/config_reseau.json --tours 60 --sortie resultats
   simulateur-trafic --help

Depuis Python
-------------

.. code-block:: python

   from simulateur_trafic import Simulateur
   from simulateur_trafic.out import affichage, export

   simu = Simulateur("data/config_reseau.json")
   analyseur = simu.lancer_simulation(n_tours=60, delta_t=60)
   affichage.afficher_rapport(analyseur)
   export.export_csv(analyseur, "resultats/historique.csv")

Construire un réseau à la main
------------------------------

.. code-block:: pycon

   >>> from simulateur_trafic import ReseauRoutier, Route, Vehicule
   >>> reseau = ReseauRoutier()
   >>> reseau.ajouter_route(Route("R1", 1.0, 50, "A", "B"))
   >>> reseau.ajouter_route(Route("R2", 1.0, 50, "B", "C"))
   >>> v = Vehicule("V1", vitesse_desiree=60, destination="C")
   >>> reseau.injecter_vehicule(v, "R1")
   True
   >>> for _ in range(10):
   ...     reseau.mettre_a_jour(60)
   >>> v.arrive
   True

Gestion des erreurs
-------------------

Toutes les erreurs levées volontairement héritent de
:class:`simulateur_trafic.exceptions.SimulateurError` et aussi de l'exception
standard correspondante (``ValueError``, ``TypeError``...).

.. code-block:: pycon

   >>> from simulateur_trafic import Route, SimulateurError
   >>> try:
   ...     Route("R1", -1, 50, "A", "B")
   ... except SimulateurError as erreur:
   ...     print(type(erreur).__name__)
   ValeurInvalideError
