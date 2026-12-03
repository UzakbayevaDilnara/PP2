import os

CELL = 24
COLS, ROWS = 25, 25
HUD_H = 64
WIDTH = COLS * CELL
HEIGHT = ROWS * CELL + HUD_H
FPS = 60

FOOD_PER_LEVEL = 5
BASE_STEP_MS = 150
STEP_MS_PER_LEVEL = 10
MIN_STEP_MS = 60

FOOD_TYPES = {
    1: ((90, 220, 90), 60, None),
    2: ((80, 170, 255), 30, 7000),
    3: ((255, 210, 0), 10, 5000),
}

POISON_COLOR = (120, 0, 20)
POISON_EVERY_MS = (6000, 11000)
POISON_LIFETIME_MS = 8000

POWERUP_LIFETIME_MS = 8000
POWERUP_EVERY_MS = (7000, 12000)
EFFECT_MS = 5000
SPEED_BOOST_FACTOR = 0.6
SLOW_MOTION_FACTOR = 1.7
POWERUPS = {
    "speed": ((255, 140, 0), "Speed boost"),
    "slow": ((150, 110, 255), "Slow motion"),
    "shield": ((60, 210, 255), "Shield"),
}

OBSTACLE_START_LEVEL = 3
SAFE_RADIUS = 3

BG = (18, 22, 30)
GRID = (32, 38, 50)
WALL = (95, 100, 120)
WHITE = (255, 255, 255)
GREY = (160, 165, 180)
ACCENT = (255, 200, 0)
RED = (235, 70, 70)
PANEL = (30, 36, 54)

DB_CONFIG = {
    "host": os.environ.get("PGHOST", "localhost"),
    "port": int(os.environ.get("PGPORT", 5432)),
    "dbname": os.environ.get("PGDATABASE", "snake_db"),
    "user": os.environ.get("PGUSER", "postgres"),
    "password": os.environ.get("PGPASSWORD", "postgres"),
}

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")
DEFAULT_SETTINGS = {"snake_color": [60, 200, 90], "grid": True, "sound": True}


def load_settings():
    import json
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = {}
    if isinstance(data, dict):
        color = data.get("snake_color")
        if isinstance(color, (list, tuple)) and len(color) == 3:
            settings["snake_color"] = [max(0, min(255, int(c))) for c in color]
        for key in ("grid", "sound"):
            if isinstance(data.get(key), bool):
                settings[key] = data[key]
    return settings


def save_settings(settings):
    import json
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2)

