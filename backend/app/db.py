"""Camada de acesso ao banco.

Produção: MySQL via PyMySQL.  Testes: SQLite (mesmas consultas, em SQL padrão).
Todas as consultas usam o marcador %s; para SQLite ele é convertido em ?.
"""
import re
import sqlite3
from decimal import Decimal

from flask import current_app, g

sqlite3.register_adapter(Decimal, float)


class Conn:
    def __init__(self, raw, engine):
        self.raw = raw
        self.engine = engine

    def _sql(self, sql):
        return sql.replace("%s", "?") if self.engine == "sqlite" else sql

    def _args(self, params):
        # MySQL/PyMySQL: sem parâmetros passa None, para não interpretar '%' literal do SQL
        params = tuple(params)
        return params if (params or self.engine == "sqlite") else None

    def _cursor(self):
        return self.raw.cursor()

    def query(self, sql, params=()):
        cur = self._cursor()
        try:
            cur.execute(self._sql(sql), self._args(params))
            rows = cur.fetchall()
        finally:
            cur.close()
        return [dict(r) for r in rows]

    def one(self, sql, params=()):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=()):
        """Retorna (rowcount, lastrowid)."""
        cur = self._cursor()
        try:
            cur.execute(self._sql(sql), self._args(params))
            return cur.rowcount, cur.lastrowid
        finally:
            cur.close()

    def commit(self):
        self.raw.commit()

    def rollback(self):
        try:
            self.raw.rollback()
        except Exception:  # conexão já perdida
            pass

    def close(self):
        try:
            self.raw.close()
        except Exception:
            pass


def _dict_factory(cursor, row):
    return {d[0]: row[i] for i, d in enumerate(cursor.description)}


def connect(cfg):
    if cfg.DB_ENGINE == "sqlite":
        raw = sqlite3.connect(cfg.SQLITE_PATH, timeout=10)
        raw.row_factory = _dict_factory
        raw.execute("PRAGMA foreign_keys = ON")
        return Conn(raw, "sqlite")

    import pymysql  # importado aqui para que os testes com SQLite não exijam o driver
    import pymysql.cursors

    kwargs = dict(
        host=cfg.DB_HOST, port=cfg.DB_PORT, user=cfg.DB_USER, password=cfg.DB_PASSWORD,
        database=cfg.DB_NAME, charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor,
        autocommit=False, connect_timeout=10,
    )
    if cfg.DB_SSL_CA:
        kwargs["ssl_ca"] = cfg.DB_SSL_CA
    elif cfg.DB_SSL:
        kwargs["ssl"] = {"fake_flag_to_enable_tls": True}   # TLS com as CAs do sistema
    return Conn(pymysql.connect(**kwargs), "mysql")


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["CFG"])
    return g.db


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        if exc is not None:
            db.rollback()
        db.close()


# ----------------------------------------------------------------------------
# Utilitários para criar/popular o banco a partir dos arquivos SQL
# ----------------------------------------------------------------------------

def split_sql(text):
    """Divide um script em comandos, respeitando aspas e comentários."""
    stmts, buf = [], []
    i, n = 0, len(text)
    quote = None
    while i < n:
        c = text[i]
        if quote:
            buf.append(c)
            if c == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 1
            elif c == quote:
                if i + 1 < n and text[i + 1] == quote:  # '' escapado
                    buf.append(text[i + 1])
                    i += 1
                else:
                    quote = None
        elif c in ("'", '"', "`"):
            quote = c
            buf.append(c)
        elif c == "-" and text[i:i + 2] == "--":
            while i < n and text[i] != "\n":
                i += 1
            continue
        elif c == "/" and text[i:i + 2] == "/*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        elif c == ";":
            s = "".join(buf).strip()
            if s:
                stmts.append(s)
            buf = []
        else:
            buf.append(c)
        i += 1
    s = "".join(buf).strip()
    if s:
        stmts.append(s)
    return stmts


def mysql_to_sqlite(sql):
    """Tradução mínima do DDL MySQL do projeto para SQLite (somente para testes)."""
    sql = sql.replace("INT PRIMARY KEY AUTO_INCREMENT", "INTEGER PRIMARY KEY AUTOINCREMENT")
    return re.sub(r"\)\s*ENGINE=InnoDB[^;]*", ")", sql)


def run_script(conn, text):
    for stmt in split_sql(text):
        if conn.engine == "sqlite":
            if stmt.strip().upper().startswith("SET NAMES"):
                continue          # comando exclusivo do MySQL (codificação da importação)
            stmt = mysql_to_sqlite(stmt)
        conn.execute(stmt)
    conn.commit()


def drop_everything(conn):
    if conn.engine == "sqlite":
        for r in conn.query("SELECT name, type FROM sqlite_master WHERE type IN ('view','table') AND name NOT LIKE 'sqlite_%'"):
            if r["type"] == "view":
                conn.execute(f'DROP VIEW IF EXISTS "{r["name"]}"')
        conn.execute("PRAGMA foreign_keys = OFF")
        for r in conn.query("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"):
            conn.execute(f'DROP TABLE IF EXISTS "{r["name"]}"')
        conn.execute("PRAGMA foreign_keys = ON")
    else:
        conn.execute("SET FOREIGN_KEY_CHECKS = 0")
        rows = conn.query("SHOW FULL TABLES")
        for r in rows:
            name = list(r.values())[0]
            kind = list(r.values())[1]
            conn.execute(f"DROP {'VIEW' if kind == 'VIEW' else 'TABLE'} IF EXISTS `{name}`")
        conn.execute("SET FOREIGN_KEY_CHECKS = 1")
    conn.commit()
