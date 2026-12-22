# MicroCraft

Ein kleines Echtzeit-Strategiespiel im Stil von StarCraft, geschrieben in Python mit Pygame. Arbeiter sammeln Mineralien, Soldaten kämpfen, wer die gegnerische Basis zerstört, gewinnt.

MicroCraft gehört zur Lehrveranstaltung Inf-Einf-B an der Universität Bamberg. Es zeigt, wie ein größeres Python-Programm aufgebaut ist, das funktioniert: Klassen und Vererbung, ein Ereignisbus (Inversion of Control), Duck Typing, Daten in JSON-Dateien. Gelernt wird durch Lesen. Einen Rundgang durch den Code gibt es auf der Kursseite: [MicroCraft von innen](https://inf.zone/lectures/7-python-contd/microcraft-walkthrough/).

## Starten

Sie brauchen Python 3.10 oder neuer (getestet mit 3.12 und 3.15) und ein Terminal. Das Spiel öffnet ein eigenes Fenster, im Codespace und im Dev Container geht das nicht.

```bash
git clone https://github.com/UBA-PSI/microcraft.git
cd microcraft
python3 -m venv venv              # Windows: py -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt   # pygame-ce und numpy

python -m simple.main             # einfache Fassung: Kreise und Rechtecke
python -m full.main               # volle Fassung: Grafik, Musik, Nebel des Krieges
```

`pygame-ce` ist die Community-Ausgabe von Pygame (im Code weiter `import pygame`). Ist in derselben venv schon das alte Paket `pygame` installiert, entfernen Sie es vorher mit `pip uninstall pygame`.

Optionen:

| Befehl | Wirkung |
|---|---|
| `python -m simple.main --no-sound` | ohne Musik und Soundeffekte |
| `python -m simple.main --verbose` | gibt jeden Tod und jede neue Einheit im Terminal aus |
| `python -m full.main --verbose` | gibt die Ereignisse im Terminal aus |
| `python -m full.main --debug` | ohne Nebel des Krieges, Entscheidungen der KI in `ai_debug.log` |
| `python -m full.main --xmas` | festliche Explosionen |

## Steuerung

| Taste | Aktion |
|---|---|
| WASD / Pfeiltasten | Kamera bewegen |
| linke Maustaste | eigene Einheit oder eigenes Gebäude wählen; sonst Befehl an die gewählte Einheit (gehen, Mineral abbauen, angreifen) |
| Q | gewähltes Gebäude produziert eine Einheit (Basis: Worker, Kaserne: Soldier) |
| B | Kaserne bauen (ein Worker ist gewählt), danach auf den Bauplatz klicken |
| Esc | Baumodus verlassen, sonst Spiel beenden |
| R | nach Spielende neue Runde (nur `full`) |

In der vollen Fassung wählen Sie mit gedrückter linker Maustaste mehrere Einheiten auf einmal.

## Aufbau

```
microcraft/
├── simple/                  einfache Fassung, zum Lesen gedacht
│   ├── main.py              Start und Spielschleife: hier anfangen
│   ├── renderer.py          Fenster, Zeichnen, Tastatur und Maus (SimpleRenderer)
│   └── core/                Spiellogik, zeichnet nichts
│       ├── game.py          Game: setzt alles zusammen, Befehle des Spielers
│       ├── entities.py      Entity, Unit, Worker, Soldier, Building, Base, Barracks
│       ├── systems.py       die Regeln: Bewegung, Kampf, Abbau, Produktion, Bauen, KI
│       ├── events.py        Ereignisse (DeathEvent, …) und der EventBus
│       ├── effects_festive.py  FestiveExplosionHandler: Feuerwerk beim Tod einer Einheit
│       ├── audio.py         SoundHandler und NullAudioHandler
│       ├── logger.py        LoggerHandler (--verbose)
│       ├── world.py         World: alle Einheiten, Mineralien, Spielende
│       ├── map_loader.py    Karte aus data/map.csv, MineralPatch
│       ├── particle_system.py  Partikel für Explosionen
│       └── config.py        Konstanten, lädt data/units.json und data/buildings.json
├── full/                    volle Fassung: dieselben Ideen, mehr Funktionen
│   ├── main.py              Start und Spielschleife
│   ├── renderer.py          PygameRenderer: Sprites, Musik, HUD
│   └── core/                A*-Wegsuche, Nebel des Krieges, KI mit sechs Zuständen, rund 20 Ereignisse
├── data/                    Werte des Spiels: units.json, buildings.json, scenario.json, map.csv
├── assets/                  Grafik und Musik
└── tests/                   pytest
```

## In welcher Reihenfolge lesen

Lesen Sie die einfache Fassung, `simple/`. Jede Datei beginnt mit einem Kommentar, wozu sie da ist; die meisten nennen am Ende, was Sie als Nächstes lesen.

1. `simple/main.py`: Was beim Start passiert und die Spielschleife (Eingabe lesen, Spiel weiterrechnen, zeichnen).
2. `simple/core/game.py`: `Game.update()` und `_sim_step()`, die alle Systeme in fester Reihenfolge aufrufen; was ein Mausklick bewirkt.
3. `simple/core/entities.py`: die Klassen der Einheiten und Gebäude. Die Zahlen dazu stehen in `data/units.json`.
4. `simple/core/systems.py`: die Regeln, je System eine Klasse mit `update(world, dt)`. Im `CombatSystem` steht, was beim Tod einer Einheit passiert.
5. `simple/core/events.py`: der `EventBus` mit `subscribe` und `publish`.
6. `simple/core/effects_festive.py` und `simple/core/audio.py`: zwei Zuhörer am Bus.
7. `simple/renderer.py`: wie gezeichnet wird. Das brauchen Sie nur, wenn Sie das Aussehen ändern wollen.

Ein paar Dinge im Code kamen in der Vorlesung nicht vor. Die Kommentare im Code erklären sie dort, wo sie zuerst auftauchen: `@dataclass` (`events.py`), `field(default_factory=…)` (`map_loader.py`), `@property` (`particle_system.py`), `*args` und `**kwargs` (`audio.py`). Typhinweise wie `dt: float` oder `-> None` sagen, was hinein- und herauskommt; Python prüft sie nicht, Sie können sie überlesen.

Zum Ausprobieren: Setzen Sie in `data/units.json` beim Worker `"speed"` auf `10`, oder kommentieren Sie in `simple/main.py` die beiden Zeilen `if FestiveExplosionHandler is not None:` und `festive_handler = FestiveExplosionHandler(game.particles)` aus. Was passiert, und warum ändert sich am Kampfcode nichts?

## Tests

```bash
python -m pytest -q
```

Die Tests öffnen kein Fenster. `tests/test_simple_game.py` zeigt an der einfachen Fassung, wie ein pytest-Test aussieht.

## Audio

### Musik

Music by **Scott Buckley** - CC-BY 4.0 - https://www.scottbuckley.com.au

Die Musik ist im Repository enthalten und kann weiterverbreitet werden.

### Sound-Effekte

Sound-Effekte von **Shapeforms Audio** sind **NICHT im Repository enthalten** (Lizenz erlaubt keine Open-Source-Redistribution).

Setup:
1. Download von https://shapeforms.itch.io/shapeforms-audio-free-sfx
2. `.wav`-Dateien direkt in `assets/sounds/sfx/` kopieren (keine Unterordner)

Details siehe `assets/sounds/sfx/README.md`.

## Credits

### Code
Entwickelt mit **Claude Code** (Anthropic)

### Grafik
Sprites generiert mit **Google Imagen 3** (Nano Banana Pro)

#