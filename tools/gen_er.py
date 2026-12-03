#!/usr/bin/env python3
"""Gera docs/img/modelo_fisico.png a partir do schema real (01_schema.sql carregado em SQLite)."""
import os, sqlite3, subprocess, sys
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "backend"))
from app.db import split_sql, mysql_to_sqlite

c = sqlite3.connect(":memory:")
for st in split_sql(open(os.path.join(ROOT, "database", "01_schema.sql"), encoding="utf-8").read()):
    c.execute(mysql_to_sqlite(st))
tables = [r[0] for r in c.execute("select name from sqlite_master where type='table' and name<>'sqlite_sequence' order by name")]
GROUP = {"usuario": "#e4f1e8", "area": "#e4f1e8", "estacao_meteorologica": "#e4f1e8"}
out = ['digraph G { rankdir=LR; nodesep=0.35; ranksep=1.1; node [shape=plain, fontname="Helvetica", fontsize=10]; edge [color="#5b7a67", arrowsize=0.7];']
edges = []
for t in tables:
    cols = c.execute(f"pragma table_info({t})").fetchall()
    fks = {r[3]: r[2] for r in c.execute(f"pragma foreign_key_list({t})")}
    rows = ""
    for _, name, typ, notnull, _, pk in cols:
        mark = "PK " if pk else ("FK " if name in fks else "   ")
        color = "#1f5d3a" if pk else ("#8a5a00" if name in fks else "#222222")
        rows += f'<TR><TD ALIGN="LEFT" PORT="{name}"><FONT COLOR="{color}">{mark}{name}</FONT></TD><TD ALIGN="LEFT"><FONT COLOR="#777777">{typ.split("(")[0].lower()}</FONT></TD></TR>'
    out.append(f'"{t}" [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#1f5d3a">'
               f'<TR><TD COLSPAN="2" BGCOLOR="#1f5d3a"><FONT COLOR="white"><B>{t}</B></FONT></TD></TR>{rows}</TABLE>>];')
    for col, ref in fks.items():
        edges.append(f'"{t}":"{col}" -> "{ref}";')
out += edges + ["}"]
os.makedirs(os.path.join(ROOT, "docs", "img"), exist_ok=True)
dot = os.path.join(ROOT, "docs", "img", "modelo_fisico.dot")
open(dot, "w").write("\n".join(out))
subprocess.run(["dot", "-Tpng", "-Gdpi=110", dot, "-o", os.path.join(ROOT, "docs", "img", "modelo_fisico.png")], check=True)
os.remove(dot)
print("ok")
