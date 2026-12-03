"""Painel (dashboard) e relatórios gerenciais (RF11). Somente consultas SQL com JOIN/GROUP BY."""
from datetime import date, timedelta

from .errors import ApiError
from .hooks import D


def dashboard(db):
    hoje = date.today()
    h = hoje.isoformat()
    n = lambda sql, p=(): db.one(sql, p)["n"]

    cards = {
        "projetos_andamento": n("SELECT COUNT(*) AS n FROM projeto WHERE situacao = 'Em andamento'"),
        "areas": n("SELECT COUNT(*) AS n FROM area"),
        "area_total_ha": float(D(db.one("SELECT COALESCE(SUM(tamanho_ha),0) AS n FROM area")["n"])),
        "culturas_ativas": n("SELECT COUNT(*) AS n FROM cultura WHERE previsao_colheita IS NULL OR previsao_colheita >= %s", (h,)),
        "maquinas_operacionais": n("SELECT COUNT(*) AS n FROM maquina WHERE situacao = 'Operacional'"),
        "maquinas_total": n("SELECT COUNT(*) AS n FROM maquina"),
        "solicitacoes_abertas": n("SELECT COUNT(*) AS n FROM solicitacao_servico "
                                  "WHERE situacao IN ('Aberta','Em análise','Aprovada','Em execução')"),
        "atividades_mes": n("SELECT COUNT(*) AS n FROM atividade_agricola WHERE data_atividade >= %s",
                            (hoje.replace(day=1).isoformat(),)),
    }
    estoque_critico = db.query(
        "SELECT id_insumo, nome, qtde_disponivel, estoque_minimo, unidade_medida FROM insumo "
        "WHERE qtde_disponivel <= estoque_minimo ORDER BY nome")
    vencendo = db.query(
        "SELECT id_insumo, nome, data_validade FROM insumo WHERE data_validade IS NOT NULL AND data_validade <= %s "
        "ORDER BY data_validade", ((hoje + timedelta(days=60)).isoformat(),))
    for v in vencendo:
        v["vencido"] = str(v["data_validade"]) < h
    manut = db.query(
        "SELECT id_maquina, nome, proxima_manutencao, situacao FROM maquina "
        "WHERE proxima_manutencao IS NOT NULL AND proxima_manutencao <= %s ORDER BY proxima_manutencao",
        ((hoje + timedelta(days=30)).isoformat(),))
    for m in manut:
        m["atrasada"] = str(m["proxima_manutencao"]) < h
    solicitacoes = db.query(
        "SELECT s.id_solicitacao, s.tipo_servico, s.prioridade, s.situacao, s.data_prevista, a.nome_identificacao AS area "
        "FROM solicitacao_servico s JOIN area a ON a.id_area = s.id_area "
        "WHERE s.situacao IN ('Aberta','Em análise','Aprovada','Em execução') "
        "ORDER BY CASE s.prioridade WHEN 'Urgente' THEN 1 WHEN 'Alta' THEN 2 WHEN 'Média' THEN 3 ELSE 4 END, s.data_solicitacao "
        "LIMIT 6")
    ultimas = db.query(
        "SELECT a.id_atividade, a.tipo_atividade, a.data_atividade, p.titulo AS projeto, ar.nome_identificacao AS area, "
        "u.nome_completo AS responsavel FROM atividade_agricola a "
        "JOIN projeto p ON p.id_projeto = a.id_projeto JOIN area ar ON ar.id_area = a.id_area "
        "JOIN usuario u ON u.id_usuario = a.id_responsavel ORDER BY a.data_atividade DESC, a.id_atividade DESC LIMIT 6")
    clima = []
    for e in db.query("SELECT id_estacao, identificacao FROM estacao_meteorologica WHERE status = 'Ativa' ORDER BY identificacao"):
        d = db.one("SELECT data_medicao, horario, temperatura, umidade_relativa, precipitacao, vel_vento "
                   "FROM dado_meteorologico WHERE id_estacao = %s ORDER BY data_medicao DESC, horario DESC LIMIT 1",
                   (e["id_estacao"],))
        if d:
            clima.append({"estacao": e["identificacao"], **d})
    return {"cards": cards, "estoque_critico": estoque_critico, "insumos_vencendo": vencendo,
            "manutencoes_proximas": manut, "solicitacoes": solicitacoes, "ultimas_atividades": ultimas, "clima": clima}


# ---------------------------------------------------------------------------
# Relatórios
# ---------------------------------------------------------------------------

def _periodo(args, campo):
    w, p = [], []
    if args.get("de"):
        w.append(f"{campo} >= %s")
        p.append(args["de"])
    if args.get("ate"):
        w.append(f"{campo} <= %s")
        p.append(args["ate"])
    return w, p


def _where(w):
    return (" WHERE " + " AND ".join(w)) if w else ""


def rel_consumo(db, a):
    w, p = _periodo(a, "data_atividade")
    rows = db.query(
        "SELECT projeto, insumo, unidade_medida, COUNT(*) AS aplicacoes, SUM(qtde_utilizada) AS total "
        f"FROM vw_consumo_insumo{_where(w)} GROUP BY projeto, insumo, unidade_medida ORDER BY projeto, insumo", p)
    return [("projeto", "Projeto"), ("insumo", "Insumo"), ("unidade_medida", "Unidade"),
            ("aplicacoes", "Aplicações"), ("total", "Total consumido")], rows


def rel_estoque(db, a):
    hoje = date.today()
    rows = db.query("SELECT * FROM vw_estoque_insumo ORDER BY CASE situacao_estoque WHEN 'Crítico' THEN 0 ELSE 1 END, nome")
    for r in rows:
        v = r["data_validade"]
        r["validade_situacao"] = ("Sem validade" if not v else "Vencido" if str(v) < hoje.isoformat()
                                  else "Vence em 60 dias" if str(v) <= (hoje + timedelta(days=60)).isoformat() else "Ok")
    return [("nome", "Insumo"), ("categoria", "Categoria"), ("unidade_medida", "Unidade"),
            ("qtde_disponivel", "Saldo"), ("estoque_minimo", "Mínimo"), ("situacao_estoque", "Situação do estoque"),
            ("data_validade", "Validade"), ("validade_situacao", "Situação da validade"),
            ("local_armazenamento", "Local")], rows


def rel_producao(db, a):
    rows = db.query("SELECT * FROM vw_producao_cultura WHERE qtde_colheitas > 0 ORDER BY nome_cultura, variedade")
    for r in rows:
        area = D(r["area_cultivada"])
        r["produtividade_media"] = float((D(r["total_produzido"]) / area).quantize(D("0.01"))) if area > 0 else None
    return [("nome_cultura", "Cultura"), ("variedade", "Variedade"), ("safra", "Safra"), ("area", "Área"),
            ("area_cultivada", "Área cultivada (ha)"), ("qtde_colheitas", "Colheitas"),
            ("total_produzido", "Total produzido"), ("unidade_medida", "Unidade"),
            ("produtividade_media", "Produtividade (por ha)")], rows


def rel_manutencao(db, a):
    w, p = _periodo(a, "mt.data_manutencao")
    rows = db.query(
        "SELECT m.nome, m.numero_patrimonio, COUNT(mt.id_manutencao) AS manutencoes, SUM(mt.custo) AS custo_total, "
        "m.horas_utilizacao FROM maquina m JOIN manutencao mt ON mt.id_maquina = m.id_maquina"
        f"{_where(w)} GROUP BY m.id_maquina, m.nome, m.numero_patrimonio, m.horas_utilizacao ORDER BY custo_total DESC", p)
    return [("nome", "Máquina"), ("numero_patrimonio", "Patrimônio"), ("manutencoes", "Manutenções"),
            ("custo_total", "Custo total (R$)"), ("horas_utilizacao", "Horas de uso")], rows


def rel_atividades(db, a):
    w, p = _periodo(a, "a.data_atividade")
    if a.get("id_projeto"):
        w.append("a.id_projeto = %s")
        p.append(a["id_projeto"])
    rows = db.query(
        "SELECT a.data_atividade, a.tipo_atividade, p.titulo AS projeto, ar.nome_identificacao AS area, "
        "u.nome_completo AS responsavel, a.descricao FROM atividade_agricola a "
        "JOIN projeto p ON p.id_projeto = a.id_projeto JOIN area ar ON ar.id_area = a.id_area "
        f"JOIN usuario u ON u.id_usuario = a.id_responsavel{_where(w)} ORDER BY a.data_atividade DESC, a.id_atividade DESC", p)
    return [("data_atividade", "Data"), ("tipo_atividade", "Atividade"), ("projeto", "Projeto"), ("area", "Área"),
            ("responsavel", "Responsável"), ("descricao", "Descrição")], rows


def rel_clima(db, a):
    w, p = _periodo(a, "d.data_medicao")
    rows = db.query(
        "SELECT e.identificacao, COUNT(*) AS leituras, AVG(d.temperatura) AS temp_media, MAX(d.temperatura) AS temp_max, "
        "MIN(d.temperatura) AS temp_min, SUM(d.precipitacao) AS chuva_total FROM dado_meteorologico d "
        f"JOIN estacao_meteorologica e ON e.id_estacao = d.id_estacao{_where(w)} "
        "GROUP BY e.id_estacao, e.identificacao ORDER BY e.identificacao", p)
    for r in rows:
        for k in ("temp_media", "temp_max", "temp_min", "chuva_total"):
            r[k] = round(float(r[k]), 1) if r[k] is not None else None
    return [("identificacao", "Estação"), ("leituras", "Leituras"), ("temp_media", "Temp. média (°C)"),
            ("temp_max", "Máx (°C)"), ("temp_min", "Mín (°C)"), ("chuva_total", "Chuva total (mm)")], rows


def _r1(rows, keys):
    for r in rows:
        for k in keys:
            r[k] = round(float(r[k]), 1) if r[k] is not None else None


def rel_clima_experimento(db, a):
    rows = db.query("SELECT titulo, area, estacao, data_inicio, data_fim, leituras, temp_media, temp_max, chuva_total "
                    "FROM vw_clima_experimento ORDER BY data_inicio DESC")
    _r1(rows, ("temp_media", "temp_max", "chuva_total"))
    for r in rows:
        r["periodo"] = f"{str(r['data_inicio'])[:10]} a {str(r['data_fim'])[:10] if r['data_fim'] else 'em aberto'}"
    return [("titulo", "Experimento"), ("area", "Área"), ("estacao", "Estação de referência"), ("periodo", "Período"),
            ("leituras", "Leituras"), ("temp_media", "Temp. média (°C)"), ("temp_max", "Máx (°C)"),
            ("chuva_total", "Chuva total (mm)")], rows


def rel_clima_atividade(db, a):
    w, p = _periodo(a, "data_atividade")
    rows = db.query("SELECT tipo_atividade, data_atividade, area, estacao, leituras, temp_media, umidade_media, chuva_total "
                    f"FROM vw_clima_atividade{_where(w)} ORDER BY data_atividade DESC", p)
    _r1(rows, ("temp_media", "umidade_media", "chuva_total"))
    return [("data_atividade", "Data"), ("tipo_atividade", "Atividade"), ("area", "Área"), ("estacao", "Estação"),
            ("leituras", "Leituras"), ("temp_media", "Temp. média (°C)"), ("umidade_media", "Umidade média (%)"),
            ("chuva_total", "Chuva (mm)")], rows


def rel_animais(db, a):
    rows = db.query(
        "SELECT an.identificacao, an.especie, an.raca, ar.nome_identificacao AS area, an.situacao, "
        "(SELECT m.peso_kg FROM manejo_animal m WHERE m.id_animal = an.id_animal AND m.tipo = 'Pesagem' "
        " ORDER BY m.data_manejo ASC, m.id_manejo ASC LIMIT 1) AS peso_inicial, "
        "(SELECT m.peso_kg FROM manejo_animal m WHERE m.id_animal = an.id_animal AND m.tipo = 'Pesagem' "
        " ORDER BY m.data_manejo DESC, m.id_manejo DESC LIMIT 1) AS peso_atual, "
        "(SELECT COUNT(*) FROM manejo_animal m WHERE m.id_animal = an.id_animal) AS manejos "
        "FROM animal an JOIN area ar ON ar.id_area = an.id_area ORDER BY an.identificacao")
    for r in rows:
        pi, pa = r["peso_inicial"], r["peso_atual"]
        r["ganho_kg"] = round(float(pa) - float(pi), 1) if pi is not None and pa is not None else None
        r["peso_inicial"] = float(pi) if pi is not None else None
        r["peso_atual"] = float(pa) if pa is not None else None
    return [("identificacao", "Animal"), ("especie", "Espécie"), ("raca", "Raça"), ("area", "Área"),
            ("situacao", "Situação"), ("peso_inicial", "Peso inicial (kg)"), ("peso_atual", "Peso atual (kg)"),
            ("ganho_kg", "Ganho (kg)"), ("manejos", "Manejos")], rows


def rel_solicitacoes(db, a):
    w, p = _periodo(a, "data_solicitacao")
    rows = db.query(
        "SELECT situacao, prioridade, COUNT(*) AS quantidade FROM solicitacao_servico"
        f"{_where(w)} GROUP BY situacao, prioridade ORDER BY situacao, prioridade", p)
    return [("situacao", "Situação"), ("prioridade", "Prioridade"), ("quantidade", "Quantidade")], rows


REPORTS = {
    "consumo_insumos": ("Consumo de insumos por projeto", rel_consumo, True),
    "estoque": ("Posição de estoque e validade", rel_estoque, False),
    "producao": ("Produção por cultura", rel_producao, False),
    "manutencao": ("Custos de manutenção por máquina", rel_manutencao, True),
    "atividades": ("Histórico de atividades agrícolas", rel_atividades, True),
    "clima": ("Resumo meteorológico por estação", rel_clima, True),
    "solicitacoes": ("Solicitações por situação e prioridade", rel_solicitacoes, True),
    "clima_atividades": ("Clima nas datas das atividades agrícolas", rel_clima_atividade, True),
    "clima_experimentos": ("Clima durante os experimentos", rel_clima_experimento, False),
    "animais": ("Animais: situação e ganho de peso", rel_animais, False),
}


def list_reports():
    return [{"key": k, "title": v[0], "periodo": v[2]} for k, v in REPORTS.items()]


def run_report(db, key, args):
    if key not in REPORTS:
        raise ApiError(404, "Relatório não encontrado.")
    title, fn, _ = REPORTS[key]
    cols, rows = fn(db, args)
    return {"key": key, "title": title, "columns": [{"key": k, "label": l} for k, l in cols], "rows": rows,
            "generated_at": date.today().isoformat()}
