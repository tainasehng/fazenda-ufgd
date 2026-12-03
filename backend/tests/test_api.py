"""Testes da API: autenticação, permissões, CRUD, regras de negócio e integridade."""
import pytest

from app.meta import ENTITIES
from conftest import Client, saldo


# ------------------------------------------------------------------ autenticação
def test_health(app):
    assert app.test_client().get("/api/health").get_json()["status"] == "ok"


def test_login_ok_e_senha_nao_vaza(app):
    r = app.test_client().post("/api/auth/login", json={"login": "carlosm", "senha": "senha123"})
    j = r.get_json()
    assert r.status_code == 200 and j["token"] and j["user"]["perfil_acesso"] == "Administrador"
    assert "senha" not in j["user"]


def test_login_invalido(app):
    r = app.test_client().post("/api/auth/login", json={"login": "carlosm", "senha": "errada"})
    assert r.status_code == 401


def test_bloqueio_apos_falhas(app):
    c = app.test_client()
    for _ in range(3):
        c.post("/api/auth/login", json={"login": "anas", "senha": "x"})
    assert c.post("/api/auth/login", json={"login": "anas", "senha": "senha123"}).status_code == 429


def test_rota_protegida_exige_token(app):
    assert app.test_client().get("/api/area").status_code == 401
    assert app.test_client().get("/api/area", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_usuario_inativo_nao_loga(admin, app):
    admin.put("/api/usuario/8", {"status": "Inativo"})
    r = app.test_client().post("/api/auth/login", json={"login": "julianac", "senha": "senha123"})
    assert r.status_code == 403


def test_trocar_senha(app):
    c = Client(app).login("anas")
    assert c.post("/api/auth/trocar-senha", {"atual": "errada", "nova": "novasenha"}).status_code == 400
    assert c.post("/api/auth/trocar-senha", {"atual": "senha123", "nova": "novasenha"}).status_code == 200
    Client(app).login("anas", "novasenha")


# ------------------------------------------------------------------ CRUD genérico
@pytest.mark.parametrize("key", list(ENTITIES))
def test_listagem_de_todas_as_entidades(admin, key):
    r = admin.get(f"/api/{key}")
    assert r.status_code == 200, r.get_json()
    j = r.get_json()
    assert "items" in j and j["total"] >= 0
    if key == "usuario":
        assert all("senha" not in u for u in j["items"])


def test_crud_area_completo(admin):
    r = admin.post("/api/area", {"nome_identificacao": "Gleba Teste", "tamanho_ha": "3,5", "tipo_area": "Pesquisa"})
    assert r.status_code == 201
    a = r.get_json()
    assert a["tamanho_ha"] == 3.5 and a["situacao_uso"] == "Em uso"
    r = admin.put(f"/api/area/{a['id_area']}", {"localizacao": "Setor Teste"})
    assert r.get_json()["localizacao"] == "Setor Teste"
    assert admin.delete(f"/api/area/{a['id_area']}").status_code == 204
    assert admin.get(f"/api/area/{a['id_area']}").status_code == 404


def test_validacoes(admin):
    r = admin.post("/api/area", {"nome_identificacao": "", "tamanho_ha": "-2"})
    f = r.get_json()["fields"]
    assert r.status_code == 400 and "nome_identificacao" in f and "tamanho_ha" in f
    assert admin.post("/api/projeto", {"titulo": "X", "tipo_projeto": "Inválido", "data_inicio": "31/02/2026",
                                       "id_coordenador": 1}).status_code == 400


def test_unique_cpf_e_email(admin):
    base = {"nome_completo": "Novo", "cpf": "111.222.333-44", "email": "novo@ufgd.edu.br", "login": "novo", "senha": "abc123"}
    r = admin.post("/api/usuario", base)
    assert r.status_code == 409 and "CPF" in r.get_json()["error"]
    base["cpf"] = "12345678901"
    base["email"] = "carlos.mendes@ufgd.edu.br"
    assert "e-mail" in admin.post("/api/usuario", base).get_json()["error"]


def test_senha_gravada_com_hash(admin, app):
    r = admin.post("/api/usuario", {"nome_completo": "Novo", "cpf": "12345678901", "email": "n@ufgd.edu.br",
                                    "login": "novo", "senha": "abc123", "perfil_acesso": "Pesquisador"})
    assert r.status_code == 201
    Client(app).login("novo", "abc123")
    from app.db import connect
    db = connect(app.config["CFG"])
    assert db.one("SELECT senha FROM usuario WHERE login='novo'")["senha"].startswith("pbkdf2:")


def test_check_de_datas_no_banco(admin):
    r = admin.post("/api/projeto", {"titulo": "P", "tipo_projeto": "Ensino", "data_inicio": "2026-05-01",
                                    "data_termino": "2026-01-01", "id_coordenador": 1})
    assert r.status_code == 400 and "término" in r.get_json()["error"]


def test_fk_inexistente(admin):
    r = admin.post("/api/cultura", {"nome_cultura": "Soja", "area_cultivada": 1, "id_area": 999})
    assert r.status_code == 400 and "id_area" in r.get_json()["fields"]


def test_exclusao_bloqueada_por_vinculo(admin):
    r = admin.delete("/api/usuario/1")        # coordena projetos
    assert r.status_code in (400, 409)
    r = admin.delete("/api/area/1")
    assert r.status_code == 409 and "vinculados" in r.get_json()["error"]


def test_busca_e_filtros(admin):
    j = admin.get("/api/cultura?q=soja").get_json()
    assert j["total"] == 2
    j = admin.get("/api/atividade?f_id_projeto=1").get_json()
    assert j["total"] and all(i["id_projeto"] == 1 for i in j["items"])
    j = admin.get("/api/atividade?de=2026-11-01&ate=2026-11-30").get_json()
    assert all("2026-11" in i["data_atividade"] for i in j["items"])
    j = admin.get("/api/atividade?per_page=3&page=2").get_json()
    assert len(j["items"]) == 3 and j["pages"] >= 4


def test_rotulos_de_chaves_estrangeiras(admin):
    i = admin.get("/api/atividade/1").get_json()
    assert i["_fk"]["id_projeto"] == "Otimização da Soja" and i["_fk"]["id_responsavel"] == "Roberto Santos"


# ------------------------------------------------------------------ permissões
def test_estudante_somente_leitura(estudante):
    assert estudante.get("/api/area").status_code == 200
    assert estudante.post("/api/area", {"nome_identificacao": "X", "tamanho_ha": 1}).status_code == 403
    assert estudante.get("/api/usuario").status_code == 403
    assert estudante.get("/api/auditoria").status_code == 403
    assert estudante.get("/api/meta").get_json()["entities"].get("usuario") is None


def test_pesquisador_nao_mexe_em_estoque(pesquisador):
    assert pesquisador.post("/api/insumo", {}).status_code == 403
    assert pesquisador.post("/api/movimentacao", {}).status_code == 403


def test_estudante_abre_solicitacao_em_seu_nome(estudante):
    r = estudante.post("/api/solicitacao", {"data_solicitacao": "2026-12-01", "tipo_servico": "Roçada",
                                            "id_area": 1, "id_solicitante": 1, "situacao": "Concluída"})
    j = r.get_json()
    assert r.status_code == 201 and j["id_solicitante"] == 7 and j["situacao"] == "Aberta"
    k = j["id_solicitacao"]
    assert estudante.put(f"/api/solicitacao/{k}", {"descricao": "ok"}).status_code == 200
    assert estudante.put("/api/solicitacao/1", {"descricao": "x"}).status_code == 403   # de outro usuário


# ------------------------------------------------------------------ estoque
def test_uso_de_insumo_baixa_estoque_e_gera_movimentacao(tecnico):
    antes = saldo(tecnico, 1)
    r = tecnico.post("/api/insumo_usado", {"id_atividade": 2, "id_insumo": 1, "qtde_utilizada": 25})
    assert r.status_code == 201
    assert saldo(tecnico, 1) == antes - 25
    movs = tecnico.get("/api/movimentacao?f_id_insumo=1&per_page=50").get_json()["items"]
    assert any(m["tipo"] == "Saída" and m["id_insumo_usado"] == r.get_json()["id_insumo_usado"] for m in movs)


def test_estoque_insuficiente_nao_grava_nada(tecnico):
    antes = saldo(tecnico, 1)
    n = tecnico.get("/api/insumo_usado").get_json()["total"]
    r = tecnico.post("/api/insumo_usado", {"id_atividade": 2, "id_insumo": 1, "qtde_utilizada": 99999})
    assert r.status_code == 409 and "insuficiente" in r.get_json()["error"].lower()
    assert saldo(tecnico, 1) == antes
    assert tecnico.get("/api/insumo_usado").get_json()["total"] == n


def test_editar_e_excluir_uso_ajusta_estoque(tecnico):
    iu = tecnico.post("/api/insumo_usado", {"id_atividade": 2, "id_insumo": 1, "qtde_utilizada": 10}).get_json()
    base = saldo(tecnico, 1)
    tecnico.put(f"/api/insumo_usado/{iu['id_insumo_usado']}", {"qtde_utilizada": 30})
    assert saldo(tecnico, 1) == base - 20
    tecnico.delete(f"/api/insumo_usado/{iu['id_insumo_usado']}")
    assert saldo(tecnico, 1) == base + 10
    estornos = [m for m in tecnico.get("/api/movimentacao?f_id_insumo=1&per_page=100").get_json()["items"]
                if "Estorno" in (m["observacoes"] or "")]
    assert estornos


def test_excluir_atividade_devolve_estoque_e_horas(tecnico):
    a = tecnico.post("/api/atividade", {"tipo_atividade": "Teste", "data_atividade": "2026-12-01", "id_projeto": 1,
                                        "id_area": 1, "id_responsavel": 3}).get_json()
    tecnico.post("/api/insumo_usado", {"id_atividade": a["id_atividade"], "id_insumo": 1, "qtde_utilizada": 40})
    tecnico.post("/api/uso_maquina", {"id_atividade": a["id_atividade"], "id_maquina": 1, "id_operador": 3, "horas_uso": 4})
    s, h = saldo(tecnico, 1), tecnico.get("/api/maquina/1").get_json()["horas_utilizacao"]
    assert tecnico.delete(f"/api/atividade/{a['id_atividade']}").status_code == 204
    assert saldo(tecnico, 1) == s + 40
    assert tecnico.get("/api/maquina/1").get_json()["horas_utilizacao"] == h - 4


def test_entrada_de_estoque_com_lote_e_validade(tecnico):
    antes = saldo(tecnico, 5)
    r = tecnico.post("/api/movimentacao", {"id_insumo": 5, "tipo": "Entrada", "quantidade": 30,
                                           "data_movimentacao": "2026-12-01", "lote": "G-2026-12",
                                           "data_validade": "2028-01-01"})
    assert r.status_code == 201 and r.get_json()["id_responsavel"] == 3
    assert saldo(tecnico, 5) == antes + 30
    assert tecnico.put(f"/api/movimentacao/{r.get_json()['id_movimentacao']}", {}).status_code == 405
    assert tecnico.delete(f"/api/movimentacao/{r.get_json()['id_movimentacao']}").status_code == 405


def test_saldo_sempre_igual_as_movimentacoes(tecnico, app):
    tecnico.post("/api/insumo_usado", {"id_atividade": 2, "id_insumo": 3, "qtde_utilizada": 12.5})
    tecnico.post("/api/movimentacao", {"id_insumo": 3, "tipo": "Entrada", "quantidade": 7, "data_movimentacao": "2026-12-01"})
    from app.db import connect
    db = connect(app.config["CFG"])
    bad = db.query("""SELECT i.id_insumo FROM insumo i LEFT JOIN movimentacao_estoque m ON m.id_insumo = i.id_insumo
        GROUP BY i.id_insumo, i.qtde_disponivel
        HAVING ABS(i.qtde_disponivel - COALESCE(SUM(CASE WHEN m.tipo='Entrada' THEN m.quantidade ELSE -m.quantidade END),0)) > 0.001""")
    assert bad == []


# ------------------------------------------------------------------ máquinas
def test_uso_acumula_horas(tecnico):
    h = tecnico.get("/api/maquina/1").get_json()["horas_utilizacao"]
    tecnico.post("/api/uso_maquina", {"id_atividade": 2, "id_maquina": 1, "id_operador": 3, "horas_uso": 2.5})
    assert tecnico.get("/api/maquina/1").get_json()["horas_utilizacao"] == h + 2.5


def test_maquina_em_manutencao_nao_pode_ser_usada(tecnico):
    r = tecnico.post("/api/uso_maquina", {"id_atividade": 7, "id_maquina": 4, "id_operador": 3, "horas_uso": 1})
    assert r.status_code == 409 and "manutenção" in r.get_json()["error"]


def test_manutencao_atualiza_situacao_da_maquina(tecnico):
    m = tecnico.post("/api/manutencao", {"id_maquina": 2, "tipo_manutencao": "Corretiva", "data_manutencao": "2026-12-01",
                                         "situacao": "Em andamento", "id_responsavel": 3}).get_json()
    assert tecnico.get("/api/maquina/2").get_json()["situacao"] == "Em manutenção"
    tecnico.put(f"/api/manutencao/{m['id_manutencao']}", {"situacao": "Concluída", "proxima_manutencao": "2027-06-01"})
    mq = tecnico.get("/api/maquina/2").get_json()
    assert mq["situacao"] == "Operacional" and mq["data_ultima_manutencao"] == "2026-12-01" \
        and mq["proxima_manutencao"] == "2027-06-01"


# ------------------------------------------------------------------ culturas / colheitas
def test_cultura_deve_ser_da_area_da_atividade(tecnico):
    r = tecnico.post("/api/atividade_cultura", {"id_atividade": 2, "id_cultura": 3})   # atividade na área 1, cultura na área 3
    assert r.status_code == 400 and "id_cultura" in r.get_json()["fields"]
    assert tecnico.post("/api/atividade_cultura", {"id_atividade": 13, "id_cultura": 1}).status_code == 409   # já vinculada


def test_colheita_calcula_produtividade_e_exige_vinculo(tecnico):
    r = tecnico.post("/api/colheita", {"data_colheita": "2026-12-01", "qtde_produzida": 100, "unidade_medida": "Pés",
                                       "id_atividade": 8, "id_cultura": 6})
    assert r.status_code == 201 and r.get_json()["produtividade"] == 250.0      # 100 / 0,40 ha
    r = tecnico.post("/api/colheita", {"data_colheita": "2026-12-01", "qtde_produzida": 10, "id_atividade": 8, "id_cultura": 1})
    assert r.status_code == 400


def test_mudar_area_da_atividade_com_culturas_vinculadas(tecnico):
    assert tecnico.put("/api/atividade/2", {"id_area": 2}).status_code == 409


def test_tabela_associativa_chave_composta(pesquisador):
    r = pesquisador.post("/api/participa", {"id_usuario": 8, "id_projeto": 1, "funcao": "Voluntária"})
    assert r.status_code == 201 and r.get_json()["_key"] == "8~1"
    assert pesquisador.post("/api/participa", {"id_usuario": 8, "id_projeto": 1}).status_code == 409   # duplicada
    assert pesquisador.put("/api/participa/8~1", {"funcao": "Bolsista"}).get_json()["funcao"] == "Bolsista"
    assert pesquisador.delete("/api/participa/8~1").status_code == 204


# ------------------------------------------------------------------ painel, relatórios, auditoria
def test_dashboard(admin):
    j = admin.get("/api/dashboard").get_json()
    assert j["cards"]["areas"] == 10 and j["cards"]["maquinas_total"] == 6
    assert isinstance(j["estoque_critico"], list) and j["clima"]


@pytest.mark.parametrize("key", ["consumo_insumos", "estoque", "producao", "manutencao", "atividades", "clima", "solicitacoes",
                                 "clima_atividades", "clima_experimentos", "animais"])
def test_relatorios(admin, key):
    r = admin.get(f"/api/relatorios/{key}")
    assert r.status_code == 200
    j = r.get_json()
    assert j["columns"] and isinstance(j["rows"], list)
    if key != "solicitacoes":
        assert j["rows"]


def test_relatorio_com_periodo(admin):
    todos = admin.get("/api/relatorios/atividades").get_json()["rows"]
    nov = admin.get("/api/relatorios/atividades?de=2026-11-01&ate=2026-11-30").get_json()["rows"]
    assert 0 < len(nov) < len(todos)


def test_auditoria_registra_operacoes(admin):
    admin.post("/api/area", {"nome_identificacao": "Auditada", "tamanho_ha": 1})
    j = admin.get("/api/auditoria?q=area").get_json()
    assert any(i["acao"] == "INSERIR" for i in j["items"])
    assert admin.get("/api/auditoria?q=LOGIN").get_json()["total"] >= 1


def test_frontend_servido(app):
    r = app.test_client().get("/")
    assert r.status_code == 200


# ------------------------------------------------------------------ experimentos, resultados, animais
def test_experimento_area_deve_ser_do_projeto(pesquisador):
    base = {"titulo": "Novo exp", "data_inicio": "2026-12-01", "id_projeto": 1, "id_responsavel": 2}
    assert pesquisador.post("/api/experimento", {**base, "id_area": 5}).status_code == 400   # área 5 não é do projeto 1
    assert pesquisador.post("/api/experimento", {**base, "id_area": 1}).status_code == 201


def test_experimento_datas_e_duplicidade(pesquisador):
    r = pesquisador.post("/api/experimento", {"titulo": "X", "data_inicio": "2026-12-10", "data_fim": "2026-12-01",
                                              "id_projeto": 1, "id_area": 1, "id_responsavel": 2})
    assert r.status_code == 400
    r = pesquisador.post("/api/experimento", {"titulo": "Espaçamento entre linhas da soja", "data_inicio": "2026-12-01",
                                              "id_projeto": 1, "id_area": 1, "id_responsavel": 2})
    assert r.status_code == 409


def test_resultado_regras(pesquisador):
    ok = {"data_registro": "2026-12-01", "tipo": "Medição", "descricao": "Altura", "id_experimento": 1}
    r = pesquisador.post("/api/resultado", ok)
    assert r.status_code == 201 and r.get_json()["id_responsavel"] == 2     # responsável = usuário logado
    assert pesquisador.post("/api/resultado", {**ok, "id_experimento": 5}).status_code == 409      # experimento planejado
    assert pesquisador.post("/api/resultado", {**ok, "data_registro": "2026-09-01"}).status_code == 400  # antes do início


def test_resultado_nao_pode_ser_criado_por_estudante_nem_experimento_com_resultado_excluido(estudante, admin):
    assert estudante.post("/api/resultado", {"data_registro": "2026-12-01", "tipo": "Medição", "descricao": "x",
                                             "id_experimento": 1}).status_code == 403
    assert admin.delete("/api/experimento/2").status_code == 409      # há resultados (histórico preservado)


def test_atividade_com_experimento_consistente(tecnico):
    base = {"tipo_atividade": "Monitoramento", "data_atividade": "2026-11-20", "id_responsavel": 3, "id_projeto": 1, "id_area": 1}
    assert tecnico.post("/api/atividade", {**base, "id_experimento": 1}).status_code == 201
    assert tecnico.post("/api/atividade", {**base, "id_experimento": 4}).status_code == 400            # outro projeto
    assert tecnico.post("/api/atividade", {**base, "id_experimento": 1, "data_atividade": "2026-09-01"}).status_code == 400
    assert tecnico.put("/api/experimento/1", {"id_area": 1}).status_code == 403                          # técnico não edita experimento


def test_animal_e_manejo(tecnico):
    a = tecnico.post("/api/animal", {"identificacao": "BR-0099", "especie": "Bovino", "id_area": 3, "id_experimento": 1})
    assert a.status_code == 201 and a.get_json()["id_projeto"] == 1       # projeto herdado do experimento
    dup = tecnico.post("/api/animal", {"identificacao": "BR-0001", "especie": "Bovino", "id_area": 3})
    assert dup.status_code == 409
    assert tecnico.post("/api/animal", {"identificacao": "F", "especie": "Bovino", "id_area": 3,
                                        "data_nascimento": "2099-01-01"}).status_code == 400
    m = {"data_manejo": "2026-12-01", "tipo": "Pesagem", "id_animal": 1}
    assert tecnico.post("/api/manejo", m).status_code == 400                               # pesagem exige peso
    r = tecnico.post("/api/manejo", {**m, "peso_kg": 440})
    assert r.status_code == 201 and r.get_json()["id_responsavel"] == 3
    assert tecnico.post("/api/manejo", {**m, "peso_kg": 40, "id_animal": 6}).status_code == 409      # animal vendido


def test_clima_associado_a_atividade_e_experimento(admin):
    ativ = admin.get("/api/relatorios/clima_atividades").get_json()["rows"]
    assert ativ and all(r["leituras"] >= 1 for r in ativ)
    exp = admin.get("/api/relatorios/clima_experimentos").get_json()["rows"]
    assert any(r["titulo"].startswith("Microclima") and r["leituras"] >= 1 for r in exp)
