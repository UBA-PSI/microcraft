"""
MicroCraft, simple version. Start reading here.

Start from the project folder (the one with README.md):

    python -m simple.main               # with sound, if there is an audio device
    python -m simple.main --no-sound    # silent
    python -m simple.main --verbose     # also print every death and spawn

What this file does:
1. create the Game (all rules and game state, simple/core/game.py)
2. create the SimpleRenderer (window, drawing, keyboard, mouse, simple/renderer.py)
3. create the handlers that react to events: explosion and sound
4. run the game loop: read input -> update the game -> draw, until the game is over

Reading order after this file: core/game.py, core/entities.py, core/systems.py,
core/events.py, core/effects_festive.py, core/audio.py.
"""
import argparse

from simple.core.audio import NullAudioHandler, SoundHandler
from simple.core.config import SCREEN_WIDTH, SCREEN_HEIGHT, SOUNDS_DIR, TEAM_PLAYER
from simple.core.game import Game
from simple.core.logger import LoggerHandler
from simple.renderer import SimpleRenderer

# The festive explosion is optional, like a plugin: if core/effects_festive.py
# is missing, the import fails, we catch the ImportError and play without it.
try:
    from simple.core.effects_festive import FestiveExplosionHandler
except ImportError:
    FestiveExplosionHandler = None

CAMERA_SPEED = 15.0     # tiles per second
FRAME_DT = 1.0 / 60     # the renderer draws about 60 frames per second


def main():
    parser = argparse.ArgumentParser(description="MicroCraft, simple version")
    parser.add_argument("--no-sound", action="store_true", help="no music and no sound effects")
    parser.add_argument("--verbose", action="store_true", help="print deaths and spawns in the terminal")
    args = parser.parse_args()

    game = Game()
    game.setup()
    renderer = SimpleRenderer(SCREEN_WIDTH, SCREEN_HEIGHT)

    # Each handler subscribes itself at the event bus in its __init__. The bus keeps it,
    # so the names below are never used again. The combat code knows none of them.
    if FestiveExplosionHandler is not None:
        festive_handler = FestiveExplosionHandler(game.particles)

    if args.no_sound:
        sound_handler = NullAudioHandler()
    else:
        sound_handler = SoundHandler(SOUNDS_DIR)

    if args.verbose:
        logger_handler = LoggerHandler()

    # Start with the player's base in the middle of the window
    player_base = game.world.get_base(TEAM_PLAYER)
    renderer.camera.center_on(player_base.x, player_base.y)

    print("MicroCraft started!")
    print("Controls: WASD/arrow keys move the camera, left click selects or gives an order,")
    print("          Q produces a unit, B builds a barracks (worker selected), Esc quits")

    # try/finally: close window and sound even if the game crashes or you press Ctrl+C
    try:
        run_game_loop(game, renderer)
    except KeyboardInterrupt:
        pass
    finally:
        sound_handler.cleanup()
        renderer.cleanup()      # last: pygame.quit() also closes the sound
        game.cleanup()

    print_result(game)


def run_game_loop(game, renderer):
    """Read input, update the game, draw. Once per frame, until the game is over."""
    while game.running:
        input_state = renderer.handle_input()

        if input_state["quit"]:             # window closed
            break
        if input_state["key_escape"]:
            if game.build_mode:
                game.cancel_build_mode()    # Esc first leaves build mode ...
            else:
                break                       # ... and otherwise ends the game

        if input_state["left_click"]:
            sx, sy = input_state["left_click"]                  # pixels in the window
            wx, wy = renderer.camera.screen_to_world(sx, sy)    # tiles on the map
            game.handle_click(wx, wy)
        if input_state["key_q"]:
            game.request_production()
        if input_state["key_b"]:
            game.start_build_mode()
        move_camera(renderer.camera, input_state)

        game.update()

        renderer.render_frame(
            game.world,
            renderer.camera,
            game.particles,
            game.selected_entity,
            build_mode=game.build_mode
        )


def move_camera(camera, input_state):
    """WASD or arrow keys move the visible part of the map."""
    step = CAMERA_SPEED * FRAME_DT
    if input_state["camera_up"]:
        camera.y -= step
    if input_state["camera_down"]:
        camera.y += step
    if input_state["camera_left"]:
        camera.x -= step
    if input_state["camera_right"]:
        camera.x += step


def print_result(game):
    if not game.world.game_over:
        print("Game ended.")
    elif game.world.winner == TEAM_PLAYER:
        print("Victory! You destroyed the AI's base.")
    else:
        print("Defeat! The AI destroyed your base.")


if __name__ == "__main__":
    main()
