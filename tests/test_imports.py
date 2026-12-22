"""Test that all modules can be imported."""
import pytest


def test_full_core_imports():
    """Full version core modules should import cleanly."""
    from full.core.entities import Entity, Worker, Soldier, Base, Barracks
    from full.core.events import event_bus, SpawnEvent, DeathEvent
    from full.core.world import World, GameMap, FogOfWar
    from full.core.systems import (
        MovementSystem, CombatSystem, ResourceSystem,
        ProductionSystem, BuildingPlacementSystem, FogOfWarSystem,
        AISystem, PathFinder
    )
    from full.core.effects import ParticleSystem


def test_simple_core_imports():
    """Simple version core modules should import."""
    from simple.core.entities import Entity, Unit, Worker, Soldier, Building, Base, Barracks
    from simple.core.events import event_bus, EventBus, SpawnEvent, DeathEvent
    from simple.core.effects_festive import FestiveExplosionHandler
    from simple.core.audio import SoundHandler, NullAudioHandler
    from simple.core.logger import LoggerHandler


def test_renderers_import():
    """Both renderers should import (pygame may not be available)."""
    try:
        from full.renderer import PygameRenderer, Camera
        from simple.renderer import SimpleRenderer
    except ImportError:
        pytest.skip("pygame not installed")


def test_full_main_import():
    """Full version main module should import."""
    from full.main import Game


def test_simple_main_import():
    """Simple version game and main module should import."""
    from simple.core.game import Game
    from simple.main import main
