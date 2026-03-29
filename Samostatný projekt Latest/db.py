import hashlib
import json
import os
import sqlite3

DB_FILE = "game.db"
LEGACY_JSON = "accounts.json"


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _ensure_role(conn, role_name: str) -> int:
    conn.execute("INSERT OR IGNORE INTO roles(name) VALUES (?)", (role_name,))
    row = conn.execute("SELECT id FROM roles WHERE name = ?", (role_name,)).fetchone()
    return int(row["id"])


def _assign_role(conn, user_id: int, role_name: str) -> None:
    role_id = _ensure_role(conn, role_name)
    conn.execute(
        "INSERT OR IGNORE INTO user_roles(user_id, role_id) VALUES (?, ?)",
        (user_id, role_id),
    )


def _ensure_admin_account(conn) -> None:
    admin_hash = hash_password("admin")

    row = conn.execute(
        "SELECT id FROM users WHERE username = ?",
        ("admin",),
    ).fetchone()

    if row:
        admin_id = int(row["id"])
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (admin_hash, admin_id),
        )
    else:
        cur = conn.execute(
            "INSERT INTO users(username, password_hash) VALUES (?, ?)",
            ("admin", admin_hash),
        )
        admin_id = int(cur.lastrowid)

    _assign_role(conn, admin_id, "admin")


def _migrate_legacy_json_if_needed(conn) -> None:
    existing = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    if existing > 0:
        return

    if not os.path.exists(LEGACY_JSON):
        return

    try:
        with open(LEGACY_JSON, "r", encoding="utf-8") as f:
            legacy = json.load(f)
    except Exception:
        return

    users_blob = legacy.get("users") if isinstance(legacy, dict) and "users" in legacy else legacy
    if not isinstance(users_blob, dict):
        return

    player_role_id = _ensure_role(conn, "player")

    for username, info in users_blob.items():
        if not username or not isinstance(info, dict):
            continue

        pw_hash = info.get("password_hash")
        if not pw_hash and info.get("password"):
            pw_hash = hash_password(str(info["password"]))

        if not pw_hash:
            continue

        conn.execute(
            "INSERT OR IGNORE INTO users(username, password_hash) VALUES (?, ?)",
            (username, pw_hash),
        )

        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if row:
            user_id = int(row["id"])
            conn.execute(
                "INSERT OR IGNORE INTO user_roles(user_id, role_id) VALUES (?, ?)",
                (user_id, player_role_id),
            )

            kills = int(info.get("kills", 0) or 0)
            if kills > 0:
                conn.execute(
                    "INSERT INTO game_runs(user_id, kills) VALUES (?, ?)",
                    (user_id, kills),
                )

    conn.commit()


def init_db():
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS user_roles (
                user_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                PRIMARY KEY (user_id, role_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS game_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                kills INTEGER NOT NULL DEFAULT 0,
                ended_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_game_runs_user_id ON game_runs(user_id);
            CREATE INDEX IF NOT EXISTS idx_game_runs_kills ON game_runs(kills);
            """
        )

        _ensure_role(conn, "player")
        _ensure_role(conn, "admin")
        _migrate_legacy_json_if_needed(conn)
        _ensure_admin_account(conn)
        conn.commit()


def create_user(username: str, password: str):
    username = username.strip()
    if not username or not password:
        return False, "Username and password required"

    with connect() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?)",
                (username, hash_password(password)),
            )
            user_id = int(cur.lastrowid)
            _assign_role(conn, user_id, "player")
            conn.commit()
            return True, "Account created"
        except sqlite3.IntegrityError:
            return False, "Account already exists"


def authenticate_user(username: str, password: str):
    username = username.strip()

    with connect() as conn:
        row = conn.execute(
            """
            SELECT
                u.id,
                u.username,
                u.password_hash,
                EXISTS (
                    SELECT 1
                    FROM user_roles ur
                    JOIN roles r ON r.id = ur.role_id
                    WHERE ur.user_id = u.id AND r.name = 'admin'
                ) AS is_admin
            FROM users u
            WHERE u.username = ?
            """,
            (username,),
        ).fetchone()

        if not row:
            return None

        if row["password_hash"] != hash_password(password):
            return None

        return {
            "id": int(row["id"]),
            "username": row["username"],
            "is_admin": bool(row["is_admin"]),
        }


def record_run(username: str, kills: int):
    if not username:
        return

    with connect() as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        if not row:
            return

        conn.execute(
            "INSERT INTO game_runs(user_id, kills) VALUES (?, ?)",
            (int(row["id"]), int(kills)),
        )
        conn.commit()


def get_leaderboard(limit: int | None = None):
    sql = """
        SELECT
            u.username AS name,
            COALESCE(MAX(gr.kills), 0) AS kills
        FROM users u
        LEFT JOIN game_runs gr ON gr.user_id = u.id
        GROUP BY u.id, u.username
        ORDER BY kills DESC, u.username ASC
    """
    params = ()

    if limit is not None:
        sql += " LIMIT ?"
        params = (int(limit),)

    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()

    return [
        {"name": row["name"], "kills": int(row["kills"])}
        for row in rows
    ]


def list_users():
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT
                u.username,
                u.created_at,
                EXISTS (
                    SELECT 1
                    FROM user_roles ur
                    JOIN roles r ON r.id = ur.role_id
                    WHERE ur.user_id = u.id AND r.name = 'admin'
                ) AS is_admin
            FROM users u
            ORDER BY u.username ASC
            """
        ).fetchall()

    return [
        {
            "username": row["username"],
            "created_at": row["created_at"],
            "is_admin": bool(row["is_admin"]),
        }
        for row in rows
    ]


def delete_user(username: str):
    username = username.strip()
    if not username:
        return

    with connect() as conn:
        conn.execute("DELETE FROM users WHERE username = ?", (username,))
        conn.commit()