"""
The map: which tiles are ground or rock, and where the mineral patches are.

load_map() reads data/map.csv, a grid of numbers (0 ground, 1 rock,
2 old mineral marker, drawn as ground, 8 and 9 start positions, see config.py)
into a GameMap object. Units of the simple version walk across rock, too
(MovementSystem in systems.py); rock only changes the picture.
The mineral patches you can mine are added later by World (world.py) from
data/scenario.json.

About field(default_factory=list) in GameMap: a dataclass field needs a
default value, but a list written as default would be one list shared by
every GameMap. default_factory=list calls list() for each new GameMap, so
each one gets its own empty list.
"""
import csv
import math
from dataclasses import dataclass, field

from .config import DATA_DIR, TILE_GROUND, TILE_WALL, TILE_MINERAL, TILE_PLAYER_SPAWN, TILE_AI_SPAWN


@dataclass
class MineralPatch:
    """A heap of minerals that workers mine. Not an Entity: no team, no hit points."""
    x: int
    y: int
    remaining: int = 1500

    def harvest(self, amount: int) -> int:
        """Take up to amount minerals; return how many were really taken."""
        taken = min(amount, self.remaining)
        self.remaining -= taken
        return taken

    @property
    def depleted(self) -> bool:
        """True when nothing is left (read as mineral.depleted, see particle_system.py)."""
        return self.remaining <= 0


@dataclass
class GameMap:
    width: int
    height: int
    tiles: list = field(default_factory=list)       # tiles[y][x] is a tile code
    minerals: list = field(default_factory=list)    # MineralPatch objects
    player_spawn: tuple = (0, 0)
    ai_spawn: tuple = (0, 0)

    def is_walkable(self, x: int, y: int) -> bool:
        """True if (x, y) is on the map and not rock.

        Not used by the simple version (its units walk in a straight line). The full
        version has its own GameMap whose A* search (full/core/systems.py) needs this.
        """
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return self.tiles[y][x] not in (TILE_WALL, TILE_MINERAL)

    def get_nearest_mineral(self, x: float, y: float):
        """The closest mineral patch that is not depleted, or None if there is none."""
        best = None
        best_dist = float("inf")
        for mineral in self.minerals:
            if mineral.depleted:
                continue
            dist = math.dist((mineral.x, mineral.y), (x, y))
            if dist < best_dist:
                best_dist = dist
                best = mineral
        return best


def load_map(filename: str = "map.csv") -> GameMap:
    """Read the map from data/<filename> (one row of the CSV file = one row of tiles)."""
    tiles = []
    player_spawn = (0, 0)
    ai_spawn = (0, 0)

    with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
        for y, row in enumerate(csv.reader(f)):
            tile_row = []
            for x, cell in enumerate(row):
                tile = int(cell)
                # Start positions are remembered and become ground
                if tile == TILE_PLAYER_SPAWN:
                    player_spawn = (x, y)
                    tile = TILE_GROUND
                elif tile == TILE_AI_SPAWN:
                    ai_spawn = (x, y)
                    tile = TILE_GROUND
                tile_row.append(tile)
            tiles.append(tile_row)

    return GameMap(
        width=len(tiles[0]) if tiles else 0,
        height=len(tiles),
        tiles=tiles,
        player_spawn=player_spawn,
        ai_spawn=ai_spawn
    )
