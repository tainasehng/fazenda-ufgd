"""Utilitário de administração do banco.

  python backend/manage.py check            testa a conexão e mostra a contagem de registros
  python backend/manage.py init-db          cria as tabelas (01_schema.sql) e carrega os dados (02_seed.sql)
  python backend/manage.py init-db --no-seed  somente cria as tabelas
  python backend/manage.py reset-db --yes   APAGA tudo e recria (schema + carga)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import Config, ROOT  # noqa: E402
from app.db import connect, drop_everything, run_script  # noqa: E402

TABELAS = ["usuario", "area", "estacao_meteorologica", "projeto", "participa", "projeto_utiliza_area", "cultura",
           "atividade_agricola", "atividade_cultura", "colheita", "insumo", "insumo_usado", "movimentacao_estoque",
           "maquina", "uso_maquina", "manutencao", "solicitacao_servico", "dado_meteorologico", "dado_solo", "auditoria"]


def ler(nome):
    with open(os.path.join(ROOT, "database", nome), encoding="utf-8") as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("comando", choices=["check", "init-db", "reset-db"])
    ap.add_argument("--no-seed", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args()

    cfg = Config()
    conn = connect(cfg)
    print(f"Conectado: {cfg.DB_ENGINE} {cfg.DB_HOST if cfg.DB_ENGINE == 'mysql' else cfg.SQLITE_PATH}/{cfg.DB_NAME}")

    if a.comando == "reset-db":
        if not a.yes:
            sys.exit("Operação destrutiva: repita com --yes para confirmar.")
        drop_everything(conn)
        print("Tabelas removidas.")
    if a.comando in ("init-db", "reset-db"):
        run_script(conn, ler("01_schema.sql"))
        print("Schema criado.")
        if not a.no_seed:
            run_script(conn, ler("02_seed.sql"))
            print("Dados de teste carregados.")
    for t in TABELAS:
        try:
            n = conn.one(f"SELECT COUNT(*) AS n FROM {t}")["n"]
            print(f"  {t:25s} {n:>5}")
        except Exception as e:
            print(f"  {t:25s} (inexistente)")
            conn.rollback()
            break
    conn.close()


if __name__ == "__main__":
    main()
