"""
Sound: SoundHandler plays sound effects and music, NullAudioHandler stays silent.

SoundHandler is another subscriber at the event bus, like the
FestiveExplosionHandler: it plays a sound on DeathEvent, AttackEvent,
CommandEvent and GatherStartEvent. Nobody calls it directly.

The sound effects are not in the repository (their licence does not allow
it, see assets/sounds/sfx/README.md). Missing files are skipped, the game
then simply stays quiet. The music (assets/sounds/ingame/) is included.

NullAudioHandler has the same methods as SoundHandler, and each of them
does nothing. main.py uses it with --no-sound. The two classes share no
parent class; main.py only calls sound_handler.cleanup() and does not care
which class the object comes from. That is duck typing.

The events it listens to are published in systems.py and game.py.

Read next: ../renderer.py, only if you want to change how things look.
The reading order ends here.
"""
from pathlib import Path

import pygame

from .events import event_bus, DeathEvent, AttackEvent, CommandEvent, GatherStartEvent


class SoundHandler:
    """Plays a sound for game events and loops background music."""

    # Sound files, relative to assets/sounds/
    SOUND_FILES = {
        "command": "sfx/BUTTON_12.wav",
        "gather": "sfx/Short Transient Burst_01.wav",
        "attack": "sfx/BLLTRico_Ricochet Metallic_04.wav",
        "death_unit": "sfx/EXPLDsgn_Explosion Impact_14.wav",
        "death_building": "sfx/Impact Asteroid Debris Tail_03.wav",
    }
    MUSIC_FILE = "ingame/sb_vengeance.mp3"

    def __init__(self, sounds_dir: Path):
        self.sounds = {}        # name -> pygame.mixer.Sound, only for files that exist
        self.enabled = False

        try:
            pygame.mixer.init()
        except pygame.error as e:
            print(f"No sound: {e}")
            return              # no audio device: stay silent, subscribe to nothing

        self.enabled = True
        self._load_sounds(sounds_dir)
        self._start_music(sounds_dir)

        # Subscribe to events, like the FestiveExplosionHandler
        event_bus.subscribe(DeathEvent, self.on_death)
        event_bus.subscribe(AttackEvent, self.on_attack)
        event_bus.subscribe(CommandEvent, self.on_command)
        event_bus.subscribe(GatherStartEvent, self.on_gather_start)

    def _load_sounds(self, sounds_dir: Path) -> None:
        """Load every sound file that exists; skip the others."""
        for name, filename in self.SOUND_FILES.items():
            path = sounds_dir / filename
            if not path.exists():
                continue
            try:
                sound = pygame.mixer.Sound(str(path))
            except pygame.error:
                continue        # broken file: skip it
            sound.set_volume(0.3)
            self.sounds[name] = sound

    def _start_music(self, sounds_dir: Path) -> None:
        """Loop the background music, if the file is there."""
        path = sounds_dir / self.MUSIC_FILE
        if not path.exists():
            return
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(0.4)
            pygame.mixer.music.play(-1)     # -1: repeat forever
        except pygame.error:
            pass                            # music is optional

    def play(self, name: str) -> None:
        """Play the sound called name, if it was loaded."""
        if name in self.sounds:
            self.sounds[name].play()

    # The event handlers: each one is called by the event bus with the event

    def on_death(self, event: DeathEvent) -> None:
        if event.kind in ("Base", "Barracks"):
            self.play("death_building")
        else:
            self.play("death_unit")

    def on_attack(self, event: AttackEvent) -> None:
        self.play("attack")

    def on_command(self, event: CommandEvent) -> None:
        if event.team == 1:     # only for the player's own orders
            self.play("command")

    def on_gather_start(self, event: GatherStartEvent) -> None:
        self.play("gather")

    def cleanup(self) -> None:
        """Stop the music and close the audio device."""
        if self.enabled and pygame.mixer.get_init():
            pygame.mixer.music.stop()
            pygame.mixer.quit()


class NullAudioHandler:
    """Same methods as SoundHandler, but silent (for --no-sound and tests).

    It does not subscribe to any event, so nothing is called on it during the game.
    """

    # *args and **kwargs accept any positional and keyword arguments and ignore
    # them, so NullAudioHandler(...) can be created with the same arguments as
    # SoundHandler(...).
    def __init__(self, *args, **kwargs):
        self.enabled = False

    def play(self, name: str) -> None:
        pass

    def on_death(self, event) -> None:
        pass

    def on_attack(self, event) -> None:
        pass

    def on_command(self, event) -> None:
        pass

    def on_gather_start(self, event) -> None:
        pass

    def cleanup(self) -> None:
        pass
