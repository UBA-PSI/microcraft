"""
LoggerHandler: prints deaths and spawns in the terminal.

Switched on with  python -m simple.main --verbose.  Like the explosion and
the sound, it is just one more subscriber at the event bus: the code that
publishes the events does not change.
"""
from .events import event_bus, DeathEvent, SpawnEvent


def team_name(team: int) -> str:
    return "Player" if team == 1 else "AI"


class LoggerHandler:
    """Prints one line for every DeathEvent and SpawnEvent."""

    def __init__(self):
        event_bus.subscribe(DeathEvent, self.on_death)
        event_bus.subscribe(SpawnEvent, self.on_spawn)

    def on_death(self, event: DeathEvent) -> None:
        x, y = event.pos
        print(f"[EVENT] {event.kind} of {team_name(event.team)} died at ({x:.1f}, {y:.1f})")

    def on_spawn(self, event: SpawnEvent) -> None:
        x, y = event.pos
        print(f"[EVENT] {event.kind} of {team_name(event.team)} appeared at ({x:.1f}, {y:.1f})")
