import sqlite3
import config


def get_connection():
    return sqlite3.connect(config.DB_FILE)


def init_db():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tracked_users (
                telegram_id INTEGER PRIMARY KEY,
                osu_username TEXT,
                main_osu_username TEXT,
                tracked_osu_username TEXT,
                last_global_rank INTEGER,
                last_country_rank INTEGER,
                country_code TEXT,
                update_interval_minutes INTEGER NOT NULL DEFAULT 60,
                top_country_code TEXT NOT NULL DEFAULT 'RU',
                last_check_at TEXT,
                last_notified_at TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS rank_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER NOT NULL,
                checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                global_rank INTEGER,
                country_rank INTEGER,
                country_code TEXT,
                pp REAL,
                FOREIGN KEY (telegram_id) REFERENCES tracked_users (telegram_id)
            )
        """)

        conn.commit()

    ensure_columns()


def ensure_columns():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("PRAGMA table_info(tracked_users)")
        columns = [row[1] for row in cursor.fetchall()]

        if "osu_username" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN osu_username TEXT
            """)

        if "main_osu_username" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN main_osu_username TEXT
            """)

        if "tracked_osu_username" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN tracked_osu_username TEXT
            """)

        if "update_interval_minutes" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN update_interval_minutes INTEGER NOT NULL DEFAULT 60
            """)

        if "top_country_code" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN top_country_code TEXT NOT NULL DEFAULT 'RU'
            """)

        if "last_check_at" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN last_check_at TEXT
            """)

        if "last_notified_at" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN last_notified_at TEXT
            """)

        if "created_at" not in columns:
            cursor.execute("""
                ALTER TABLE tracked_users
                ADD COLUMN created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            """)

        cursor.execute("""
            UPDATE tracked_users
            SET tracked_osu_username = osu_username
            WHERE tracked_osu_username IS NULL
              AND osu_username IS NOT NULL
        """)

        cursor.execute("""
            UPDATE tracked_users
            SET main_osu_username = osu_username
            WHERE main_osu_username IS NULL
              AND osu_username IS NOT NULL
        """)

        conn.commit()


def get_user(telegram_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                telegram_id,
                main_osu_username,
                tracked_osu_username,
                last_global_rank,
                last_country_rank,
                country_code,
                update_interval_minutes,
                top_country_code,
                last_check_at,
                last_notified_at,
                created_at
            FROM tracked_users
            WHERE telegram_id = ?
        """, (telegram_id,))
        return cursor.fetchone()


def get_all_users():
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                telegram_id,
                main_osu_username,
                tracked_osu_username,
                last_global_rank,
                last_country_rank,
                country_code,
                update_interval_minutes,
                top_country_code,
                last_check_at,
                last_notified_at,
                created_at
            FROM tracked_users
        """)
        return cursor.fetchall()


def save_usernames(telegram_id: int, main_username: str = None, tracked_username: str = None):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT main_osu_username, tracked_osu_username
            FROM tracked_users
            WHERE telegram_id = ?
        """, (telegram_id,))
        row = cursor.fetchone()

        if row:
            current_main, current_tracked = row

            new_main = main_username if main_username is not None else current_main
            new_tracked = tracked_username if tracked_username is not None else current_tracked

            cursor.execute("""
                UPDATE tracked_users
                SET main_osu_username = ?,
                    tracked_osu_username = ?,
                    osu_username = ?
                WHERE telegram_id = ?
            """, (new_main, new_tracked, new_tracked, telegram_id))
        else:
            cursor.execute("""
                INSERT INTO tracked_users (
                    telegram_id,
                    osu_username,
                    main_osu_username,
                    tracked_osu_username
                ) VALUES (?, ?, ?, ?)
            """, (
                telegram_id,
                tracked_username,
                main_username,
                tracked_username
            ))

        conn.commit()


def update_main_username(telegram_id: int, main_username: str):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET main_osu_username = ?
            WHERE telegram_id = ?
        """, (main_username, telegram_id))

        conn.commit()


def update_tracked_username(telegram_id: int, tracked_username: str):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET tracked_osu_username = ?,
                osu_username = ?
            WHERE telegram_id = ?
        """, (tracked_username, tracked_username, telegram_id))

        conn.commit()


def update_user_ranks(
    telegram_id: int,
    global_rank: int = None,
    country_rank: int = None,
    country_code: str = None,
    last_check_at: str = None
):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET last_global_rank = ?,
                last_country_rank = ?,
                country_code = ?,
                last_check_at = COALESCE(?, last_check_at)
            WHERE telegram_id = ?
        """, (
            global_rank,
            country_rank,
            country_code,
            last_check_at,
            telegram_id
        ))

        conn.commit()


def update_last_notified_at(telegram_id: int, last_notified_at: str):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET last_notified_at = ?
            WHERE telegram_id = ?
        """, (last_notified_at, telegram_id))

        conn.commit()


def update_update_interval(telegram_id: int, minutes: int):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET update_interval_minutes = ?
            WHERE telegram_id = ?
        """, (minutes, telegram_id))

        conn.commit()


def update_top_country_code(telegram_id: int, country_code: str):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET top_country_code = ?
            WHERE telegram_id = ?
        """, (country_code, telegram_id))

        conn.commit()


def stop_tracking_user(telegram_id: int):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE tracked_users
            SET tracked_osu_username = NULL,
                osu_username = NULL
            WHERE telegram_id = ?
        """, (telegram_id,))

        conn.commit()


def add_rank_history(
    telegram_id: int,
    global_rank: int = None,
    country_rank: int = None,
    country_code: str = None,
    pp: float = None
):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO rank_history (
                telegram_id,
                global_rank,
                country_rank,
                country_code,
                pp
            ) VALUES (?, ?, ?, ?, ?)
        """, (
            telegram_id,
            global_rank,
            country_rank,
            country_code,
            pp
        ))

        conn.commit()


def get_rank_history(telegram_id: int, limit: int = 10):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT checked_at, global_rank, country_rank, country_code, pp
            FROM rank_history
            WHERE telegram_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (telegram_id, limit))

        return cursor.fetchall()
