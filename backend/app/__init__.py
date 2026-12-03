"""Fábrica da aplicação Flask: API REST em /api e frontend estático em /."""
import os
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from flask import Flask, g, jsonify, request, send_from_directory
from flask.json.provider import DefaultJSONProvider
from werkzeug.security import check_password_hash

from . import auth, crud, insights
from .config import Config
from .db import close_db, get_db
from .errors import ApiError
from .meta import ENTITIES, public_meta


class Provider(DefaultJSONProvider):
    ensure_ascii = False

    @staticmethod
    def default(o):
        if isinstance(o, Decimal):
            return float(o)
        if isinstance(o, (datetime, date)):
            return o.isoformat()
        if isinstance(o, timedelta):          # PyMySQL devolve TIME como timedelta
            s = int(o.total_seconds())
            return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"
        if isinstance(o, time):
            return o.strftime("%H:%M:%S")
        return DefaultJSONProvider.default(o)


def create_app(overrides=None):
    cfg = Config(overrides)
    app = Flask(__name__, static_folder=None)
    app.config["CFG"] = cfg
    app.json = Provider(app)
    app.teardown_appcontext(close_db)

    if cfg.SECRET_KEY == "troque-esta-chave-em-producao" and cfg.DB_ENGINE == "mysql":
        app.logger.warning("SECRET_KEY padrão em uso: defina uma chave própria em produção.")

    # ------------------------------------------------------------------ CORS
    @app.after_request
    def cors(resp):
        origin = request.headers.get("Origin")
        allowed = cfg.CORS_ORIGINS
        if origin and (allowed == "*" or origin in [o.strip() for o in allowed.split(",")]):
            resp.headers["Access-Control-Allow-Origin"] = "*" if allowed == "*" else origin
            resp.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
            resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
            resp.headers["Vary"] = "Origin"
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        return resp

    @app.route("/api/<path:_>", methods=["OPTIONS"])
    def preflight(_):
        return ("", 204)

    # ----------------------------------------------------------------- erros
    @app.errorhandler(ApiError)
    def api_error(e):
        return jsonify({"error": e.message, "fields": e.errors}), e.status

    @app.errorhandler(404)
    def not_found(_):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Rota não encontrada."}), 404
        return send_from_directory(cfg.FRONTEND_DIR, "index.html")

    @app.errorhandler(405)
    def not_allowed(_):
        return jsonify({"error": "Método não permitido."}), 405

    @app.errorhandler(Exception)
    def unexpected(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            return jsonify({"error": e.description}), e.code
        app.logger.exception("Erro inesperado")
        return jsonify({"error": "Erro interno do servidor."}), 500

    def ctx():
        return crud.make_ctx(get_db(), g.user)

    # ------------------------------------------------------------ saúde/auth
    @app.get("/api/health")
    def health():
        try:
            get_db().one("SELECT 1 AS ok")
            return {"status": "ok", "database": "ok"}
        except Exception:
            return {"status": "degraded", "database": "indisponível"}, 503

    @app.post("/api/auth/login")
    def login():
        body = request.get_json(silent=True) or {}
        u = auth.authenticate(str(body.get("login", "")).strip(), str(body.get("senha", "")))
        crud.audit(get_db(), u, "LOGIN", "usuario", u["id_usuario"])
        get_db().commit()
        return {"token": auth.make_token(u), "user": auth.public_user(u)}

    @app.get("/api/auth/me")
    @auth.login_required
    def me():
        return {"user": auth.public_user(g.user)}

    @app.post("/api/auth/trocar-senha")
    @auth.login_required
    def trocar_senha():
        from .hooks import _hash
        b = request.get_json(silent=True) or {}
        if not check_password_hash(g.user["senha"], str(b.get("atual", ""))):
            raise ApiError(400, "Senha atual incorreta.", {"atual": "Senha atual incorreta."})
        nova = str(b.get("nova", ""))
        if len(nova) < 6:
            raise ApiError(400, "A nova senha deve ter ao menos 6 caracteres.", {"nova": "Mínimo de 6 caracteres."})
        db = get_db()
        db.execute("UPDATE usuario SET senha = %s WHERE id_usuario = %s", (_hash(nova), g.user["id_usuario"]))
        crud.audit(db, g.user, "TROCAR_SENHA", "usuario", g.user["id_usuario"])
        db.commit()
        return {"ok": True}

    # ------------------------------------------------------------------ meta
    @app.get("/api/meta")
    @auth.login_required
    def meta():
        return {"entities": public_meta(g.user["perfil_acesso"])}

    @app.get("/api/lookup/<key>")
    @auth.login_required
    def lookup(key):
        crud.get_entity(key)            # valida existência; rótulos não expõem dados sensíveis
        return {"items": crud.lookup(ctx(), key)}

    @app.get("/api/dashboard")
    @auth.login_required
    def dashboard():
        return insights.dashboard(get_db())

    @app.get("/api/relatorios")
    @auth.login_required
    def relatorios():
        return {"items": insights.list_reports()}

    @app.get("/api/relatorios/<key>")
    @auth.login_required
    def relatorio(key):
        return insights.run_report(get_db(), key, request.args)

    # ----------------------------------------------------------------- CRUD
    @app.get("/api/<key>")
    @auth.login_required
    def list_(key):
        ent = crud.get_entity(key)
        crud.ensure_read(g.user, ent)
        return crud.list_rows(ctx(), ent, request.args)

    @app.get("/api/<key>/<pk>")
    @auth.login_required
    def get_(key, pk):
        ent = crud.get_entity(key)
        crud.ensure_read(g.user, ent)
        c = ctx()
        return crud.decorate(c, ent, [crud.fetch(c, ent, pk)])[0]

    @app.post("/api/<key>")
    @auth.login_required
    def create_(key):
        ent = crud.get_entity(key)
        crud.ensure_write(g.user, ent, "create")
        return crud.create(ctx(), ent, request.get_json(silent=True)), 201

    @app.put("/api/<key>/<pk>")
    @auth.login_required
    def update_(key, pk):
        ent = crud.get_entity(key)
        crud.ensure_write(g.user, ent, "update")
        return crud.update(ctx(), ent, pk, request.get_json(silent=True))

    @app.delete("/api/<key>/<pk>")
    @auth.login_required
    def delete_(key, pk):
        ent = crud.get_entity(key)
        crud.ensure_write(g.user, ent, "delete")
        crud.delete(ctx(), ent, pk)
        return "", 204

    # -------------------------------------------------------------- frontend
    @app.get("/")
    def index():
        return send_from_directory(cfg.FRONTEND_DIR, "index.html")

    @app.get("/<path:path>")
    def static_files(path):
        if path.startswith("api/"):
            return jsonify({"error": "Rota não encontrada."}), 404
        full = os.path.join(cfg.FRONTEND_DIR, path)
        if os.path.isfile(full):
            resp = send_from_directory(cfg.FRONTEND_DIR, path)
            resp.headers["Cache-Control"] = "no-cache"
            return resp
        return send_from_directory(cfg.FRONTEND_DIR, "index.html")

    return app
