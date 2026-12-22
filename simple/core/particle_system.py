"""
Particles: small dots that fly apart, fade and vanish (used for explosions).

The game only stores the particles and moves them; simple/renderer.py draws
them. FestiveExplosionHandler (effects_festive.py) creates them with
spawn_burst(...).

About @dataclass and @property, both used in Particle:
- @dataclass writes __init__ from the fields (see events.py).
- @property turns a method into something you read like an attribute:
  you write p.alive, not p.alive(), and the method runs behind the scenes.
"""
import math
import random
from dataclasses import dataclass


@dataclass
class Particle:
    x: float
    y: float
    vx: float           # speed in x direction, tiles per second
    vy: float           # speed in y direction, tiles per second
    color: str          # e.g. "#FFD700"
    lifetime: float     # seconds left
    size: int = 3       # radius in pixels

    @property
    def alive(self) -> bool:
        return self.lifetime > 0


class ParticleSystem:
    """Holds all particles that are currently flying."""

    def __init__(self, max_particles: int = 500):
        self.particles = []
        self.max_particles = max_particles

    def spawn(self, x: float, y: float, angle: float, speed: float,
              color: str, lifetime: float, size: int = 3) -> None:
        """Add one particle that flies from (x, y) in direction angle (degrees)."""
        if len(self.particles) >= self.max_particles:
            self.particles.pop(0)       # too many: drop the oldest one

        rad = math.radians(angle)
        self.particles.append(Particle(
            x=x, y=y,
            vx=math.cos(rad) * speed,
            vy=math.sin(rad) * speed,
            color=color,
            lifetime=lifetime,
            size=size
        ))

    def spawn_burst(self, x: float, y: float, count: int, colors: list,
                    min_speed: float = 2, max_speed: float = 5,
                    min_lifetime: float = 0.5, max_lifetime: float = 1.2,
                    min_size: int = 2, max_size: int = 5) -> None:
        """Add count particles at (x, y), each with a random direction, speed, colour and size.

        Only x, y, count and colors are required; the other arguments have defaults.
        """
        for _ in range(count):
            self.spawn(
                x, y,
                angle=random.uniform(0, 360),
                speed=random.uniform(min_speed, max_speed),
                color=random.choice(colors),
                lifetime=random.uniform(min_lifetime, max_lifetime),
                size=random.randint(min_size, max_size)
            )

    def update(self, dt: float) -> None:
        """Move every particle, let it fall and slow down, remove the dead ones."""
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.lifetime -= dt
            p.vy += 3 * dt      # gravity (y grows downwards)
            p.vx *= 0.98        # drag
            p.vy *= 0.98

        self.particles = [p for p in self.particles if p.alive]

    def clear(self) -> None:
        self.particles.clear()
