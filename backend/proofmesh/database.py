
import os
import re
import ssl
import sqlite3
import threading
from pathlib import Path
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]


class Row(dict):
    def __getitem__(self, key):
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)


class Cursor:
    def __init__(self, rows, rowcount):
        self.rows = rows
        self.rowcount = rowcount
        self.index = 0

    def fetchone(self):
        if self.index >= len(self.rows):
            return None
        row = self.rows[self.index]
        self.index += 1
        return row

    def fetchall(self):
        rows = self.rows[self.index:]
        self.index = len(self.rows)
        return rows

    def __iter__(self):
        return iter(self.fetchall())


class Postgres:
    def __init__(self, url):
        self.url = urlparse(url)
        self.local = threading.local()
        self.connections = {}
        self.lock = threading.RLock()

    def connection(self):
        import pg8000.dbapi

        with self.lock:
            current = threading.current_thread()

            for thread in list(self.connections):
                if not thread.is_alive():
                    try:
                        self.connections.pop(thread).close()
                    except Exception:
                        pass

            if current not in self.connections:
                conn = pg8000.dbapi.connect(
                    user=unquote(self.url.username or ""),
                    password=unquote(self.url.password or ""),
                    host=self.url.hostname,
                    port=self.url.port or 5432,
                    database=unquote(self.url.path.lstrip("/")),
                    ssl_context=ssl.create_default_context(),
                    timeout=30
                )
                conn.autocommit = True
                self.connections[current] = conn

            return self.connections[current]

    def execute(self, sql, params=()):
        if isinstance(params, dict):
            names = re.findall(
                r":([A-Za-z_][A-Za-z_0-9]*)", sql
            )
            sql = re.sub(
                r":([A-Za-z_][A-Za-z_0-9]*)", "%s", sql
            )
            params = tuple(params[name] for name in names)
        else:
            sql = sql.replace("?", "%s")

        cursor = self.connection().cursor()

        try:
            cursor.execute(sql, params)
            rowcount = cursor.rowcount

            rows = []
            if cursor.description:
                columns = [column[0] for column in cursor.description]
                rows = [
                    Row(zip(columns, row))
                    for row in cursor.fetchall()
                ]

            return Cursor(rows, rowcount)

        finally:
            cursor.close()

    def __enter__(self):
        depth = getattr(self.local, "depth", 0)

        if depth == 0:
            self.execute("BEGIN")
        else:
            self.execute(f"SAVEPOINT pm_{depth}")

        self.local.depth = depth + 1
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        depth = self.local.depth - 1
        self.local.depth = depth

        if depth == 0:
            self.execute("ROLLBACK" if exc_type else "COMMIT")
        elif exc_type:
            self.execute(f"ROLLBACK TO SAVEPOINT pm_{depth}")
            self.execute(f"RELEASE SAVEPOINT pm_{depth}")
        else:
            self.execute(f"RELEASE SAVEPOINT pm_{depth}")

        return False

    def close(self):
        with self.lock:
            for conn in self.connections.values():
                try:
                    conn.close()
                except Exception:
                    pass
            self.connections.clear()


def open_database(path):
    if isinstance(path, str) and path.startswith(
        ("postgres://", "postgresql://")
    ):
        db = Postgres(path)

        with db:
            migration = ROOT / "migrations" / "001_neon.sql"

            for sql in migration.read_text(
                encoding="utf-8"
            ).split(";"):
                if sql.strip():
                    db.execute(sql)

        return db, "Neon PostgreSQL"

    if str(path) != ":memory:":
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch(mode=0o600, exist_ok=True)

        try:
            os.chmod(p, 0o600)
        except OSError:
            pass

    db = sqlite3.connect(
        str(path),
        check_same_thread=False
    )

    db.row_factory = sqlite3.Row

    migration = ROOT / "migrations" / "001_sqlite.sql"
    db.executescript(migration.read_text(encoding="utf-8"))

    return db, "SQLite (local fallback)"
