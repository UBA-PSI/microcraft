"""
Units and buildings: every object on the map that belongs to a team.

The classes form a tree. Each class has everything of the class above it
(inheritance) and adds a few attributes of its own:

    Entity              id, team, x, y, hp, take_damage()
    |-- Unit            speed, destination        (everything that moves)
    |   |-- Worker      carrying, state           (mines minerals, builds)
    |   `-- Soldier     damage, cooldown          (fights)
    `-- Building        current_production        (stands still, produces units)
        |-- Base        produces Workers
        `-- Barracks    produces Soldiers

Mineral patches are not entities: they have no team and no hit points
(see MineralPatch in map_loader.py).

The numbers (hit points, speed, damage, ...) are not written here. They come
from data/units.json and data/buildings.json, see config.py.

About super().__init__(...): it calls the __init__ of the parent class. So
Entity sets id, team, x, y and hp in one place, and Unit only adds speed and
destination. (Inheritance and super() are an Exkurs in the lecture.)

Read next: systems.py, where these attributes are read and changed every tick.
"""
from .config import UNIT_STATS, BUILDING_STATS


class Entity:
    """Base class of everything on the map that belongs to a team.

    team is 1 for the player and 2 for the AI (TEAM_PLAYER, TEAM_AI in config.py).
    """

    def __init__(self, entity_id: int, team: int, pos: tuple, hp: int):
        self.id = entity_id
        self.team = team
        self.x, self.y = pos    # pos is a tuple (x, y), unpacked into two attributes
        self.hp = hp
        self.max_hp = hp        # remembered for the health bar
        self.alive = True

    def take_damage(self, amount: int) -> None:
        """Lose amount hit points, but never go below 0.

        What happens when hp reaches 0 is decided by the caller,
        see CombatSystem in systems.py.
        """
        self.hp = max(0, self.hp - amount)

    def __str__(self):
        name = type(self).__name__      # the name of the class, e.g. "Worker"
        return f"{name} {self.id} (team {self.team}, hp {self.hp}/{self.max_hp})"


class Unit(Entity):
    """Everything that moves: it has a speed and maybe a destination."""

    def __init__(self, entity_id: int, team: int, pos: tuple, hp: int, speed: float):
        super().__init__(entity_id, team, pos, hp)
        self.speed = speed          # tiles per second
        self.destination = None     # (x, y) to walk to, or None to stand still


class Worker(Unit):
    """Mines minerals, carries them to the base and builds barracks."""

    def __init__(self, entity_id: int, team: int, pos: tuple):
        stats = UNIT_STATS["Worker"]
        super().__init__(
            entity_id, team, pos,
            hp=stats["hp"],
            speed=stats["speed"]
        )
        self.carrying = 0           # minerals in hand
        self.state = "idle"         # "idle", "gathering" or "returning", set by ResourceSystem
        self.gather_target = None   # the MineralPatch this worker mines, or None
        self.build_target = None    # ("Barracks", x, y) while on the way to build, or None


class Soldier(Unit):
    """Attacks enemies that come within its range."""

    def __init__(self, entity_id: int, team: int, pos: tuple):
        stats = UNIT_STATS["Soldier"]
        super().__init__(
            entity_id, team, pos,
            hp=stats["hp"],
            speed=stats["speed"]
        )
        self.damage = stats["damage"]
        self.attack_range = stats["range"]
        self.cooldown = 0.0         # seconds until it can shoot again
        self.target = None          # id of the entity it attacks, or None


class Building(Entity):
    """Stands still and produces one unit at a time (no queue in the simple version)."""

    def __init__(self, entity_id: int, team: int, pos: tuple, hp: int, produces: str):
        super().__init__(entity_id, team, pos, hp)
        self.produces = produces            # the unit type this building makes
        self.current_production = None     # the unit type in production, or None
        self.production_progress = 0.0     # from 0.0 (just started) to 1.0 (done)

    def start_production(self) -> None:
        """Start producing one unit, unless the building is busy already."""
        if self.current_production is None:
            self.current_production = self.produces
            self.production_progress = 0.0


class Base(Building):
    """The main building of a team. It produces Workers.

    Every team starts with one. Whoever loses their base loses the game.
    """

    def __init__(self, entity_id: int, team: int, pos: tuple):
        stats = BUILDING_STATS["Base"]
        super().__init__(entity_id, team, pos, hp=stats["hp"], produces="Worker")


class Barracks(Building):
    """Produces Soldiers. A Worker has to build it first."""

    def __init__(self, entity_id: int, team: int, pos: tuple):
        stats = BUILDING_STATS["Barracks"]
        super().__init__(entity_id, team, pos, hp=stats["hp"], produces="Soldier")
