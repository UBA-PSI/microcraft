"""
The systems: the rules of the game, one class per topic.

Each system has a method update(world, dt). Game._sim_step (game.py) calls
all of them, 30 times per second, in a fixed order. dt is the length of one
tick in seconds (1/30). No system calls another one, and none of them decides
when it runs: the game loop calls them (Inversion of Control).

    MovementSystem           units walk straight to their destination, also across rock
    CombatSystem             soldiers shoot; publishes AttackEvent and DeathEvent
    ResourceSystem           workers mine and carry minerals home
    ProductionSystem         buildings finish units
    BuildingPlacementSystem  workers build barracks
    AISystem                 the opponent: a state machine with three states

When something happens that others might care about (a unit dies, a worker
starts mining), a system publishes an event on the event bus (events.py)
instead of calling sound or effect code itself.

Read next: events.py.
"""
import math

from .config import (
    TEAM_PLAYER, TEAM_AI, UNIT_STATS, BUILDING_STATS,
    MINERAL_GATHER_TIME, MINERAL_RETURN_RANGE, AI_THINK_INTERVAL
)
from .entities import Unit, Worker, Soldier, Building, Barracks
from .events import (
    event_bus, DeathEvent, AttackEvent, ResourceCollectedEvent, GatherStartEvent
)


def distance(a, b) -> float:
    """Distance in tiles between two objects that have x and y."""
    return math.dist((a.x, a.y), (b.x, b.y))


class MovementSystem:
    """Moves every unit a step towards its destination, in a straight line (A* in full/)."""

    def update(self, world, dt: float) -> None:
        for entity in list(world.entities.values()):
            if not isinstance(entity, Unit) or entity.destination is None:
                continue

            dest_x, dest_y = entity.destination
            dx = dest_x - entity.x
            dy = dest_y - entity.y
            dist = math.sqrt(dx * dx + dy * dy)
            step = entity.speed * dt

            if step >= dist:
                # Arrives in this tick
                entity.x, entity.y = dest_x, dest_y
                entity.destination = None
            else:
                # dx / dist and dy / dist point towards the destination with length 1
                entity.x += dx / dist * step
                entity.y += dy / dist * step


class CombatSystem:
    """Soldiers pick a target, walk into range and shoot."""

    def update(self, world, dt: float) -> None:
        # list(...) makes a copy, because entities may be removed inside the loop
        for entity in list(world.entities.values()):
            if not isinstance(entity, Soldier) or not entity.alive:
                continue

            # Still reloading?
            if entity.cooldown > 0:
                entity.cooldown -= dt
                continue

            target = self.find_target(world, entity)
            if target is None:
                continue

            # Too far away: walk towards the target
            if distance(entity, target) > entity.attack_range:
                entity.destination = (target.x, target.y)
                continue

            # Attack!
            target.take_damage(entity.damage)
            entity.cooldown = UNIT_STATS["Soldier"]["cooldown"]

            # Publish attack event (for sound effects)
            event_bus.publish(AttackEvent(
                attacker_id=entity.id,
                target_id=target.id,
                team=entity.team,
                pos=(entity.x, entity.y)
            ))

            # Check for death
            if target.hp <= 0:
                target.alive = False
                entity.target = None

                # Publish death event
                kind = type(target).__name__
                event_bus.publish(DeathEvent(
                    entity_id=target.id,
                    kind=kind,
                    team=target.team,
                    pos=(target.x, target.y)
                ))

                # Remove from world
                world.remove_entity(target.id)

    def find_target(self, world, soldier):
        """The soldier's current target if it still exists, else the nearest enemy in range.

        A soldier on its way to a building fights back: an enemy unit in range
        becomes its new target.
        """
        target = world.get_entity(soldier.target)
        if target is not None and target.alive and not isinstance(target, Building):
            return target

        nearest = world.get_nearest_enemy(soldier, soldier.attack_range)
        if target is not None and target.alive and not isinstance(nearest, Unit):
            return target       # no enemy unit in range: keep walking to the building

        soldier.target = nearest.id if nearest is not None else None
        return nearest


class ResourceSystem:
    """Workers walk to their mineral patch, mine, carry the minerals home, repeat."""

    def __init__(self):
        self.gather_timers = {}     # worker id -> seconds of mining left

    def update(self, world, dt: float) -> None:
        for entity in list(world.entities.values()):
            if not isinstance(entity, Worker) or not entity.alive:
                continue

            if entity.gather_target is None:
                # No mining order (or the player sent the worker elsewhere):
                # it keeps what it carries and brings it home with its next mining order
                entity.state = "idle"
            elif entity.carrying > 0:
                entity.state = "returning"
                self.return_to_base(world, entity)
            else:
                entity.state = "gathering"
                self.gather(world, entity, dt)

    def return_to_base(self, world, worker) -> None:
        """Walk home; once close enough, drop the minerals and go back to the patch."""
        base = world.get_base(worker.team)
        if base is None:
            return

        if distance(worker, base) > MINERAL_RETURN_RANGE:
            worker.destination = (base.x, base.y)
            return

        world.add_minerals(worker.team, worker.carrying)
        event_bus.publish(ResourceCollectedEvent(
            worker_id=worker.id,
            team=worker.team,
            amount=worker.carrying,
            team_total=world.get_minerals(worker.team)
        ))
        worker.carrying = 0
        if worker.gather_target is not None:
            worker.destination = (worker.gather_target.x, worker.gather_target.y)

    def gather(self, world, worker, dt: float) -> None:
        """Walk to the mineral patch, then mine for MINERAL_GATHER_TIME seconds."""
        mineral = worker.gather_target
        if mineral.depleted:
            # Empty: switch to the nearest patch that has something left
            worker.gather_target = world.game_map.get_nearest_mineral(worker.x, worker.y)
            if worker.gather_target is not None:
                worker.destination = (worker.gather_target.x, worker.gather_target.y)
            return

        if distance(worker, mineral) > 1.5:
            worker.destination = (mineral.x, mineral.y)
            return

        # Close enough: start mining (once), then count down
        if worker.id not in self.gather_timers:
            self.gather_timers[worker.id] = MINERAL_GATHER_TIME
            event_bus.publish(GatherStartEvent(
                worker_id=worker.id,
                team=worker.team,
                pos=(mineral.x, mineral.y)
            ))

        self.gather_timers[worker.id] -= dt
        if self.gather_timers[worker.id] <= 0:
            worker.carrying = mineral.harvest(UNIT_STATS["Worker"]["carry_capacity"])
            del self.gather_timers[worker.id]


class ProductionSystem:
    """Buildings make progress on their unit and release it when it is done."""

    def update(self, world, dt: float) -> None:
        for entity in list(world.entities.values()):
            if not isinstance(entity, Building) or entity.current_production is None:
                continue

            unit_type = entity.current_production
            entity.production_progress += dt / UNIT_STATS[unit_type]["build_time"]
            if entity.production_progress < 1.0:
                continue

            # Done: the new unit appears two tiles from the building, on the side
            # that faces the middle of the map (so it never lands outside the map)
            entity.current_production = None
            entity.production_progress = 0.0
            side = 2 if entity.x < world.game_map.width / 2 else -2
            pos = (entity.x + side, entity.y)
            if unit_type == "Worker":
                unit = Worker(world.get_next_id(), entity.team, pos)
            else:
                unit = Soldier(world.get_next_id(), entity.team, pos)
            world.spawn(unit)


class BuildingPlacementSystem:
    """A worker with a build_target walks there, builds for a while, and a Barracks appears.

    The minerals are paid when the building is finished.
    """

    def __init__(self):
        self.build_timers = {}          # worker id -> seconds spent building
        self.last_warning_time = -1.0   # so "not enough minerals" is printed at most once per second

    def update(self, world, dt: float) -> None:
        # Forget the timers of workers that died
        for worker_id in list(self.build_timers):
            if worker_id not in world.entities:
                del self.build_timers[worker_id]

        for entity in list(world.entities.values()):
            if isinstance(entity, Worker) and entity.build_target is not None:
                self.build(world, entity, dt)

    def build(self, world, worker, dt: float) -> None:
        building_type, bx, by = worker.build_target

        if math.dist((bx, by), (worker.x, worker.y)) > 2.0:
            worker.destination = (bx, by)
            return
        worker.destination = None

        cost = BUILDING_STATS[building_type]["cost"]
        if world.get_minerals(worker.team) < cost:
            self.warn_not_enough(world, worker, building_type, cost)
            worker.build_target = None      # give up
            return

        self.build_timers[worker.id] = self.build_timers.get(worker.id, 0.0) + dt
        if self.build_timers[worker.id] < BUILDING_STATS[building_type]["build_time"]:
            return

        # Finished
        del self.build_timers[worker.id]
        worker.build_target = None
        if world.spend_minerals(worker.team, cost):
            world.spawn(Barracks(world.get_next_id(), worker.team, (int(bx), int(by))))

    def warn_not_enough(self, world, worker, building_type, cost) -> None:
        if worker.team == TEAM_PLAYER and world.game_time - self.last_warning_time >= 1.0:
            have = world.get_minerals(worker.team)
            print(f"Not enough minerals for {building_type}! Need {cost}, have {have}")
            self.last_warning_time = world.game_time


class AISystem:
    """The opponent, as a state machine with three states.

        "build_workers"   until it has 5 workers
        "build_barracks"  builds a barracks, then soldiers until it has 6
        "attack"          sends every idle soldier to the player's base

    It thinks only every AI_THINK_INTERVAL seconds, not every tick.
    """

    WORKERS_WANTED = 5
    SOLDIERS_BEFORE_ATTACK = 6

    def __init__(self):
        self.think_timer = 0.0
        self.state = "build_workers"

    def update(self, world, dt: float) -> None:
        self.think_timer += dt
        if self.think_timer < AI_THINK_INTERVAL:
            return
        self.think_timer = 0.0

        units = world.get_units(TEAM_AI)
        workers = [u for u in units if isinstance(u, Worker)]
        soldiers = [u for u in units if isinstance(u, Soldier)]
        barracks = [b for b in world.get_buildings(TEAM_AI) if isinstance(b, Barracks)]
        base = world.get_base(TEAM_AI)

        # In every state: idle workers go mining
        self.keep_workers_gathering(world, workers)

        if self.state == "build_workers":
            if len(workers) < self.WORKERS_WANTED:
                self.try_produce(world, base)
            else:
                self.state = "build_barracks"

        elif self.state == "build_barracks":
            if not barracks:
                self.try_place_barracks(world, base)
            else:
                self.try_produce(world, barracks[0])
                if len(soldiers) >= self.SOLDIERS_BEFORE_ATTACK:
                    self.state = "attack"

        elif self.state == "attack":
            self.send_soldiers_to_player_base(world, soldiers)
            if barracks:
                self.try_produce(world, barracks[0])

    def keep_workers_gathering(self, world, workers) -> None:
        for worker in workers:
            if worker.gather_target is None and worker.carrying == 0:
                mineral = world.game_map.get_nearest_mineral(worker.x, worker.y)
                if mineral is not None:
                    worker.gather_target = mineral
                    worker.destination = (mineral.x, mineral.y)

    def try_produce(self, world, building) -> None:
        """Start a unit in building, if it is idle and the AI can pay for it."""
        if building is None or building.current_production is not None:
            return
        if world.spend_minerals(TEAM_AI, UNIT_STATS[building.produces]["cost"]):
            building.start_production()

    def try_place_barracks(self, world, base) -> None:
        """The AI cheats a little: its barracks appears at once, no worker needed."""
        if base is None:
            return
        if world.spend_minerals(TEAM_AI, BUILDING_STATS["Barracks"]["cost"]):
            world.spawn(Barracks(world.get_next_id(), TEAM_AI, (base.x - 4, base.y)))

    def send_soldiers_to_player_base(self, world, soldiers) -> None:
        player_base = world.get_base(TEAM_PLAYER)
        if player_base is None:
            return
        for soldier in soldiers:
            if soldier.destination is None:
                soldier.destination = (player_base.x, player_base.y)
                soldier.target = player_base.id
