"""
Events and the event bus: how one part of the game tells the others
that something happened, without knowing who listens.

Two parts:

1. Event classes (SpawnEvent, DeathEvent, ...). Each one only carries data:
   who, what, where. They are written with @dataclass, see below.
2. The EventBus. Code that wants to react to an event subscribes a function
   (subscribe). Code where something happens announces it (publish), and the
   bus calls every subscribed function with the event.

Example: CombatSystem (systems.py) publishes a DeathEvent when a unit dies.
FestiveExplosionHandler (effects_festive.py) and SoundHandler (audio.py) have
subscribed to DeathEvent and react. CombatSystem knows neither of them.
This is Inversion of Control: you hand over a function, someone else decides
when it runs, just like sorted(words, key=len).

About @dataclass: written above a class, it writes the __init__ for you from
the fields listed in the class body. So

    @dataclass
    class DeathEvent:
        entity_id: int
        kind: str
        ...

works like a class whose __init__(self, entity_id, kind, team, pos) stores
each argument in self. print(event) then shows all fields, e.g.
DeathEvent(entity_id=7, kind='Worker', team=2, pos=(25.0, 26.0)).

About type hints such as entity_id: int or -> None: they say what goes in and
what comes out. Python does not check them when the program runs; you can read
past them.

Read next: effects_festive.py, a handler that subscribes to DeathEvent.
"""
from dataclasses import dataclass
from typing import Any, Callable


# === Events ===

@dataclass
class SpawnEvent:
    """A new unit or building appeared (World.spawn in world.py)."""
    kind: str          # "Worker", "Soldier", "Base" or "Barracks"
    entity_id: int
    team: int
    pos: tuple         # (x, y)


@dataclass
class DeathEvent:
    """A unit or building died (CombatSystem in systems.py).

    Subscribed by FestiveExplosionHandler (effects_festive.py), SoundHandler
    (audio.py) and, with --verbose, LoggerHandler (logger.py).
    """
    entity_id: int
    kind: str          # "Worker", "Soldier", "Base" or "Barracks"
    team: int
    pos: tuple         # (x, y)


@dataclass
class ResourceCollectedEvent:
    """A worker dropped minerals at its base (ResourceSystem in systems.py)."""
    worker_id: int
    team: int
    amount: int        # minerals delivered
    team_total: int    # the team's minerals afterwards


@dataclass
class AttackEvent:
    """A soldier shot (CombatSystem). SoundHandler plays a shot."""
    attacker_id: int
    target_id: int
    team: int
    pos: tuple         # (x, y) of the attacker


@dataclass
class CommandEvent:
    """The player gave a unit an order (Game.issue_command in game.py)."""
    entity_id: int
    team: int


@dataclass
class GatherStartEvent:
    """A worker started mining a mineral patch (ResourceSystem)."""
    worker_id: int
    team: int
    pos: tuple         # (x, y) of the mineral patch


# === EventBus ===

class EventBus:
    """Calls the subscribed functions when an event is published.

    The publisher does not know the subscribers. A new effect (fireworks,
    a sound, a statistic) only needs a new subscriber; the code that
    publishes stays as it is.
    """

    def __init__(self):
        # A dict of lists: event class -> list of functions to call,
        # e.g. {DeathEvent: [festive.on_death, sound.on_death]}
        self._subscribers: dict[type, list[Callable]] = {}

    def subscribe(self, event_type: type, handler: Callable) -> None:
        """Call handler(event) whenever an event of class event_type is published.

        Pass the function itself, without parentheses: self.on_death, not self.on_death().
        """
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: type, handler: Callable) -> None:
        """Stop calling handler for event_type (does nothing if it was not subscribed)."""
        handlers = self._subscribers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    def publish(self, event: Any) -> None:
        """Call every function subscribed to the class of this event, in order."""
        event_type = type(event)
        # .get(..., []) gives an empty list if nobody subscribed: no KeyError, no call
        for handler in self._subscribers.get(event_type, []):
            handler(event)


# One bus for the whole game. Every module imports this same object:
#     from .events import event_bus
event_bus = EventBus()
