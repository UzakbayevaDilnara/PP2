from config import DB_CONFIG

try:
    import psycopg2
except ImportError:
    psycopg2 = None

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id       SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS game_sessions (
    id            SERIAL PRIMARY KEY,
    player_id     INTEGER REFERENCES players(id),
    score         INTEGER   NOT NULL,
    level_reached INTEGER   NOT NULL,
    played_at     TIMESTAMP DEFAULT NOW()
);
"""


class Database:
    def __init__(self):
        self.conn = None
        self.error = ""
        self.connect()

    @property
    def ok(self):
        return self.conn is not None

    def connect(self):
        if psycopg2 is None:
            self.error = "psycopg2 is not installed"
            return
        try:
            self.conn = psycopg2.connect(connect_timeout=3, **DB_CONFIG)
            self.conn.autocommit = True
            with self.conn.cursor() as cur:
                cur.execute(SCHEMA)
        except Exception as exc:
            self.conn = None
            self.error = str(exc).strip().splitlines()[0] if str(exc).strip() else "connection failed"

    def _run(self, sql, params=(), fetch=None):
        if not self.ok:
            return None
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params)
                if fetch == "one":
                    return cur.fetchone()
                if fetch == "all":
                    return cur.fetchall()
                return True
        except Exception as exc:
            self.error = str(exc).strip().splitlines()[0] if str(exc).strip() else "query failed"
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None
            return None

    def get_player_id(self, username):
        row = self._run(
            "INSERT INTO players (username) VALUES (%s) "
            "ON CONFLICT (username) DO UPDATE SET username = EXCLUDED.username "
            "RETURNING id",
            (username,), fetch="one")
        return row[0] if row else None

    def save_result(self, username, score, level):
        player_id = self.get_player_id(username)
        if player_id is None:
            return False
        return bool(self._run(
            "INSERT INTO game_sessions (player_id, score, level_reached) VALUES (%s, %s, %s)",
            (player_id, int(score), int(level))))

    def personal_best(self, username):
        row = self._run(
            "SELECT COALESCE(MAX(s.score), 0) FROM game_sessions s "
            "JOIN players p ON p.id = s.player_id WHERE p.username = %s",
            (username,), fetch="one")
        return int(row[0]) if row else 0

    def top10(self):
        rows = self._run(
            "SELECT p.username, s.score, s.level_reached, s.played_at "
            "FROM game_sessions s JOIN players p ON p.id = s.player_id "
            "ORDER BY s.score DESC, s.played_at ASC LIMIT 10",
            fetch="all")
        return rows or []

    def close(self):
        if self.conn is not None:
            self.conn.close()
            self.conn = None

