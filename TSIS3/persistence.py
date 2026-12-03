import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
LEADERBOARD_FILE = os.path.join(BASE_DIR, "leaderboard.json")

DEFAULT_SETTINGS = {
    "sound": True,
    "car_color": "red",
    "difficulty": "normal",
    "player_name": "",
}

TOP_N = 10


def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path) 


# ---------------- settings ----------------
def load_settings():
    data = _read_json(SETTINGS_FILE, {})
    settings = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        for key in DEFAULT_SETTINGS:
            if key in data:
                settings[key] = data[key]
    return settings


def save_settings(settings):
    _write_json(SETTINGS_FILE, settings)


# ---------------- leaderboard ----------------
def load_leaderboard():
    data = _read_json(LEADERBOARD_FILE, [])
    if not isinstance(data, list):
        return []
    entries = [e for e in data if isinstance(e, dict) and "score" in e]
    entries.sort(key=lambda e: (-e.get("score", 0), -e.get("distance", 0)))
    return entries[:TOP_N]


def add_score(name, score, distance, coins):
    entries = load_leaderboard()
    entry = {"name": name or "Player", "score": int(score),
             "distance": int(distance), "coins": int(coins)}
    entries.append(entry)
    entries.sort(key=lambda e: (-e.get("score", 0), -e.get("distance", 0)))
    entries = entries[:TOP_N]
    _write_json(LEADERBOARD_FILE, entries)
    for i, e in enumerate(entries):
        if e is entry:
            return i + 1
    return None
