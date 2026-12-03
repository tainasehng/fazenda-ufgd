"""Configuração da aplicação (variáveis de ambiente ou arquivo .env)."""
import os
from urllib.parse import urlparse, unquote

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def load_dotenv():
    """Carrega KEY=VALUE de .env (raiz do projeto ou backend/) sem sobrescrever o ambiente."""
    for path in (os.path.join(ROOT, ".env"), os.path.join(ROOT, "backend", ".env")):
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                os.environ.setdefault(k.strip(), v)


def _bool(v, default=False):
    if v is None:
        return default
    return str(v).strip().lower() in ("1", "true", "yes", "sim", "on")


class Config:
    def __init__(self, overrides=None):
        load_dotenv()
        env = os.environ.get
        self.SECRET_KEY = env("SECRET_KEY", "troque-esta-chave-em-producao")
        self.TOKEN_HOURS = int(env("TOKEN_HOURS", "12"))
        self.CORS_ORIGINS = env("CORS_ORIGINS", "*")
        self.FRONTEND_DIR = env("FRONTEND_DIR", os.path.join(ROOT, "frontend"))
        self.DB_ENGINE = env("DB_ENGINE", "mysql").lower()      # mysql | sqlite (sqlite apenas p/ testes)
        self.DB_HOST = env("DB_HOST", "127.0.0.1")
        self.DB_PORT = int(env("DB_PORT", "3306"))
        self.DB_USER = env("DB_USER", "root")
        self.DB_PASSWORD = env("DB_PASSWORD", "")
        self.DB_NAME = env("DB_NAME", "fazenda_ufgd")
        self.DB_SSL = _bool(env("DB_SSL"), False)
        self.DB_SSL_CA = env("DB_SSL_CA", "")
        self.SQLITE_PATH = env("SQLITE_PATH", os.path.join(ROOT, "fazenda_dev.sqlite"))
        self.LOGIN_MAX_FALHAS = int(env("LOGIN_MAX_FALHAS", "5"))
        self.LOGIN_BLOQUEIO_SEG = int(env("LOGIN_BLOQUEIO_SEG", "60"))

        # DATABASE_URL=mysql://usuario:senha@host:porta/banco (padrão de provedores de nuvem)
        url = env("DATABASE_URL")
        if url:
            u = urlparse(url)
            self.DB_ENGINE = "mysql"
            self.DB_HOST = u.hostname or self.DB_HOST
            self.DB_PORT = u.port or self.DB_PORT
            self.DB_USER = unquote(u.username or self.DB_USER)
            self.DB_PASSWORD = unquote(u.password or "")
            self.DB_NAME = (u.path or "/").lstrip("/") or self.DB_NAME

        for k, v in (overrides or {}).items():
            setattr(self, k, v)
