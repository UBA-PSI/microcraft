"""
Festive explosions: colourful particles wherever a unit or building dies.

This file is a plugin. The combat code (CombatSystem in systems.py) does not
know it exists. It only publishes a DeathEvent; this handler has subscribed
to DeathEvent and reacts. main.py switches it on with a single line:

    festive_handler = FestiveExplosionHandler(game.particles)

If you delete this file, main.py catches the ImportError and the game
still runs, only without fireworks.

Read next: audio.py, a second handler that listens to the same DeathEvent.
"""
from .events import event_bus, DeathEvent


class FestiveExplosionHandler:
    """Subscribes to DeathEvent and sprays particles at the place of death.

    The ParticleSystem is passed in from outside (from main.py), so this
    class does not need to know where the particles live or how they are drawn.
    """

    # A class attribute: one list shared by all FestiveExplosionHandler objects
    COLORS = [
        "#FF0000",  # red
        "#00FF00",  # green
        "#FFD700",  # gold
        "#FFFFFF",  # white (snow)
        "#FF69B4",  # pink
        "#00CED1",  # turquoise
    ]

    def __init__(self, particle_system):
        self.particles = particle_system

        # The handler subscribes itself. self.on_death without parentheses is
        # the method as a value; the bus calls it later with the event.
        # The combat code doesn't need to know about us.
        event_bus.subscribe(DeathEvent, self.on_death)

    def on_death(self, event: DeathEvent) -> None:
        """Called by the event bus whenever an entity dies."""
        x, y = event.pos

        # Spawn a burst of colourful particles
        self.particles.spawn_burst(
            x=x, y=y, count=12, colors=self.COLORS,
            min_speed=2, max_speed=5,            # tiles per second
            min_lifetime=0.5, max_lifetime=1.2,  # seconds until they vanish
            min_size=2, max_size=5               # radius in pixels
        )
