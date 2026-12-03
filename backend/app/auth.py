"""Autenticação por token assinado (Bearer) e controle de tentativas de login."""
import time
from functools import wraps

from flask import current_app, g, request
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash

from .db import get_db
from .errors import ApiError

_falhas = {}   # (ip, login) -> (contagem, instante do primeiro erro)


def _serializer():
    return URLSafeTimedSerializer(current_app.config["CFG"].SECRET_KEY, salt="fazenda-auth")


def make_token(user):
    return _serializer().dumps({"uid": user["id_usuario"]})


def public_user(u):
    return {"id_usuario": u["id_usuario"], "nome_completo": u["nome_completo"], "login": u["login"],
            "perfil_acesso": u["perfil_acesso"], "email": u["email"], "cargo_funcao": u["cargo_funcao"]}


def _bloqueado(chave):
    cfg = current_app.config["CFG"]
    n, t0 = _falhas.get(chave, (0, 0))
    if n >= cfg.LOGIN_MAX_FALHAS:
        restante = cfg.LOGIN_BLOQUEIO_SEG - (time.time() - t0)
        if restante > 0:
            return int(restante) + 1
        _falhas.pop(chave, None)
    return 0


def authenticate(login, senha):
    chave = (request.remote_addr, (login or "").lower())
    espera = _bloqueado(chave)
    if espera:
        raise ApiError(429, f"Muitas tentativas. Tente novamente em {espera}s.")
    u = get_db().one("SELECT * FROM usuario WHERE login = %s", (login,))
    if not u or not check_password_hash(u["senha"], senha or ""):
        n, t0 = _falhas.get(chave, (0, time.time()))
        _falhas[chave] = (n + 1, t0 if n else time.time())
        raise ApiError(401, "Login ou senha inválidos.")
    if u["status"] != "Ativo":
        raise ApiError(403, "Usuário inativo. Procure o administrador do sistema.")
    _falhas.pop(chave, None)
    return u


def load_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError(401, "Autenticação necessária.")
    token = header[7:].strip()
    try:
        data = _serializer().loads(token, max_age=current_app.config["CFG"].TOKEN_HOURS * 3600)
    except SignatureExpired:
        raise ApiError(401, "Sessão expirada. Faça login novamente.")
    except BadSignature:
        raise ApiError(401, "Token inválido.")
    u = get_db().one("SELECT * FROM usuario WHERE id_usuario = %s", (data["uid"],))
    if not u or u["status"] != "Ativo":
        raise ApiError(401, "Usuário não encontrado ou inativo.")
    return u


def login_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        g.user = load_user()
        return fn(*a, **kw)
    return wrapper
