"""Tests for the simple version, written as small pytest examples.

Each test function starts with test_, sets something up, and checks the
result with assert. Run them with:  python -m pytest -q
No window opens: the tests use only simple/core/, never the renderer.
"""
import pytest

from simple.core.config import TEAM_PLAYER, TEAM_AI
from simple.core.effects_festive import FestiveExplosionHandler
from simple.core.entities import Entity, Unit, Worker, Soldier, Building, Base, Barracks
from simple.core.events import event_bus, DeathEvent
from simple.core.game import Game


@pytest.fixture
def game():
    """A fresh game with bases and starting workers."""
    g = Game()
    g.setup()
    return g


def test_setup_places_bases_and_workers(game):
    assert game.world.get_base(TEAM_PLAYER) is not None
    assert game.world.get_base(TEAM_AI) is not None
    workers = [u for u in game.world.get_units(TEAM_PLAYER) if isinstance(u, Worker)]
    assert len(workers) == 3


def test_class_tree():
    assert issubclass(Worker, Unit) and issubclass(Soldier, Unit)
    assert issubclass(Base, Building) and issubclass(Barracks, Building)
    assert issubclass(Unit, Entity) and issubclass(Building, Entity)


def test_stats_come_from_json():
    worker = Worker(1, TEAM_PLAYER, (0, 0))
    soldier = Soldier(2, TEAM_PLAYER, (0, 0))
    assert worker.hp == 40
    assert soldier.hp == 60 and soldier.damage == 8


def test_take_damage_never_below_zero():
    worker = Worker(1, TEAM_PLAYER, (0, 0))
    worker.take_damage(10)
    assert worker.hp == 30
    worker.take_damage(100)
    assert worker.hp == 0


def test_dying_unit_triggers_festive_explosion(game):
    """A soldier kills an enemy worker; the explosion handler reacts.

    The combat code does not know the handler. It only publishes a
    DeathEvent, and the handler has subscribed to it.
    """
    festive = FestiveExplosionHandler(game.particles)
    deaths = []                                 # a second listener, to see the event
    event_bus.subscribe(DeathEvent, deaths.append)
    try:
        # A player soldier right next to a nearly dead AI worker
        victim = next(u for u in game.world.get_units(TEAM_AI) if isinstance(u, Worker))
        victim.hp = 1
        soldier = Soldier(game.world.get_next_id(), TEAM_PLAYER, (victim.x, victim.y + 1))
        soldier.target = victim.id
        game.world.spawn(soldier)

        game._sim_step(game.sim_dt)             # one tick of the simulation

        assert victim.id not in game.world.entities
        assert len(deaths) == 1
        assert deaths[0].kind == "Worker" and deaths[0].pos == (victim.x, victim.y)
        assert len(game.particles.particles) == 12      # count=12 in on_death
    finally:
        # event_bus is one object for the whole program: unsubscribe again,
        # otherwise the handlers would still listen in the next test
        event_bus.unsubscribe(DeathEvent, festive.on_death)
        event_bus.unsubscribe(DeathEvent, deaths.append)


def test_game_runs_without_crashing(game):
    """300 ticks, about 10 seconds of game time: workers mine, the AI builds."""
    start = game.world.get_minerals(TEAM_AI)
    for _ in range(300):
        game._sim_step(game.sim_dt)
    assert game.world.game_time == pytest.approx(10.0)
    assert len(game.world.get_units(TEAM_AI)) >= 3
    assert game.world.get_minerals(TEAM_AI) != start or len(game.world.get_units(TEAM_AI)) > 3
