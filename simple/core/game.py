"""
Game: puts world, systems and particles together and handles the player's orders.

main.py creates one Game and calls game.update() once per frame.
update() runs _sim_step() in fixed steps of 1/30 second, and _sim_step()
calls every system (systems.py) once. The methods below update() are what
happens when the player clicks or presses a key; main.py calls them.

Read next: entities.py.
"""
import math
import time

from .config import TEAM_PLAYER, TEAM_AI, SIM_HZ, UNIT_STATS, load_scenario
from .entities import Unit, Worker, Soldier, Building, Base
from .events import event_bus, CommandEvent
from .particle_system import ParticleSystem
from .systems import (
    MovementSystem, CombatSystem, ResourceSystem,
    ProductionSystem, BuildingPlacementSystem, AISystem
)
from .world import World

SELECT_RADIUS = 1.5     # a click within 1.5 tiles of an entity hits it


class Game:
    def __init__(self):
        self.world = World()
        self.particles = ParticleSystem()
        self.running = True

        self.selected_entity = None     # id of the player's selected entity, or None
        self.build_mode = False         # True after B: the next click places a building
        self.build_type = None          # "Barracks" in build mode

        self.movement = MovementSystem()
        self.combat = CombatSystem()
        self.resources = ResourceSystem()
        self.production = ProductionSystem()
        self.building = BuildingPlacementSystem()
        self.ai = AISystem()

        self.sim_dt = 1.0 / SIM_HZ      # length of one simulation step in seconds
        self.sim_accumulator = 0.0      # time that has passed but was not simulated yet
        self.last_time = time.time()

    def setup(self) -> None:
        """Place each team's base and starting workers (data/scenario.json)."""
        scenario = load_scenario()
        spawns = {TEAM_PLAYER: self.world.game_map.player_spawn,
                  TEAM_AI: self.world.game_map.ai_spawn}

        for team in (TEAM_PLAYER, TEAM_AI):
            team_data = scenario["teams"].get(str(team), {})     # JSON keys are strings
            bx, by = team_data.get("base_pos", spawns[team])
            self.world.spawn(Base(self.world.get_next_id(), team, (bx, by)))

            for i in range(scenario.get("starting_workers", 3)):
                pos = (bx + 1 + i, by + 1)
                self.world.spawn(Worker(self.world.get_next_id(), team, pos))

    # --- Running the simulation ---

    def update(self) -> None:
        """Called once per frame by main.py. Simulates as many fixed steps as time has passed.

        Frames come as fast as the computer can draw them; the simulation
        always moves in steps of exactly sim_dt, so units walk at the same
        speed on fast and slow computers.
        """
        now = time.time()
        frame_dt = now - self.last_time
        self.last_time = now

        self.sim_accumulator += frame_dt
        while self.sim_accumulator >= self.sim_dt:
            self._sim_step(self.sim_dt)
            self.sim_accumulator -= self.sim_dt

        self.particles.update(frame_dt)

    def _sim_step(self, dt: float) -> None:
        """One simulation step at fixed timestep"""
        self.world.game_time += dt

        # Update all systems
        self.movement.update(self.world, dt)
        self.combat.update(self.world, dt)
        self.resources.update(self.world, dt)
        self.production.update(self.world, dt)
        self.building.update(self.world, dt)
        self.ai.update(self.world, dt)

        self.world.check_victory()
        if self.world.game_over:
            self.running = False

    # --- The player's input (called from main.py) ---

    def entity_at(self, x: float, y: float):
        """The entity closest to (x, y) within SELECT_RADIUS tiles, or None."""
        best = None
        best_dist = SELECT_RADIUS
        for entity in self.world.entities.values():
            dist = math.dist((entity.x, entity.y), (x, y))
            if dist < best_dist:
                best_dist = dist
                best = entity
        return best

    def handle_click(self, x: float, y: float) -> None:
        """Left click at world position (x, y).

        A click on one of your own entities selects it. Any other click is an
        order for the selected unit (or places the building in build mode).
        """
        clicked = self.entity_at(x, y)
        if not self.build_mode and clicked is not None and clicked.team == TEAM_PLAYER:
            self.selected_entity = clicked.id
        elif self.selected_entity is not None:
            self.issue_command(x, y)

    def issue_command(self, x: float, y: float) -> None:
        """Give the selected unit an order for position (x, y): build, mine, attack or move."""
        unit = self.world.get_entity(self.selected_entity)
        if not isinstance(unit, Unit):
            return      # nothing selected, or a building: buildings do not move

        # What is at the clicked position?
        mineral = self.world.game_map.get_nearest_mineral(x, y)
        near_mineral = mineral is not None and math.dist((mineral.x, mineral.y), (x, y)) <= 1.5
        enemy = self.entity_at(x, y)
        if enemy is not None and enemy.team == unit.team:
            enemy = None

        if self.build_mode and isinstance(unit, Worker):
            # Build: walk there, BuildingPlacementSystem does the rest
            unit.build_target = (self.build_type, x, y)
            unit.gather_target = None
            unit.destination = (x, y)
            self.cancel_build_mode()
        elif isinstance(unit, Worker) and near_mineral:
            # Mine: ResourceSystem takes over
            unit.gather_target = mineral
            unit.destination = (mineral.x, mineral.y)
        elif enemy is not None:
            # Attack (workers just walk there)
            if isinstance(unit, Soldier):
                unit.target = enemy.id
            else:
                unit.gather_target = None
                unit.build_target = None
            unit.destination = (enemy.x, enemy.y)
        else:
            # Move: forget earlier orders, otherwise the systems would send the unit back
            if isinstance(unit, Worker):
                unit.gather_target = None
                unit.build_target = None
            if isinstance(unit, Soldier):
                unit.target = None
            unit.destination = (x, y)

        event_bus.publish(CommandEvent(entity_id=unit.id, team=unit.team))

    def start_build_mode(self) -> None:
        """Key B: if one of your workers is selected, the next click places a Barracks."""
        entity = self.world.get_entity(self.selected_entity)
        if isinstance(entity, Worker) and entity.team == TEAM_PLAYER:
            self.build_mode = True
            self.build_type = "Barracks"

    def cancel_build_mode(self) -> None:
        self.build_mode = False
        self.build_type = None

    def request_production(self) -> bool:
        """Key Q: the selected building starts a unit, if you can pay for it."""
        building = self.world.get_entity(self.selected_entity)
        if not isinstance(building, Building) or building.team != TEAM_PLAYER:
            return False
        if building.current_production is not None:
            return False    # busy: one unit at a time

        cost = UNIT_STATS[building.produces]["cost"]
        if not self.world.spend_minerals(TEAM_PLAYER, cost):
            print(f"Not enough minerals! Need {cost}, have {self.world.get_minerals(TEAM_PLAYER)}")
            return False

        building.start_production()
        return True

    def cleanup(self) -> None:
        self.particles.clear()
