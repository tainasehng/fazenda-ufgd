"""Regras de negócio executadas dentro da MESMA transação da operação CRUD.

Se qualquer regra lançar ApiError, a transação inteira sofre rollback:
nada é gravado pela metade (ex.: saída de estoque sem o registro de uso).
"""
import datetime
from decimal import Decimal, ROUND_HALF_UP

from werkzeug.security import generate_password_hash

from .errors import ApiError
from .meta import ADMIN, EST


def D(v):
    return Decimal(str(v if v is not None else 0))


def fmt(n):
    """Número em formato brasileiro, sem zeros desnecessários."""
    s = f"{D(n):f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s.replace(".", ",")


class Hooks:
    def before_create(self, ctx, values): ...
    def after_create(self, ctx, row): ...
    def before_update(self, ctx, old, values): ...
    def after_update(self, ctx, old, new): ...
    def before_delete(self, ctx, old): ...
    def after_delete(self, ctx, old): ...


# ---------------------------------------------------------------------------
# Estoque
# ---------------------------------------------------------------------------

def consume_stock(db, id_insumo, qtde):
    """Baixa atômica: só altera se houver saldo suficiente."""
    rc, _ = db.execute(
        "UPDATE insumo SET qtde_disponivel = qtde_disponivel - %s "
        "WHERE id_insumo = %s AND qtde_disponivel >= %s", (qtde, id_insumo, qtde))
    if rc == 0:
        ins = db.one("SELECT nome, qtde_disponivel, unidade_medida FROM insumo WHERE id_insumo = %s", (id_insumo,))
        if not ins:
            raise ApiError(400, "Insumo não encontrado.")
        raise ApiError(409, f"Estoque insuficiente de {ins['nome']}: disponível {fmt(ins['qtde_disponivel'])} "
                            f"{ins['unidade_medida']}, necessário {fmt(qtde)}.")


def add_stock(db, id_insumo, qtde):
    db.execute("UPDATE insumo SET qtde_disponivel = qtde_disponivel + %s WHERE id_insumo = %s", (qtde, id_insumo))


def log_movement(db, id_insumo, tipo, qtde, data, obs, id_resp, id_uso=None, lote=None, validade=None):
    db.execute(
        "INSERT INTO movimentacao_estoque (id_insumo, tipo, quantidade, data_movimentacao, lote, data_validade, "
        "observacoes, id_responsavel, id_insumo_usado) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (id_insumo, tipo, qtde, data, lote, validade, obs, id_resp, id_uso))


class InsumoUsadoHooks(Hooks):
    """Registrar o uso de um insumo baixa o estoque e gera a movimentação de saída."""

    def before_create(self, ctx, values):
        if not values.get("data_aplicacao"):
            at = ctx.db.one("SELECT data_atividade FROM atividade_agricola WHERE id_atividade = %s",
                            (values["id_atividade"],))
            values["data_aplicacao"] = str(at["data_atividade"])

    def after_create(self, ctx, row):
        consume_stock(ctx.db, row["id_insumo"], row["qtde_utilizada"])
        log_movement(ctx.db, row["id_insumo"], "Saída", row["qtde_utilizada"],
                     row["data_aplicacao"] or datetime.date.today().isoformat(),
                     f"Uso na atividade #{row['id_atividade']}", ctx.user["id_usuario"], row["id_insumo_usado"])

    def after_update(self, ctx, old, new):
        add_stock(ctx.db, old["id_insumo"], old["qtde_utilizada"])        # desfaz o consumo antigo
        consume_stock(ctx.db, new["id_insumo"], new["qtde_utilizada"])    # aplica o novo (valida saldo)
        ctx.db.execute(
            "UPDATE movimentacao_estoque SET id_insumo = %s, quantidade = %s, data_movimentacao = %s "
            "WHERE id_insumo_usado = %s",
            (new["id_insumo"], new["qtde_utilizada"],
             new["data_aplicacao"] or datetime.date.today().isoformat(), old["id_insumo_usado"]))

    def after_delete(self, ctx, old):
        add_stock(ctx.db, old["id_insumo"], old["qtde_utilizada"])
        log_movement(ctx.db, old["id_insumo"], "Entrada", old["qtde_utilizada"], datetime.date.today().isoformat(),
                     f"Estorno do uso #{old['id_insumo_usado']} (atividade #{old['id_atividade']})",
                     ctx.user["id_usuario"])


class MovimentacaoHooks(Hooks):
    """Entradas somam ao saldo (com lote/validade); saídas manuais baixam o saldo."""

    def after_create(self, ctx, row):
        if row["tipo"] == "Entrada":
            add_stock(ctx.db, row["id_insumo"], row["quantidade"])
            ctx.db.execute("UPDATE insumo SET data_entrada = %s WHERE id_insumo = %s AND data_entrada IS NULL",
                           (row["data_movimentacao"], row["id_insumo"]))
            if row.get("data_validade"):
                ctx.db.execute("UPDATE insumo SET data_validade = %s WHERE id_insumo = %s "
                               "AND (data_validade IS NULL OR data_validade > %s)",
                               (row["data_validade"], row["id_insumo"], row["data_validade"]))
        else:
            consume_stock(ctx.db, row["id_insumo"], row["quantidade"])


# ---------------------------------------------------------------------------
# Máquinas
# ---------------------------------------------------------------------------

def _horas_add(db, id_maquina, horas):
    db.execute("UPDATE maquina SET horas_utilizacao = horas_utilizacao + %s WHERE id_maquina = %s", (horas, id_maquina))


def _horas_sub(db, id_maquina, horas):
    db.execute("UPDATE maquina SET horas_utilizacao = CASE WHEN horas_utilizacao >= %s "
               "THEN horas_utilizacao - %s ELSE 0 END WHERE id_maquina = %s", (horas, horas, id_maquina))


def _check_maquina_disponivel(db, id_maquina):
    m = db.one("SELECT nome, situacao FROM maquina WHERE id_maquina = %s", (id_maquina,))
    if m and m["situacao"] != "Operacional":
        raise ApiError(409, f"A máquina {m['nome']} está '{m['situacao']}' e não pode ser alocada a uma atividade.",
                       {"id_maquina": "Máquina indisponível."})


class UsoMaquinaHooks(Hooks):
    """Registrar uso de máquina acumula as horas de utilização e bloqueia máquinas indisponíveis."""

    def before_create(self, ctx, values):
        _check_maquina_disponivel(ctx.db, values["id_maquina"])

    def after_create(self, ctx, row):
        _horas_add(ctx.db, row["id_maquina"], row["horas_uso"])

    def before_update(self, ctx, old, values):
        if "id_maquina" in values and int(values["id_maquina"]) != int(old["id_maquina"]):
            _check_maquina_disponivel(ctx.db, values["id_maquina"])

    def after_update(self, ctx, old, new):
        _horas_sub(ctx.db, old["id_maquina"], old["horas_uso"])
        _horas_add(ctx.db, new["id_maquina"], new["horas_uso"])

    def after_delete(self, ctx, old):
        _horas_sub(ctx.db, old["id_maquina"], old["horas_uso"])


def sync_maquina(db, id_maquina, row=None):
    """Mantém a situação e as datas de manutenção da máquina coerentes com suas manutenções."""
    m = db.one("SELECT situacao FROM maquina WHERE id_maquina = %s", (id_maquina,))
    if not m:
        return
    abertas = db.one("SELECT COUNT(*) AS n FROM manutencao WHERE id_maquina = %s AND situacao = 'Em andamento'",
                     (id_maquina,))["n"]
    if abertas > 0 and m["situacao"] == "Operacional":
        db.execute("UPDATE maquina SET situacao = 'Em manutenção' WHERE id_maquina = %s", (id_maquina,))
    elif abertas == 0 and m["situacao"] == "Em manutenção":
        db.execute("UPDATE maquina SET situacao = 'Operacional' WHERE id_maquina = %s", (id_maquina,))
    if row and row["situacao"] == "Concluída":
        db.execute("UPDATE maquina SET data_ultima_manutencao = %s WHERE id_maquina = %s "
                   "AND (data_ultima_manutencao IS NULL OR data_ultima_manutencao <= %s)",
                   (row["data_manutencao"], id_maquina, row["data_manutencao"]))
        if row.get("proxima_manutencao"):
            db.execute("UPDATE maquina SET proxima_manutencao = %s WHERE id_maquina = %s",
                       (row["proxima_manutencao"], id_maquina))


class ManutencaoHooks(Hooks):
    def after_create(self, ctx, row):
        sync_maquina(ctx.db, row["id_maquina"], row)

    def after_update(self, ctx, old, new):
        if int(old["id_maquina"]) != int(new["id_maquina"]):
            sync_maquina(ctx.db, old["id_maquina"])
        sync_maquina(ctx.db, new["id_maquina"], new)

    def after_delete(self, ctx, old):
        sync_maquina(ctx.db, old["id_maquina"])


# ---------------------------------------------------------------------------
# Atividades e culturas
# ---------------------------------------------------------------------------

def _iso(v):
    """Data ISO (AAAA-MM-DD) a partir de str/date/datetime/None."""
    return str(v)[:10] if v else None


def _check_atividade_experimento(ctx, data):
    """Atividade ligada a experimento: mesmo projeto, mesma área e data dentro do período."""
    if not data.get("id_experimento"):
        return
    x = ctx.db.one("SELECT * FROM experimento WHERE id_experimento = %s", (data["id_experimento"],))
    if not x:
        return
    if int(x["id_projeto"]) != int(data["id_projeto"]):
        raise ApiError(400, "O experimento pertence a outro projeto.",
                       {"id_experimento": "Selecione um experimento do mesmo projeto da atividade."})
    if int(x["id_area"]) != int(data["id_area"]):
        raise ApiError(400, "O experimento é conduzido em outra área.",
                       {"id_experimento": "Selecione um experimento da mesma área da atividade."})
    d = _iso(data["data_atividade"])
    if d < _iso(x["data_inicio"]) or (x["data_fim"] and d > _iso(x["data_fim"])):
        raise ApiError(400, "A data da atividade está fora do período do experimento.",
                       {"data_atividade": "Use uma data entre o início e o fim do experimento."})
    if x["situacao"] == "Cancelado":
        raise ApiError(409, "O experimento está cancelado.", {"id_experimento": "Experimento cancelado."})


class AtividadeHooks(Hooks):
    def before_create(self, ctx, values):
        _check_atividade_experimento(ctx, values)

    def before_update(self, ctx, old, values):
        if "id_area" in values and int(values["id_area"]) != int(old["id_area"]):
            n = ctx.db.one(
                "SELECT COUNT(*) AS n FROM atividade_cultura ac JOIN cultura c ON c.id_cultura = ac.id_cultura "
                "WHERE ac.id_atividade = %s AND c.id_area <> %s", (old["id_atividade"], values["id_area"]))["n"]
            if n:
                raise ApiError(409, "Há culturas vinculadas a esta atividade que pertencem a outra área. "
                                    "Remova-as antes de trocar a área.", {"id_area": "Conflito com culturas vinculadas."})
        _check_atividade_experimento(ctx, {**old, **values})

    def before_delete(self, ctx, old):
        # O ON DELETE CASCADE do banco removeria os consumos/usos sem passar pelas regras:
        # por isso o estoque e as horas são devolvidos aqui, antes da exclusão.
        for iu in ctx.db.query("SELECT * FROM insumo_usado WHERE id_atividade = %s", (old["id_atividade"],)):
            add_stock(ctx.db, iu["id_insumo"], iu["qtde_utilizada"])
            log_movement(ctx.db, iu["id_insumo"], "Entrada", iu["qtde_utilizada"], datetime.date.today().isoformat(),
                         f"Estorno: atividade #{old['id_atividade']} excluída", ctx.user["id_usuario"])
        for um in ctx.db.query("SELECT * FROM uso_maquina WHERE id_atividade = %s", (old["id_atividade"],)):
            _horas_sub(ctx.db, um["id_maquina"], um["horas_uso"])


class AtividadeCulturaHooks(Hooks):
    def before_create(self, ctx, values):
        row = ctx.db.one(
            "SELECT a.id_area AS area_atividade, c.id_area AS area_cultura FROM atividade_agricola a, cultura c "
            "WHERE a.id_atividade = %s AND c.id_cultura = %s", (values["id_atividade"], values["id_cultura"]))
        if row and int(row["area_atividade"]) != int(row["area_cultura"]):
            raise ApiError(400, "A cultura não pertence à área desta atividade.",
                           {"id_cultura": "Selecione uma cultura da mesma área da atividade."})


class ColheitaHooks(Hooks):
    @staticmethod
    def _validar_e_calcular(ctx, data):
        vinc = ctx.db.one("SELECT 1 AS x FROM atividade_cultura WHERE id_atividade = %s AND id_cultura = %s",
                          (data["id_atividade"], data["id_cultura"]))
        if not vinc:
            raise ApiError(400, "A cultura colhida precisa estar vinculada à atividade.",
                           {"id_cultura": "Vincule a cultura à atividade antes de registrar a colheita."})
        area = D(ctx.db.one("SELECT area_cultivada FROM cultura WHERE id_cultura = %s", (data["id_cultura"],))["area_cultivada"])
        if area > 0:
            return (D(data["qtde_produzida"]) / area).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return None

    def before_create(self, ctx, values):
        values["produtividade"] = self._validar_e_calcular(ctx, values)

    def before_update(self, ctx, old, values):
        merged = {**old, **values}
        values["produtividade"] = self._validar_e_calcular(ctx, merged)


# ---------------------------------------------------------------------------
# Experimentos, resultados científicos, animais e manejo
# ---------------------------------------------------------------------------

class ExperimentoHooks(Hooks):
    @staticmethod
    def _check(ctx, data):
        ok = ctx.db.one("SELECT 1 AS x FROM projeto_utiliza_area WHERE id_projeto = %s AND id_area = %s",
                        (data["id_projeto"], data["id_area"]))
        if not ok:
            raise ApiError(400, "A área não está entre as áreas utilizadas pelo projeto.",
                           {"id_area": "Vincule a área ao projeto antes de criar o experimento."})

    def before_create(self, ctx, values):
        self._check(ctx, values)

    def before_update(self, ctx, old, values):
        merged = {**old, **values}
        self._check(ctx, merged)
        mudou = any(k in values and str(values[k]) != str(old[k]) for k in ("id_projeto", "id_area", "data_inicio", "data_fim"))
        if mudou:
            n = ctx.db.one("SELECT COUNT(*) AS n FROM atividade_agricola WHERE id_experimento = %s",
                           (old["id_experimento"],))["n"]
            if n:
                raise ApiError(409, "Há atividades vinculadas a este experimento. Desvincule-as antes de alterar "
                                    "projeto, área ou período.")


class ResultadoHooks(Hooks):
    @staticmethod
    def _check(ctx, data):
        x = ctx.db.one("SELECT situacao, data_inicio FROM experimento WHERE id_experimento = %s", (data["id_experimento"],))
        if not x:
            return
        if x["situacao"] in ("Planejado", "Cancelado"):
            raise ApiError(409, f"Não é possível registrar resultados em experimento {x['situacao'].lower()}.",
                           {"id_experimento": "Experimento precisa estar em andamento ou concluído."})
        if _iso(data["data_registro"]) < _iso(x["data_inicio"]):
            raise ApiError(400, "A data do resultado é anterior ao início do experimento.",
                           {"data_registro": "Use uma data a partir do início do experimento."})

    def before_create(self, ctx, values):
        self._check(ctx, values)

    def before_update(self, ctx, old, values):
        self._check(ctx, {**old, **values})


class AnimalHooks(Hooks):
    @staticmethod
    def _check(ctx, data):
        if data.get("data_nascimento") and _iso(data["data_nascimento"]) > datetime.date.today().isoformat():
            raise ApiError(400, "A data de nascimento não pode ser futura.", {"data_nascimento": "Data inválida."})
        if data.get("id_experimento"):
            x = ctx.db.one("SELECT id_projeto FROM experimento WHERE id_experimento = %s", (data["id_experimento"],))
            if x:
                if data.get("id_projeto") and int(data["id_projeto"]) != int(x["id_projeto"]):
                    raise ApiError(400, "O projeto do animal difere do projeto do experimento.",
                                   {"id_projeto": "Use o projeto do experimento ou deixe em branco."})
                data["id_projeto"] = x["id_projeto"]

    def before_create(self, ctx, values):
        self._check(ctx, values)

    def before_update(self, ctx, old, values):
        merged = {**old, **values}
        self._check(ctx, merged)
        if merged.get("id_projeto") is not None and "id_projeto" not in values:
            values["id_projeto"] = merged["id_projeto"]


class ManejoHooks(Hooks):
    @staticmethod
    def _check(ctx, data):
        a = ctx.db.one("SELECT situacao, data_nascimento FROM animal WHERE id_animal = %s", (data["id_animal"],))
        if not a:
            return
        if a["situacao"] != "Ativo":
            raise ApiError(409, f"O animal está com situação \"{a['situacao']}\"; só animais ativos recebem manejo.",
                           {"id_animal": "Animal não está ativo."})
        if a["data_nascimento"] and _iso(data["data_manejo"]) < _iso(a["data_nascimento"]):
            raise ApiError(400, "A data do manejo é anterior ao nascimento do animal.",
                           {"data_manejo": "Data inválida."})
        if data.get("tipo") == "Pesagem" and not data.get("peso_kg"):
            raise ApiError(400, "Informe o peso para registrar uma pesagem.", {"peso_kg": "Obrigatório para pesagem."})

    def before_create(self, ctx, values):
        self._check(ctx, values)

    def before_update(self, ctx, old, values):
        self._check(ctx, {**old, **values})


# ---------------------------------------------------------------------------
# Solicitações
# ---------------------------------------------------------------------------

class SolicitacaoHooks(Hooks):
    def before_create(self, ctx, values):
        if ctx.user["perfil_acesso"] == EST:     # estudante só abre solicitações em seu próprio nome
            values["id_solicitante"] = ctx.user["id_usuario"]
            values["situacao"] = "Aberta"
            values["id_responsavel"] = None
            values["data_execucao"] = None

    def _autorizar(self, ctx, old):
        if ctx.user["perfil_acesso"] == EST and (
                int(old["id_solicitante"]) != int(ctx.user["id_usuario"]) or old["situacao"] != "Aberta"):
            raise ApiError(403, "Estudantes só podem alterar suas próprias solicitações enquanto estiverem 'Abertas'.")

    def before_update(self, ctx, old, values):
        self._autorizar(ctx, old)
        if ctx.user["perfil_acesso"] == EST:
            for k in ("situacao", "id_responsavel", "id_solicitante", "data_execucao"):
                values.pop(k, None)
        if values.get("situacao") == "Concluída" and not (values.get("data_execucao") or old.get("data_execucao")):
            values["data_execucao"] = datetime.date.today().isoformat()

    def before_delete(self, ctx, old):
        self._autorizar(ctx, old)


# ---------------------------------------------------------------------------
# Usuários
# ---------------------------------------------------------------------------

def _hash(pw):
    return generate_password_hash(pw, method="pbkdf2:sha256:260000")


class UsuarioHooks(Hooks):
    def before_create(self, ctx, values):
        if len(values["senha"]) < 6:
            raise ApiError(400, "Dados inválidos", {"senha": "A senha deve ter ao menos 6 caracteres."})
        values["senha"] = _hash(values["senha"])

    def before_update(self, ctx, old, values):
        if "senha" in values:
            if values["senha"] is None or values["senha"] == "":
                values.pop("senha")
            elif len(values["senha"]) < 6:
                raise ApiError(400, "Dados inválidos", {"senha": "A senha deve ter ao menos 6 caracteres."})
            else:
                values["senha"] = _hash(values["senha"])
        if int(old["id_usuario"]) == int(ctx.user["id_usuario"]):
            if values.get("status") == "Inativo":
                raise ApiError(400, "Você não pode inativar a própria conta.", {"status": "Operação não permitida."})
            if "perfil_acesso" in values and values["perfil_acesso"] != ADMIN:
                raise ApiError(400, "Você não pode remover o próprio perfil de administrador.",
                               {"perfil_acesso": "Operação não permitida."})

    def before_delete(self, ctx, old):
        if int(old["id_usuario"]) == int(ctx.user["id_usuario"]):
            raise ApiError(400, "Você não pode excluir a própria conta.")


HOOKS = {
    "usuario": UsuarioHooks(),
    "atividade": AtividadeHooks(),
    "atividade_cultura": AtividadeCulturaHooks(),
    "colheita": ColheitaHooks(),
    "insumo_usado": InsumoUsadoHooks(),
    "movimentacao": MovimentacaoHooks(),
    "uso_maquina": UsoMaquinaHooks(),
    "manutencao": ManutencaoHooks(),
    "solicitacao": SolicitacaoHooks(),
    "experimento": ExperimentoHooks(),
    "resultado": ResultadoHooks(),
    "animal": AnimalHooks(),
    "manejo": ManejoHooks(),
}
NULL_HOOKS = Hooks()
