"""Erros da API e tradução de erros de integridade do banco em mensagens amigáveis."""
import re


class ApiError(Exception):
    def __init__(self, status, message, errors=None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.errors = errors or {}


# Mensagens para CHECK (nome da constraint -> mensagem)
CK_MESSAGES = {
    "ck_usuario_perfil": "Perfil de acesso inválido.",
    "ck_usuario_status": "Status inválido.",
    "ck_area_tamanho": "O tamanho da área deve ser maior que zero.",
    "ck_area_situacao": "Situação de uso inválida.",
    "ck_estacao_status": "Status da estação inválido.",
    "ck_estacao_lat": "Latitude deve estar entre -90 e 90.",
    "ck_estacao_lon": "Longitude deve estar entre -180 e 180.",
    "ck_projeto_tipo": "Tipo de projeto inválido.",
    "ck_projeto_situacao": "Situação do projeto inválida.",
    "ck_projeto_datas": "A data de término não pode ser anterior à data de início.",
    "ck_cultura_area": "A área cultivada deve ser maior que zero.",
    "ck_cultura_datas": "A previsão de colheita não pode ser anterior à data de plantio.",
    "ck_colheita_qtde": "A quantidade produzida não pode ser negativa.",
    "ck_insumo_qtde": "A quantidade disponível não pode ser negativa.",
    "ck_insumo_minimo": "O estoque mínimo não pode ser negativo.",
    "ck_insumo_validade": "A validade não pode ser anterior à data de entrada.",
    "ck_iu_qtde": "A quantidade utilizada deve ser maior que zero.",
    "ck_mov_tipo": "Tipo de movimentação inválido.",
    "ck_mov_qtde": "A quantidade deve ser maior que zero.",
    "ck_maquina_horas": "As horas de utilização não podem ser negativas.",
    "ck_maquina_ano": "Ano de aquisição inválido.",
    "ck_maquina_situacao": "Situação da máquina inválida.",
    "ck_um_horas": "As horas de uso não podem ser negativas.",
    "ck_um_datas": "A data final não pode ser anterior à data inicial.",
    "ck_manut_tipo": "Tipo de manutenção inválido.",
    "ck_manut_custo": "O custo não pode ser negativo.",
    "ck_manut_situacao": "Situação da manutenção inválida.",
    "ck_sol_prioridade": "Prioridade inválida.",
    "ck_sol_situacao": "Situação da solicitação inválida.",
    "ck_sol_datas": "A data prevista não pode ser anterior à data da solicitação.",
    "ck_meteo_umidade": "A umidade relativa deve estar entre 0 e 100.",
    "ck_meteo_precip": "A precipitação não pode ser negativa.",
    "ck_meteo_vento": "A velocidade do vento não pode ser negativa.",
    "ck_solo_umidade": "A umidade do solo deve estar entre 0 e 100.",
    "ck_solo_ph": "O pH deve estar entre 0 e 14.",
    "ck_solo_prof": "A profundidade não pode ser negativa.",
}

# Mensagens para UNIQUE (nome da constraint ou "tabela.coluna" -> mensagem)
UQ_MESSAGES = {
    "uq_usuario_cpf": "Já existe um usuário com este CPF.",
    "uq_usuario_email": "Já existe um usuário com este e-mail.",
    "uq_usuario_login": "Este login já está em uso.",
    "usuario.cpf": "Já existe um usuário com este CPF.",
    "usuario.email": "Já existe um usuário com este e-mail.",
    "usuario.login": "Este login já está em uso.",
    "uq_area_nome": "Já existe uma área com este nome.",
    "area.nome_identificacao": "Já existe uma área com este nome.",
    "uq_estacao_identificacao": "Já existe uma estação com esta identificação.",
    "estacao_meteorologica.identificacao": "Já existe uma estação com esta identificação.",
    "uq_maquina_patrimonio": "Já existe uma máquina com este número de patrimônio.",
    "maquina.numero_patrimonio": "Já existe uma máquina com este número de patrimônio.",
}


def translate_integrity_error(exc, op="save"):
    """Converte IntegrityError (PyMySQL ou sqlite3) em ApiError com mensagem clara."""
    text = str(exc)
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else None

    m = re.search(r"(ck_[a-z0-9_]+)", text)
    if (code == 3819 or "CHECK constraint" in text or "Check constraint" in text) and m:
        return ApiError(400, CK_MESSAGES.get(m.group(1), "Valor inválido (restrição de integridade)."))
    if code == 3819 or "CHECK constraint" in text:
        return ApiError(400, "Valor inválido (restrição de integridade).")

    if code == 1062 or "UNIQUE constraint failed" in text or "Duplicate entry" in text:
        m = re.search(r"(uq_[a-z0-9_]+)", text) or re.search(r"UNIQUE constraint failed: ([a-z_]+\.[a-z_]+)", text)
        key = m.group(1) if m else ""
        return ApiError(409, UQ_MESSAGES.get(key, "Registro duplicado: já existe um registro com estes dados."))

    if code == 1451 or (op == "delete" and "FOREIGN KEY" in text):
        return ApiError(409, "Não é possível excluir: existem registros vinculados a este item.")
    if code == 1452 or "FOREIGN KEY" in text:
        return ApiError(400, "Referência inválida: o registro relacionado não existe.")
    if code == 1048 or "NOT NULL constraint failed" in text:
        return ApiError(400, "Há campos obrigatórios não preenchidos.")
    return ApiError(400, "Operação rejeitada pelo banco de dados: " + text[:200])


def db_exceptions():
    """Tupla com as classes de exceção de banco conhecidas (sqlite3 e, se instalado, PyMySQL)."""
    import sqlite3
    ex = [sqlite3.Error]
    try:
        import pymysql
        ex.append(pymysql.MySQLError)
    except ImportError:
        pass
    return tuple(ex)


def translate_db_error(exc, op="save"):
    """Traduz qualquer erro de banco em ApiError."""
    import sqlite3
    code = exc.args[0] if exc.args and isinstance(exc.args[0], int) else None
    if isinstance(exc, sqlite3.IntegrityError) or code in (3819, 1062, 1451, 1452, 1048, 1406, 1264):
        if code in (1406, 1264):
            return ApiError(400, "Valor fora do limite permitido para o campo.")
        return translate_integrity_error(exc, op)
    if code in (2002, 2003, 2006, 2013, 1040, 1045, 1049) or "locked" in str(exc):
        return ApiError(503, "Banco de dados indisponível no momento. Tente novamente.")
    return ApiError(500, "Erro inesperado no banco de dados.")
