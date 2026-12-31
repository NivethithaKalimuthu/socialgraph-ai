"""SQLAlchemy implementation of the repository (PostgreSQL)."""
from sqlalchemy import Column, Float, Integer, MetaData, Table, Text, create_engine, delete, insert, select, update

from ..models.tables import JSON_COLUMNS, TABLES, decode, encode

TYPES = {"TEXT": Text, "INTEGER": Integer, "REAL": Float, "TEXT UNIQUE": Text}


class SqlAlchemyRepo:
    def __init__(self, url: str):
        self.engine = create_engine(url, pool_pre_ping=True)
        meta = MetaData()
        self.tables = {
            name: Table(name, meta, Column("id", Integer, primary_key=True, autoincrement=True),
                        *[Column(c, TYPES[t], unique="UNIQUE" in t, index=c == "owner_id") for c, t in cols.items()])
            for name, cols in TABLES.items()}
        meta.create_all(self.engine)

    def _where(self, stmt, table, where):
        for key, value in where.items():
            stmt = stmt.where(table.c[key] == value)
        return stmt

    def insert(self, table, row) -> int:
        with self.engine.begin() as c:
            return c.execute(insert(self.tables[table]).values(**encode(row))).inserted_primary_key[0]

    def find(self, table, limit=1000, **where):
        t = self.tables[table]
        with self.engine.connect() as c:
            rows = c.execute(self._where(select(t), t, where).order_by(t.c.id.desc()).limit(limit)).mappings().all()
        return [decode(dict(r), JSON_COLUMNS) for r in rows]

    def update(self, table, row_id, values):
        t = self.tables[table]
        with self.engine.begin() as c:
            c.execute(update(t).where(t.c.id == row_id).values(**encode(values)))

    def delete(self, table, **where):
        if not where:
            raise ValueError("refusing to delete everything")
        t = self.tables[table]
        with self.engine.begin() as c:
            c.execute(self._where(delete(t), t, where))
