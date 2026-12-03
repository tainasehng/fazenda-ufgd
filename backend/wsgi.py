"""Ponto de entrada.

Desenvolvimento:  python backend/wsgi.py
Produção (Linux): gunicorn --chdir backend wsgi:app
Produção (Windows): waitress-serve --listen=0.0.0.0:5000 --chdir backend wsgi:app
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    print(f"Fazenda UFGD rodando em http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_DEBUG") == "1")
