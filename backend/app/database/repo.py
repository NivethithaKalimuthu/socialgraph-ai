"""Minimal repository with two interchangeable back ends.

SqliteRepo needs only the standard library (local development and tests).
SqlAlchemyRepo is used when DATABASE_URL is set (PostgreSQL in Docker).
"""
import sqlite3
import threading

from ..models.tables import JSON_COLUMNS, TABLES, decode, encode


class SqliteRepo:
    def __init__(self, path):
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock, self.db:
            for name, columns in TABLES.items():
                spec = ", ".join(f"{c} {t}" for c, t in columns.items())
                self.db.execute(f"CREATE TABLE IF NOT EXISTS {name} (id INTEGER PRIMARY KEY AUTOINCREMENT, {spec})")

    # table and column names below come from TABLES / server code, never from request data
    def _check(self, table, keys):
        if table not in TABLES or any(k != "id" and k not in TABLES[table] for k in keys):
            raise ValueError("unknown table or column")

    def insert(self, table, row) -> int:
        self._check(table, row)
        data = encode(row)
        sql = f"INSERT INTO {table} ({','.join(data)}) VALUES ({','.join('?' * len(data))})"
        with self.lock, self.db:
            return self.db.execute(sql, list(data.values())).lastrowid

    def find(self, table, limit=1000, **where) -> list[dict]:
        self._check(table, where)
        clause = " AND ".join(f"{k}=?" for k in where) or "1=1"
        with self.lock:
            rows = self.db.execute(f"SELECT * FROM {table} WHERE {clause} ORDER BY id DESC LIMIT ?",
                                   [*where.values(), limit]).fetchall()
        return [decode(dict(r), JSON_COLUMNS) for r in rows]

    def update(self, table, row_id, values):
        self._check(table, values)
        data = encode(values)
        with self.lock, self.db:
            self.db.execute(f"UPDATE {table} SET {','.join(f'{k}=?' for k in data)} WHERE id=?", [*data.values(), row_id])

    def delete(self, table, **where):
        self._check(table, where)
        if not where:
            raise ValueError("refusing to delete everything")
        with self.lock, self.db:
            self.db.execute(f"DELETE FROM {table} WHERE {' AND '.join(f'{k}=?' for k in where)}", list(where.values()))


def make_repo(settings):
    if settings.database_url:
        from .sa_repo import SqlAlchemyRepo

        return SqlAlchemyRepo(settings.database_url)
    return SqliteRepo(settings.data_dir / "socialgraph.db")
