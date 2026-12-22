"""
SimpleRenderer: the window. Draws the world with circles, triangles and
rectangles and reads keyboard and mouse.

The game logic (simple/core/) never draws anything and never reads a key.
main.py asks the renderer for the input, passes it to the game, and lets the
renderer draw the result. The full version has its own renderer with
sprites and music, PygameRenderer in full/renderer.py.

The two renderers share no parent class. They have methods with the same
names that a game loop calls:

    renderer.handle_input()     -> dict, e.g. {"quit": False, "left_click": (x, y), ...}
    renderer.render_frame(...)  draws one picture
    renderer.cleanup()          closes the window
    renderer.camera             which part of the map is visible

Any object with these methods would do. That is duck typing: "If it walks
like a duck and quacks like a duck, it is a duck."
"""
import pygame

from .core.config import TILE_WALL, TEAM_PLAYER
from .core.entities import Unit, Soldier, Building, Barracks


class Camera:
    """Which part of the map is visible. (x, y) is the world position in the middle of the window."""

    def __init__(self, screen_width: int, screen_height: int, tile_size: int = 32):
        self.x = 0.0
        self.y = 0.0
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.tile_size = tile_size

    def world_to_screen(self, wx: float, wy: float) -> tuple:
        """Convert world coordinates to screen coordinates"""
        sx = (wx - self.x) * self.tile_size + self.screen_width // 2
        sy = (wy - self.y) * self.tile_size + self.screen_height // 2
        return int(sx), int(sy)

    def screen_to_world(self, sx: int, sy: int) -> tuple:
        """Convert screen coordinates to world coordinates"""
        wx = (sx - self.screen_width // 2) / self.tile_size + self.x
        wy = (sy - self.screen_height // 2) / self.tile_size + self.y
        return wx, wy

    def center_on(self, wx: float, wy: float) -> None:
        """Center camera on world position"""
        self.x = wx
        self.y = wy


class SimpleRenderer:
    """Draws units as circles (workers) and triangles (soldiers), buildings as rectangles."""

    # Colors
    COLOR_BG = (20, 20, 30)
    COLOR_GROUND = (60, 100, 60)  # Grass green
    COLOR_WALL = (80, 80, 70)     # Rock gray
    COLOR_MINERAL = (100, 200, 255)
    COLOR_PLAYER = (52, 152, 219)  # Blue
    COLOR_AI = (231, 76, 60)       # Red
    COLOR_SELECTION = (255, 255, 100)
    COLOR_HEALTH_BG = (60, 60, 60)
    COLOR_HEALTH_GREEN = (100, 200, 100)

    def __init__(self, width: int = 1024, height: int = 768, tile_size: int = 48):
        """Open the window. tile_size is the size of one map tile in pixels."""
        pygame.init()
        pygame.display.set_caption("MicroCraft (Simple Renderer)")

        self.width = width
        self.height = height
        self.tile_size = tile_size

        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.camera = Camera(width, height, tile_size)

    def render_frame(self, world, camera, particles, selected_id, build_mode: bool = False) -> None:
        """Draw one picture of the game and show it.

        selected_id is the id of the selected entity (or None), it gets a yellow outline.
        """
        self.screen.fill(self.COLOR_BG)

        # Draw terrain (simple rectangles)
        self._draw_terrain(world.game_map, camera)

        # Draw mineral patches
        self._draw_minerals(world, camera)

        # Draw entities
        self._draw_entities(world, camera, selected_id)

        # Draw particles
        self._draw_particles(particles, camera)

        # Draw simple UI
        self._draw_ui(world, build_mode)

        pygame.display.flip()
        self.clock.tick(60)     # wait so that we draw at most 60 frames per second

    def _draw_terrain(self, game_map, camera) -> None:
        """Draw terrain as simple colored rectangles."""
        # Calculate visible tile range
        half_w = self.width // 2 // self.tile_size + 2
        half_h = self.height // 2 // self.tile_size + 2

        center_tx = int(camera.x)
        center_ty = int(camera.y)

        for ty in range(center_ty - half_h, center_ty + half_h + 1):
            for tx in range(center_tx - half_w, center_tx + half_w + 1):
                # Check bounds
                if not (0 <= tx < game_map.width and 0 <= ty < game_map.height):
                    continue

                tile = game_map.tiles[ty][tx]
                sx, sy = camera.world_to_screen(tx, ty)

                # Choose color based on tile type
                if tile == TILE_WALL:
                    color = self.COLOR_WALL
                else:  # Ground
                    color = self.COLOR_GROUND

                pygame.draw.rect(
                    self.screen, color,
                    (sx, sy, self.tile_size, self.tile_size)
                )

    def _draw_minerals(self, world, camera) -> None:
        """Draw mineral patches as cyan diamonds."""
        for mineral in world.game_map.minerals:
            if mineral.depleted:
                continue

            sx, sy = camera.world_to_screen(mineral.x, mineral.y)
            size = int(self.tile_size * 0.4)

            # Draw as diamond shape
            points = [
                (sx, sy - size),
                (sx + size, sy),
                (sx, sy + size),
                (sx - size, sy)
            ]
            pygame.draw.polygon(self.screen, self.COLOR_MINERAL, points)

    def _draw_entities(self, world, camera, selected_id) -> None:
        """Workers are circles, soldiers triangles, buildings rectangles."""
        for entity in world.entities.values():
            if not entity.alive:
                continue

            sx, sy = camera.world_to_screen(entity.x, entity.y)

            # Choose color based on team
            color = self.COLOR_PLAYER if entity.team == TEAM_PLAYER else self.COLOR_AI
            is_selected = entity.id == selected_id

            if isinstance(entity, Unit):
                radius = int(self.tile_size * 0.3)

                if isinstance(entity, Soldier):
                    # Draw triangle pointing right
                    points = [
                        (sx + radius, sy),           # Right point
                        (sx - radius, sy - radius),  # Top-left
                        (sx - radius, sy + radius),  # Bottom-left
                    ]
                    pygame.draw.polygon(self.screen, color, points)
                    # Selection ring for triangle
                    if is_selected:
                        pygame.draw.polygon(
                            self.screen, self.COLOR_SELECTION, points, 2
                        )
                else:
                    # Workers are circles
                    pygame.draw.circle(self.screen, color, (sx, sy), radius)
                    # Selection ring
                    if is_selected:
                        pygame.draw.circle(
                            self.screen, self.COLOR_SELECTION,
                            (sx, sy), radius + 3, 2
                        )

            elif isinstance(entity, Building):
                # Base is square, Barracks is a wider rectangle
                if isinstance(entity, Barracks):
                    # Barracks: wider rectangle
                    width = int(self.tile_size * 2.0)
                    height = int(self.tile_size * 1.2)
                else:
                    # Base: square
                    width = int(self.tile_size * 1.5)
                    height = int(self.tile_size * 1.5)

                rect = pygame.Rect(
                    sx - width // 2, sy - height // 2,
                    width, height
                )
                pygame.draw.rect(self.screen, color, rect)

                # Selection border
                if is_selected:
                    pygame.draw.rect(
                        self.screen, self.COLOR_SELECTION,
                        rect.inflate(6, 6), 2
                    )

                # Production progress bar
                if entity.current_production:
                    bar_w = width
                    bar_h = 6
                    bar_x = sx - width // 2
                    bar_y = sy + height // 2 + 4

                    # Background
                    pygame.draw.rect(
                        self.screen, self.COLOR_HEALTH_BG,
                        (bar_x, bar_y, bar_w, bar_h)
                    )
                    # Progress
                    progress_w = int(bar_w * entity.production_progress)
                    pygame.draw.rect(
                        self.screen, self.COLOR_HEALTH_GREEN,
                        (bar_x, bar_y, progress_w, bar_h)
                    )

            # Health bar for all entities
            self._draw_health_bar(entity, sx, sy)

    def _draw_health_bar(self, entity, sx: int, sy: int) -> None:
        """Draw health bar above entity."""
        bar_w = 30
        bar_h = 4
        bar_x = sx - bar_w // 2
        bar_y = sy - int(self.tile_size * 0.5)

        # Background
        pygame.draw.rect(
            self.screen, self.COLOR_HEALTH_BG,
            (bar_x, bar_y, bar_w, bar_h)
        )

        # Health (green portion)
        health_pct = entity.hp / entity.max_hp
        health_w = int(bar_w * health_pct)
        pygame.draw.rect(
            self.screen, self.COLOR_HEALTH_GREEN,
            (bar_x, bar_y, health_w, bar_h)
        )

    def _draw_particles(self, particles, camera) -> None:
        """Draw particle effects."""
        for p in particles.particles:
            if not p.alive:
                continue

            sx, sy = camera.world_to_screen(p.x, p.y)

            # Parse color if it's a hex string
            color = p.color
            if isinstance(color, str) and color.startswith('#'):
                color = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))

            # Draw as circle
            size = max(1, int(p.size))
            pygame.draw.circle(self.screen, color, (sx, sy), size)

    def _draw_ui(self, world, build_mode: bool = False) -> None:
        """Draw simple HUD."""
        # Minerals counter
        minerals = world.get_minerals(1)  # Player team
        text = f"Minerals: {minerals}"
        text_surface = self.font.render(text, True, (255, 255, 255))
        self.screen.blit(text_surface, (10, 10))

        # Build mode hint
        if build_mode:
            hint_text = "Click where to place Barracks (ESC to cancel)"
            hint_surface = self.font.render(hint_text, True, (255, 255, 100))
            self.screen.blit(hint_surface, (10, 40))

        # Controls hint
        hint = "WASD: Move | LMB: Select/Command | Q: Produce | B: Build"
        hint_surface = self.font.render(hint, True, (150, 150, 150))
        self.screen.blit(hint_surface, (10, self.height - 30))

    def handle_input(self) -> dict:
        """Read keyboard and mouse since the last frame and return what happened.

        'quit' is True when the window was closed, 'key_escape' when Esc was pressed.
        """
        result = {
            'quit': False,
            'key_escape': False,
            'left_click': None,
            'right_click': None,
            'key_q': False,
            'key_b': False,
            'mouse_pos': pygame.mouse.get_pos(),
            'camera_up': False,
            'camera_down': False,
            'camera_left': False,
            'camera_right': False,
        }

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                result['quit'] = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    result['key_escape'] = True
                elif event.key == pygame.K_q:
                    result['key_q'] = True
                elif event.key == pygame.K_b:
                    result['key_b'] = True
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:  # Left click
                    result['left_click'] = event.pos
                elif event.button == 3:  # Right click
                    result['right_click'] = event.pos

        # Continuous key state for camera movement
        keys = pygame.key.get_pressed()
        result['camera_up'] = keys[pygame.K_w] or keys[pygame.K_UP]
        result['camera_down'] = keys[pygame.K_s] or keys[pygame.K_DOWN]
        result['camera_left'] = keys[pygame.K_a] or keys[pygame.K_LEFT]
        result['camera_right'] = keys[pygame.K_d] or keys[pygame.K_RIGHT]

        return result

    def cleanup(self) -> None:
        """Close the window."""
        pygame.quit()
