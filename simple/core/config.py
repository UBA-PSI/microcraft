"""
Constants and data files of the simple version.

Everything that is a fixed number (teams, tile codes, timing) is written here
once, so that the other files can use names instead of bare numbers.
The stats of units and buildings (hit points, speed, cost, ...) are not
written in Python at all: they are read from data/units.json and
data/buildings.json when this module is imported.

Read next: entities.py, which takes its numbers from UNIT_STATS and BUILDING_STATS.
"""
import json
from pathlib import Path

# Paths: this file is simple/core/config.py, so the project folder is three levels up
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SOUNDS_DIR = PROJECT_ROOT / "assets" / "sounds"

# Teams
TEAM_PLAYER = 1
TEAM_AI = 2

# Tile codes in data/map.csv
TILE_GROUND = 0
TILE_WALL = 1
TILE_MINERAL = 2        # old mineral marker: drawn as ground; the minerals you can mine come from scenario.json
TILE_PLAYER_SPAWN = 8
TILE_AI_SPAWN = 9

# Window
SCREEN_WIDTH = 1024
SCREEN_HEIGHT = 768

# Timing
SIM_HZ = 30                 # simulation ticks per second
MINERAL_GATHER_TIME = 2.0   # seconds a worker mines before it carries minerals
MINERAL_RETURN_RANGE = 2.0  # how close (in tiles) a worker must get to its base to drop off
AI_THINK_INTERVAL = 0.5     # seconds between two decisions of the AI


def load_json(filename):
    """Read one JSON file from the data folder and return its content."""
    with open(DATA_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


def load_scenario():
    """Start positions, starting minerals and mineral patches (data/scenario.json)."""
    return load_json("scenario.json")


# Loaded once when the game starts, then used as normal dictionaries,
# e.g. UNIT_STATS["Worker"]["hp"] is 40.
UNIT_STATS = load_json("units.json")
BUILDING_STATS = load_json("buildings.json")
