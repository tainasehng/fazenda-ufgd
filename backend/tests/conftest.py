import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import create_app  # noqa: E402
from app.config import ROOT  # noqa: E402
from app.db import connect, drop_everything, run_script  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    """App com banco SQLite temporário, recriado (schema + carga) a cada teste."""
    from app import auth
    auth._falhas.clear()
    path = str(tmp_path / "teste.sqlite")
    app = create_app({"DB_ENGINE": "sqlite", "SQLITE_PATH": path, "SECRET_KEY": "teste", "LOGIN_MAX_FALHAS": 3})
    conn = connect(app.config["CFG"])
    drop_everything(conn)
    for f in ("01_schema.sql", "02_seed.sql"):
        run_script(conn, open(os.path.join(ROOT, "database", f), encoding="utf-8").read())
    conn.close()
    return app


class Client:
    def __init__(self, app):
        self.c = app.test_client()
        self.h = {}

    def login(self, login, senha="senha123"):
        r = self.c.post("/api/auth/login", json={"login": login, "senha": senha})
        assert r.status_code == 200, r.get_json()
        self.h = {"Authorization": "Bearer " + r.get_json()["token"]}
        return self

    def get(self, url, **kw):
        return self.c.get(url, headers=self.h, **kw)

    def post(self, url, json=None):
        return self.c.post(url, json=json, headers=self.h)

    def put(self, url, json=None):
        return self.c.put(url, json=json, headers=self.h)

    def delete(self, url):
        return self.c.delete(url, headers=self.h)


@pytest.fixture()
def admin(app):
    return Client(app).login("carlosm")


@pytest.fixture()
def tecnico(app):
    return Client(app).login("joaop")


@pytest.fixture()
def pesquisador(app):
    return Client(app).login("marianas")


@pytest.fixture()
def estudante(app):
    return Client(app).login("lucaso")


def saldo(cli, id_insumo):
    return cli.get(f"/api/insumo/{id_insumo}").get_json()["qtde_disponivel"]
