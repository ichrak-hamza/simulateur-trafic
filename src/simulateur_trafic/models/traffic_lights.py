"""Feux de circulation : cycle ROUGE, VERT, ORANGE d'une intersection.

Un :class:`TrafficLight` contrôle le passage des véhicules à une
intersection : seul l'état vert autorise le passage. Les durées sont en
secondes, comme le pas de simulation ``delta_t`` du reste du package.
"""

import math

from simulateur_trafic.models.validation import (
    valider_reel_non_negatif,
    valider_reel_positif,
    valider_texte,
)

RED = "RED"
GREEN = "GREEN"
ORANGE = "ORANGE"

#: États possibles d'un feu.
ETATS = (RED, GREEN, ORANGE)

# Cycle imposé : RED -> GREEN -> ORANGE -> RED
_SUIVANT = {RED: GREEN, GREEN: ORANGE, ORANGE: RED}


class TrafficLight:
    """Feu de circulation à trois états (rouge, vert, orange).

    Responsabilités : mémoriser l'état courant et le temps écoulé dans cet
    état, passer à l'état suivant selon le cycle RED, GREEN, ORANGE, RED, et
    indiquer si un véhicule a le droit de passer. Un feu démarre toujours à
    l'état rouge, avec un compteur à zéro.

    Attributes:
        light_id (str): identifiant du feu.
        state (str): état actuel, toujours ``"RED"``, ``"GREEN"`` ou
            ``"ORANGE"``.
        red_duration (float): durée de l'état rouge (s).
        green_duration (float): durée de l'état vert (s).
        orange_duration (float): durée de l'état orange (s).
        timer (float): temps écoulé dans l'état actuel (s), toujours
            inférieur à la durée de cet état.

    Example:
        >>> feu = TrafficLight("F1", red_duration=10, green_duration=8,
        ...                    orange_duration=2)
        >>> feu.get_state(), feu.can_pass()
        ('RED', False)
        >>> feu.update(10)  # la durée du rouge est atteinte
        >>> feu.get_state(), feu.can_pass()
        ('GREEN', True)
        >>> feu.update(8)
        >>> feu.get_state(), feu.can_pass()  # l'orange fait aussi arrêter
        ('ORANGE', False)
        >>> feu.update(2)
        >>> feu.get_state()
        'RED'
    """

    RED = RED
    GREEN = GREEN
    ORANGE = ORANGE

    def __init__(
        self,
        light_id,
        red_duration=30.0,
        green_duration=30.0,
        orange_duration=5.0,
    ):
        """Crée un feu à l'état rouge, compteur à zéro.

        Args:
            light_id (str): identifiant non vide.
            red_duration (float): durée du rouge en secondes, finie et
                strictement positive.
            green_duration (float): durée du vert en secondes, finie et
                strictement positive.
            orange_duration (float): durée de l'orange en secondes, finie et
                strictement positive.

        Raises:
            TypeInvalideError: si ``light_id`` n'est pas du texte ou si une
                durée n'est pas un nombre.
            ValeurInvalideError: si ``light_id`` est vide ou si une durée est
                nulle, négative, NaN ou infinie (c'est une ``ValueError``).
        """
        self.light_id = valider_texte(light_id, "light_id")
        self.red_duration = valider_reel_positif(red_duration, "red_duration")
        self.green_duration = valider_reel_positif(
            green_duration, "green_duration"
        )
        self.orange_duration = valider_reel_positif(
            orange_duration, "orange_duration"
        )
        self.state = RED
        self.timer = 0.0

    # --- outils internes ---
    def _duree_etat(self, etat):
        """Retourne la durée (s) de l'état ``etat``."""
        return {
            RED: self.red_duration,
            GREEN: self.green_duration,
            ORANGE: self.orange_duration,
        }[etat]

    def cycle_duration(self):
        """Retourne la durée d'un cycle complet (rouge + vert + orange).

        Returns:
            float: durée du cycle en secondes.

        Example:
            >>> TrafficLight("F1", 10, 8, 2).cycle_duration()
            20
        """
        return self.red_duration + self.green_duration + self.orange_duration

    # --- comportement ---
    def change_state(self):
        """Passe à l'état suivant (RED, GREEN, ORANGE, RED) et remet le
        compteur à zéro.

        Example:
            >>> feu = TrafficLight("F1")
            >>> etats = []
            >>> for _ in range(4):
            ...     feu.change_state()
            ...     etats.append(feu.get_state())
            >>> etats
            ['GREEN', 'ORANGE', 'RED', 'GREEN']
        """
        self.state = _SUIVANT[self.state]
        self.timer = 0.0

    def update(self, elapsed_time):
        """Fait avancer le feu de ``elapsed_time`` secondes.

        Quand la durée de l'état courant est atteinte, le feu passe à l'état
        suivant et le compteur repart de zéro. Si le temps fourni dépasse la
        durée de l'état (pas de simulation long), le surplus est reporté sur
        les états suivants : le feu ne prend jamais de retard sur son cycle.

        Args:
            elapsed_time (float): temps écoulé en secondes, fini et positif
                ou nul (0 ne change rien).

        Raises:
            TypeInvalideError: si ``elapsed_time`` n'est pas un nombre.
            ValeurInvalideError: si ``elapsed_time`` est négatif, NaN ou
                infini (c'est une ``ValueError``).

        Example:
            >>> feu = TrafficLight("F1", 10, 8, 2)
            >>> feu.update(4)
            >>> feu.get_state(), feu.timer
            ('RED', 4.0)
            >>> feu.update(7)  # 6 s finissent le rouge, 5 s de vert
            >>> feu.get_state(), feu.timer
            ('GREEN', 1.0)
            >>> feu.update(-1)
            Traceback (most recent call last):
                ...
            simulateur_trafic.exceptions.ValeurInvalideError: elapsed_time \
doit être un nombre fini positif ou nul (reçu : -1)
        """
        valider_reel_non_negatif(elapsed_time, "elapsed_time")
        self.timer += elapsed_time
        cycle = self.cycle_duration()
        if self.timer >= cycle:
            # des cycles complets ramènent exactement au même état
            self.timer = math.fmod(self.timer, cycle)
        while self.timer >= self._duree_etat(self.state):
            self.timer -= self._duree_etat(self.state)
            self.state = _SUIVANT[self.state]

    def can_pass(self):
        """Indique si un véhicule peut passer.

        Returns:
            bool: ``True`` uniquement si le feu est vert ; ``False`` s'il est
            rouge ou orange.

        Example:
            >>> feu = TrafficLight("F1")
            >>> feu.can_pass()
            False
            >>> feu.change_state()
            >>> feu.can_pass()
            True
        """
        return self.state in (GREEN, ORANGE)

    def reset(self):
        """Remet le feu à l'état initial (rouge) et le compteur à zéro.

        Example:
            >>> feu = TrafficLight("F1")
            >>> feu.change_state()
            >>> feu.reset()
            >>> feu.get_state(), feu.timer
            ('RED', 0.0)
        """
        self.state = RED
        self.timer = 0.0

    def get_state(self):
        """Retourne l'état actuel du feu.

        Returns:
            str: ``"RED"``, ``"GREEN"`` ou ``"ORANGE"``.
        """
        return self.state

    def __repr__(self):
        return (
            f"TrafficLight({self.light_id}, {self.state}, "
            f"timer={self.timer:g}/{self._duree_etat(self.state):g} s)"
        )
