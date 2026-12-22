"""
The world: everything that exists in one game, in one object.

World holds the map, all entities (in a dict id -> entity), the minerals
each team owns, the game time and whether the game is over. The systems
(systems.py) read and change it every tick; the renderer draws it.

Read next: systems.py.
"""
import math

from .config import TEAM_PLAYER, TEAM_AI, load_scenario
from .entities import Unit, Building, Base
from .events import event_bus, SpawnEvent
from .map_loader import load_map, MineralPatch


class World:
    def __init__(self):
        self.game_map = load_map()
        self.entities = {}          # entity id -> Entity
        self.team_minerals = {}     # team -> minerals in stock
        self.next_entity_id = 1
        self.game_time = 0.0        # seconds since start
        self.game_over = False
        self.winner = None          # TEAM_PLAYER or TEAM_AI once the game is over
        self._load_scenario()

    def _load_scenario(self) -> None:
        """Starting minerals and mineral patches from data/scenario.json."""
        scenario = load_scenario()
        for team in (TEAM_PLAYER, TEAM_AI):
            self.team_minerals[team] = scenario.get("starting_minerals", 50)

        for patch in scenario.get("mineral_patches", []):
            x, y = patch["pos"]
            amount = patch.get("amount", 1500)
            self.game_map.minerals.append(MineralPatch(x=int(x), y=int(y), remaining=amount))

    # --- Entities ---

    def get_next_id(self) -> int:
        """A new, unused entity id (1, 2, 3, ...)."""
        entity_id = self.next_entity_id
        self.next_entity_id += 1
        return entity_id

    def spawn(self, entity) -> None:
        """Put a new entity into the world and publish a SpawnEvent."""
        self.entities[entity.id] = entity
        event_bus.publish(SpawnEvent(
            kind=type(entity).__name__,
            entity_id=entity.id,
            team=entity.team,
            pos=(entity.x, entity.y)
        ))

    def remove_entity(self, entity_id: int) -> None:
        self.entities.pop(entity_id, None)    # pop with a default: no KeyError if it is gone already

    def get_entity(self, entity_id):
        """The entity with this id, or None (also for entity_id None)."""
        return self.entities.get(entity_id)

    def get_units(self, team: int) -> list:
        return [e for e in self.entities.values() if e.team == team and isinstance(e, Unit)]

    def get_buildings(self, team: int) -> list:
        return [e for e in self.entities.values() if e.team == team and isinstance(e, Building)]

    def get_base(self, team: int):
        """The base of a team, or None if it was destroyed."""
        for e in self.entities.values():
            if e.team == team and isinstance(e, Base):
                return e
        return None

    def get_nearest_enemy(self, entity, max_range: float):
        """The closest living enemy of entity within max_range tiles, or None."""
        best = None
        best_dist = max_range
        for other in self.entities.values():
            if other.team == entity.team or not other.alive:
                continue
            dist = math.dist((other.x, other.y), (entity.x, entity.y))
            if dist < best_dist:
                best_dist = dist
                best = other
        return best

    # --- Minerals ---

    def get_minerals(self, team: int) -> int:
        return self.team_minerals[team]

    def add_minerals(self, team: int, amount: int) -> None:
        self.team_minerals[team] += amount

    def spend_minerals(self, team: int, amount: int) -> bool:
        """Pay amount if the team has enough; return whether it paid."""
        if self.team_minerals[team] < amount:
            return False
        self.team_minerals[team] -= amount
        return True

    # --- End of the game ---

    def check_victory(self) -> None:
        """A team without a base has lost."""
        for team in (TEAM_PLAYER, TEAM_AI):
            if self.get_base(team) is None:
                self.game_over = True
                self.winner = TEAM_AI if team == TEAM_PLAYER else TEAM_PLAYER
                return
