"""Motor de CRUD genérico (listar, consultar, criar, alterar, excluir) com validação,
transações, regras de negócio (hooks) e auditoria."""
import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from types import SimpleNamespace

from .errors import ApiError, db_exceptions, translate_db_error
from .hooks import HOOKS, NULL_HOOKS
from .meta import ENTITIES, ADMIN

SENSITIVE = {"usuario": ["senha"]}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_DEC = Decimal("99999999.99")


# ---------------------------------------------------------------------------
# Permissões
# ---------------------------------------------------------------------------

def get_entity(key):
    e = ENTITIES.get(key)
    if not e:
        raise ApiError(404, "Recurso não encontrado.")
    return e


def ensure_read(user, ent):
    if user["perfil_acesso"] not in ent["read"]:
        raise ApiError(403, "Seu perfil não tem acesso a este recurso.")


def ensure_write(user, ent, op):
    if op not in ent["ops"]:
        raise ApiError(405, "Operação não disponível para este recurso.")
    if user["perfil_acesso"] not in ent["write"]:
        raise ApiError(403, "Seu perfil não tem permissão para esta operação.")


# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

def _parse(c, raw):
    t = c["type"]
    if raw is None or (isinstance(raw, str) and raw.strip() == ""):
        return None
    if t in ("text", "textarea", "password"):
        s = str(raw) if t == "password" else str(raw).strip()
        if c.get("maxlength") and len(s) > c["maxlength"]:
            raise ValueError(f"Máximo de {c['maxlength']} caracteres.")
        if c.get("pattern") == "cpf":
            digits = re.sub(r"\D", "", s)
            if len(digits) != 11:
                raise ValueError("CPF deve ter 11 dígitos.")
            return digits
        if c.get("pattern") == "email" and not EMAIL_RE.match(s):
            raise ValueError("E-mail inválido.")
        return s
    if t == "select":
        s = str(raw).strip()
        if s not in c["options"]:
            raise ValueError("Valor inválido. Opções: " + ", ".join(c["options"]))
        return s
    if t in ("int", "fk"):
        try:
            if isinstance(raw, bool) or (isinstance(raw, float) and raw != int(raw)):
                raise ValueError
            v = int(str(raw).strip())
        except ValueError:
            raise ValueError("Informe um número inteiro.")
        if t == "int":
            if c.get("min") is not None and v < c["min"]:
                raise ValueError(f"Valor mínimo: {c['min']}.")
            if c.get("max") is not None and v > c["max"]:
                raise ValueError(f"Valor máximo: {c['max']}.")
        return v
    if t == "decimal":
        try:
            v = Decimal(str(raw).strip().replace(",", "."))
        except InvalidOperation:
            raise ValueError("Informe um número válido.")
        if not v.is_finite():
            raise ValueError("Informe um número válido.")
        scale = Decimal("0.000001") if c["name"] in ("latitude", "longitude") else Decimal("0.01")
        v = v.quantize(scale, rounding=ROUND_HALF_UP)
        if abs(v) > MAX_DEC:
            raise ValueError("Valor muito grande.")
        if c.get("min") is not None and v < Decimal(str(c["min"])):
            raise ValueError(f"Valor mínimo: {c['min']}.")
        if c.get("max") is not None and v > Decimal(str(c["max"])):
            raise ValueError(f"Valor máximo: {c['max']}.")
        return v
    if t == "date":
        try:
            return date.fromisoformat(str(raw).strip()[:10]).isoformat()
        except ValueError:
            raise ValueError("Data inválida (use AAAA-MM-DD).")
    if t == "time":
        s = str(raw).strip()
        for f in ("%H:%M:%S", "%H:%M"):
            try:
                return datetime.strptime(s, f).strftime("%H:%M:%S")
            except ValueError:
                pass
        raise ValueError("Horário inválido (use HH:MM).")
    return raw


def clean(ctx, ent, data, mode):
    """Valida e normaliza o payload. mode = 'create' | 'update'."""
    if not isinstance(data, dict):
        raise ApiError(400, "Corpo da requisição inválido (esperado JSON).")
    errors, values = {}, {}
    for c in ent["columns"]:
        name = c["name"]
        if c.get("auto") or c.get("readonly"):
            continue
        if mode == "update" and name in ent["pk"]:
            continue
        if name not in data:
            if mode == "create":
                if c["required"] and c.get("default") is None:
                    errors[name] = "Campo obrigatório."
                elif c.get("default") is not None and c["type"] != "password":
                    values[name] = c["default"]
            continue
        try:
            v = _parse(c, data[name])
        except ValueError as ex:
            errors[name] = str(ex)
            continue
        if v is None:
            if c["required"]:
                if mode == "update" and c["type"] == "password":
                    continue
                errors[name] = "Campo obrigatório."
            else:
                values[name] = None
            continue
        values[name] = v
    if errors:
        raise ApiError(400, "Dados inválidos.", errors)
    return values


def check_references(ctx, ent, values, old=None):
    """Confere se as chaves estrangeiras existem (e se usuários referenciados estão ativos)."""
    errors = {}
    for c in ent["columns"]:
        n = c["name"]
        if c["type"] != "fk" or c.get("readonly") or values.get(n) is None:
            continue
        if old is not None and old.get(n) is not None and int(old[n]) == int(values[n]):
            continue  # não mudou
        ref = ENTITIES[c["ref"]]
        row = ctx.db.one(f"SELECT * FROM {ref['table']} WHERE {ref['pk'][0]} = %s", (values[n],))
        if not row:
            errors[n] = "Registro selecionado não existe."
        elif c["ref"] == "usuario" and row["status"] != "Ativo":
            errors[n] = "Usuário inativo não pode ser selecionado."
    if errors:
        raise ApiError(400, "Dados inválidos.", errors)


# ---------------------------------------------------------------------------
# Rótulos (chaves estrangeiras)
# ---------------------------------------------------------------------------

class _Safe(dict):
    def __missing__(self, key):
        return ""


def make_label(ent, row):
    tpl = ent["label_tpl"] or "{%s}" % ent["pk"][0]
    def br(v):
        m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", str(v))
        return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else v
    safe = _Safe({k: ("" if v is None else br(v)) for k, v in row.items()})
    s = tpl.format_map(safe)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if "status" in row and ent["key"] == "usuario" and row["status"] != "Ativo":
        s += " (inativo)"
    return s


def labels_for(ctx, ref_key, ids):
    ids = sorted({int(i) for i in ids if i is not None})
    if not ids:
        return {}
    ref = ENTITIES[ref_key]
    ph = ",".join(["%s"] * len(ids))
    rows = ctx.db.query(f"SELECT * FROM {ref['table']} WHERE {ref['pk'][0]} IN ({ph})", ids)
    return {r[ref["pk"][0]]: make_label(ref, r) for r in rows}


def decorate(ctx, ent, rows):
    """Remove campos sensíveis e acrescenta _key e _fk (rótulos das chaves estrangeiras)."""
    hide = SENSITIVE.get(ent["key"], [])
    fk_cols = [c for c in ent["columns"] if c["type"] == "fk"]
    maps = {c["name"]: labels_for(ctx, c["ref"], [r.get(c["name"]) for r in rows]) for c in fk_cols}
    out = []
    for r in rows:
        r = {k: v for k, v in r.items() if k not in hide}
        r["_key"] = "~".join(str(r[k]) for k in ent["pk"])
        r["_fk"] = {n: maps[n].get(r.get(n)) for n in maps if r.get(n) is not None}
        r["_label"] = make_label(ent, r)
        out.append(r)
    return out


def lookup(ctx, ref_key):
    ent = get_entity(ref_key)
    order = ent["order"] or (ent["pk"][0], "asc")
    rows = ctx.db.query(f"SELECT * FROM {ent['table']} ORDER BY {order[0]} {order[1].upper()} LIMIT 2000")
    return [{"id": r[ent["pk"][0]], "label": make_label(ent, r)} for r in rows]


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------

def _pk_where(ent, key):
    parts = str(key).split("~")
    if len(parts) != len(ent["pk"]):
        raise ApiError(404, "Registro não encontrado.")
    try:
        vals = [int(p) for p in parts]
    except ValueError:
        raise ApiError(404, "Registro não encontrado.")
    return " AND ".join(f"{k} = %s" for k in ent["pk"]), vals


def fetch(ctx, ent, key):
    where, vals = _pk_where(ent, key)
    row = ctx.db.one(f"SELECT * FROM {ent['table']} WHERE {where}", vals)
    if not row:
        raise ApiError(404, f"{ent['label']} não encontrado(a).")
    return row


def list_rows(ctx, ent, args):
    where, params = [], []
    colnames = {c["name"]: c for c in ent["columns"]}
    q = (args.get("q") or "").strip()
    if q and ent["search"]:
        like = f"%{q}%"
        where.append("(" + " OR ".join(f"{c} LIKE %s" for c in ent["search"]) + ")")
        params += [like] * len(ent["search"])
    for k, v in args.items():
        if k.startswith("f_") and k[2:] in colnames and v not in ("", None):
            name = k[2:]
            if v == "__null__":
                where.append(f"{name} IS NULL")
            else:
                where.append(f"{name} = %s")
                params.append(v)
    dc = ent["date_col"]
    if dc:
        if args.get("de"):
            where.append(f"{dc} >= %s")
            params.append(args["de"])
        if args.get("ate"):
            where.append(f"{dc} <= %s")
            params.append(args["ate"])
    wsql = (" WHERE " + " AND ".join(where)) if where else ""

    sort = args.get("sort")
    direction = "DESC" if (args.get("dir") or "").lower() == "desc" else "ASC"
    if sort in colnames:
        order = f"{sort} {direction}"
    elif ent["order"]:
        order = f"{ent['order'][0]} {ent['order'][1].upper()}"
    else:
        order = f"{ent['pk'][0]} ASC"
    order += ", " + ", ".join(f"{k} ASC" for k in ent["pk"]) if sort != ent["pk"][0] else ""

    try:
        page = max(1, int(args.get("page", 1)))
        per = min(200, max(1, int(args.get("per_page", 20))))
    except ValueError:
        raise ApiError(400, "Parâmetros de paginação inválidos.")
    total = ctx.db.one(f"SELECT COUNT(*) AS n FROM {ent['table']}{wsql}", params)["n"]
    rows = ctx.db.query(f"SELECT * FROM {ent['table']}{wsql} ORDER BY {order} LIMIT {per} OFFSET {(page - 1) * per}", params)
    return {"items": decorate(ctx, ent, rows), "total": total, "page": page, "per_page": per,
            "pages": max(1, -(-total // per))}


# ---------------------------------------------------------------------------
# Auditoria
# ---------------------------------------------------------------------------

def audit(db, user, acao, tabela, id_registro, detalhes=None):
    txt = None
    if detalhes is not None:
        txt = json.dumps(detalhes, ensure_ascii=False, default=str)[:2000]
    db.execute("INSERT INTO auditoria (id_usuario, acao, tabela, id_registro, detalhes) VALUES (%s,%s,%s,%s,%s)",
               (user["id_usuario"] if user else None, acao, tabela, str(id_registro) if id_registro is not None else None, txt))


def _audit_values(ent, values):
    hide = SENSITIVE.get(ent["key"], [])
    return {k: ("***" if k in hide else v) for k, v in values.items()}


# ---------------------------------------------------------------------------
# Operações de escrita (cada uma é uma transação)
# ---------------------------------------------------------------------------

def _tx(ctx, fn):
    try:
        res = fn()
        ctx.db.commit()
        return res
    except ApiError:
        ctx.db.rollback()
        raise
    except db_exceptions() as ex:
        ctx.db.rollback()
        raise translate_db_error(ex, getattr(ctx, "op", "save"))
    except Exception:
        ctx.db.rollback()
        raise


def create(ctx, ent, data):
    ctx.op = "create"
    hooks = HOOKS.get(ent["key"], NULL_HOOKS)

    def run():
        values = clean(ctx, ent, data, "create")
        for c in ent["columns"]:
            if c.get("auto") == "user":
                values[c["name"]] = ctx.user["id_usuario"]
        hooks.before_create(ctx, values)
        check_references(ctx, ent, values)
        cols = list(values.keys())
        sql = f"INSERT INTO {ent['table']} ({', '.join(cols)}) VALUES ({', '.join(['%s'] * len(cols))})"
        _, last = ctx.db.execute(sql, [values[c] for c in cols])
        if len(ent["pk"]) == 1:
            key = last
        else:
            key = "~".join(str(values[k]) for k in ent["pk"])
        row = fetch(ctx, ent, key)
        hooks.after_create(ctx, row)
        audit(ctx.db, ctx.user, "INSERIR", ent["table"], key, _audit_values(ent, values))
        return fetch(ctx, ent, key)

    row = _tx(ctx, run)
    return decorate(ctx, ent, [row])[0]


def update(ctx, ent, key, data):
    ctx.op = "update"
    hooks = HOOKS.get(ent["key"], NULL_HOOKS)

    def run():
        old = fetch(ctx, ent, key)
        values = clean(ctx, ent, data, "update")
        hooks.before_update(ctx, old, values)
        check_references(ctx, ent, values, old)
        if values:
            where, wvals = _pk_where(ent, key)
            sets = ", ".join(f"{c} = %s" for c in values)
            ctx.db.execute(f"UPDATE {ent['table']} SET {sets} WHERE {where}", list(values.values()) + wvals)
        new = fetch(ctx, ent, key)
        hooks.after_update(ctx, old, new)
        diff = {k: [str(old.get(k)), str(new.get(k))] for k in values if str(old.get(k)) != str(new.get(k))}
        if "senha" in diff:
            diff["senha"] = ["***", "***"]
        audit(ctx.db, ctx.user, "ALTERAR", ent["table"], key, diff)
        return fetch(ctx, ent, key)

    row = _tx(ctx, run)
    return decorate(ctx, ent, [row])[0]


def delete(ctx, ent, key):
    ctx.op = "delete"
    hooks = HOOKS.get(ent["key"], NULL_HOOKS)

    def run():
        old = fetch(ctx, ent, key)
        hooks.before_delete(ctx, old)
        where, wvals = _pk_where(ent, key)
        ctx.db.execute(f"DELETE FROM {ent['table']} WHERE {where}", wvals)
        hooks.after_delete(ctx, old)
        audit(ctx.db, ctx.user, "EXCLUIR", ent["table"], key, {"label": make_label(ent, old)})

    _tx(ctx, run)


def make_ctx(db, user):
    return SimpleNamespace(db=db, user=user, op="save")
