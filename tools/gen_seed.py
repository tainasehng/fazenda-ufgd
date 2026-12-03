#!/usr/bin/env python3
"""Gera database/02_seed.sql (carga de dados de teste, coerente entre tabelas).

Uso:  python tools/gen_seed.py

Por que gerar por script?
  * as senhas são gravadas como hash (nunca em texto puro);
  * os saldos de estoque (insumo.qtde_disponivel) são calculados a partir das
    movimentações (entradas - saídas), garantindo consistência.
Senha de todos os usuários de teste: senha123
"""
import os
from collections import defaultdict
from werkzeug.security import generate_password_hash

OUT = os.path.join(os.path.dirname(__file__), "..", "database", "02_seed.sql")
SENHA = "senha123"
HASH = generate_password_hash(SENHA, method="pbkdf2:sha256:260000")


def q(v):
    """Literal SQL."""
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v) if isinstance(v, float) else str(v)
    return "'" + str(v).replace("'", "''") + "'"


def insert(table, cols, rows):
    out = [f"INSERT INTO {table} ({', '.join(cols)}) VALUES"]
    out.append(",\n".join("(" + ", ".join(q(x) for x in r) + ")" for r in rows) + ";")
    return "\n".join(out) + "\n"


sql = ["SET NAMES utf8mb4;\n"]
sql.append("""-- =========================================================================
-- 02_seed.sql : carga de dados de teste (gerado por tools/gen_seed.py)
-- Todos os usuários possuem a senha  senha123  (gravada como hash).
-- Dados coerentes entre tabelas: culturas pertencem à área da atividade,
-- saldos de estoque = soma das entradas - soma das saídas, etc.
-- =========================================================================
""")

# ---------------------------------------------------------------- usuario
usuarios = [
    (1, "Carlos Mendes", "11122233344", "carlos.mendes@ufgd.edu.br", "67999991111", "FCA", "Coordenador", "carlosm", "Administrador"),
    (2, "Mariana Silva", "55566677788", "mariana.silva@ufgd.edu.br", "67988882222", "FCA", "Professora", "marianas", "Pesquisador"),
    (3, "João Pereira", "99900011122", "joao.pereira@ufgd.edu.br", "67977773333", "FCA", "Técnico Agrícola", "joaop", "Servidor técnico"),
    (4, "Ana Paula Souza", "22233344455", "ana.souza@ufgd.edu.br", "67966664444", "FCA", "Pesquisadora", "anas", "Pesquisador"),
    (5, "Roberto Santos", "33344455566", "roberto.santos@ufgd.edu.br", "67955555555", "FCA", "Técnico de Campo", "robertos", "Servidor técnico"),
    (6, "Fernanda Lima", "44455566677", "fernanda.lima@ufgd.edu.br", "67944446666", "FCA", "Professora", "fernandal", "Pesquisador"),
    (7, "Lucas Oliveira", "55566688899", "lucas.oliveira@ufgd.edu.br", "67933337777", "FCA", "Estudante Pós", "lucaso", "Estudante"),
    (8, "Juliana Costa", "66677799900", "juliana.costa@ufgd.edu.br", "67922228888", "FCA", "Estudante Graduação", "julianac", "Estudante"),
    (9, "Marcos Vinicius", "77788800011", "marcos.vinicius@ufgd.edu.br", "67911119999", "FCA", "Administrador de Redes", "marcosv", "Administrador"),
    (10, "Patrícia Alves", "88899911122", "patricia.alves@ufgd.edu.br", "67900000000", "FCA", "Secretária", "patriciaa", "Servidor técnico"),
]
sql.append("-- 10 usuários\n" + insert(
    "usuario",
    ["id_usuario", "nome_completo", "cpf", "email", "telefone", "unidade_setor", "cargo_funcao", "login", "senha", "perfil_acesso", "status"],
    [(u[0], u[1], u[2], u[3], u[4], u[5], u[6], u[7], HASH, u[8], "Ativo") for u in usuarios]))

# ---------------------------------------------------------------- estacao
estacoes = [
    (1, "EMA-01 Sede", "Sede da Fazenda", -22.223100, -54.812000, "2024-03-10", "Ativa"),
    (2, "EMA-02 Gleba Norte", "Setor Norte", -22.219800, -54.808500, "2024-03-10", "Ativa"),
    (3, "EMA-03 Estufas", "Setor Protegido", -22.226400, -54.815300, "2025-06-20", "Ativa"),
]
sql.append("-- 3 estações meteorológicas\n" + insert(
    "estacao_meteorologica",
    ["id_estacao", "identificacao", "localizacao", "latitude", "longitude", "data_instalacao", "status"], estacoes))

# ------------------------------------------------------------------- area
EST_AREA = {1: 2, 2: 1, 3: 2, 4: 1, 5: 1, 6: 1, 7: 3, 8: 3, 9: 2, 10: 1}  # estação de referência de cada área
areas = [
    (1, "Gleba A1", "Setor Norte", 5.50, "Produção", "Latossolo Vermelho", "Em uso", "Soja na safra anterior"),
    (2, "Gleba B2", "Setor Sul", 2.00, "Pesquisa", "Nitossolo", "Em uso", "Milho safrinha"),
    (3, "Gleba C3", "Setor Leste", 10.20, "Produção", "Latossolo Roxo", "Em uso", "Pastagem degradada recuperada"),
    (4, "Gleba D4", "Setor Oeste", 4.10, "Pesquisa", "Argissolo", "Em uso", "Feijão"),
    (5, "Pomar 01", "Setor Fruticultura", 1.50, "Produção", "Latossolo Vermelho", "Em uso", "Citros"),
    (6, "Horta Didática", "Setor Didático", 0.80, "Ensino", "Organossolo", "Em uso", "Hortaliças diversas"),
    (7, "Estufa 01", "Setor Protegido", 0.20, "Pesquisa", "Substrato Arenoso", "Em uso", "Tomate em cultivo protegido"),
    (8, "Estufa 02", "Setor Protegido", 0.20, "Pesquisa", "Substrato Orgânico", "Em uso", "Mudas florestais"),
    (9, "Gleba E5", "Setor Norte", 7.50, "Reserva Técnica", "Latossolo", "Em uso", "Pousio na safra anterior"),
    (10, "Gleba F6", "Setor Sul", 3.30, "Produção", "Nitossolo", "Em uso", "Sorgo forrageiro"),
]
sql.append("-- 10 áreas (Gleba E5 passou a 'Em uso': há cultura plantada nela)\n" + insert(
    "area",
    ["id_area", "nome_identificacao", "localizacao", "tamanho_ha", "tipo_area", "caracteristicas_solo", "situacao_uso", "historico_uso", "id_estacao"],
    [a + (EST_AREA[a[0]],) for a in areas]))

# ---------------------------------------------------------------- projeto
projetos = [
    (1, "Otimização da Soja", "Estudo sobre espaçamento", "Pesquisa", "Aumentar produtividade", "FCA", "Embrapa", "CNPq", "2026-08-01", "2027-02-28", "Em andamento", "Acompanhamento semanal", 2),
    (2, "Manejo de Solo", "Análise de cobertura", "Ensino", "Treinar alunos", "FCA", "Nenhuma", "UFGD", "2026-09-01", "2026-12-15", "Em andamento", "Aulas práticas às terças", 1),
    (3, "Melhoria do Milho", "Cruzamento genético", "Pesquisa", "Resistência a pragas", "FCA", "FUNDECT", "FINEP", "2026-02-10", "2027-01-10", "Em andamento", "Testes de campo", 4),
    (4, "Fruticultura Sustentável", "Adubação orgânica em citros", "Extensão", "Capacitar produtores locais", "FCA", "AGRAER", "Governo Estadual", "2026-03-01", "2026-11-30", "Em andamento", "Visitas mensais", 6),
    (5, "Horticultura Urbana", "Produção limpa em estufa", "Ensino", "Práticas de horticultura", "FCA", "Nenhuma", "UFGD", "2026-04-01", "2026-12-20", "Em andamento", "Excelente engajamento", 2),
    (6, "Fixação Biológica de Nitrogênio", "Uso de bactérias promotoras", "Pesquisa", "Reduzir ureia sintética", "FCA", "Embrapa Soja", "CNPq", "2026-05-15", "2027-05-15", "Em andamento", "Parceria internacional", 4),
    (7, "Agrofloresta Educativa", "Sistema agroflorestal didático", "Extensão", "Recuperar áreas degradadas", "FCA", "Prefeitura de Dourados", "MEC", "2026-06-01", "2028-06-01", "Em andamento", "Plantio de mudas nativas", 1),
    (8, "Monitoramento Climático", "Correlação microclima e safra", "Pesquisa", "Avaliar impacto térmico", "FCA", "INMET", "CAPES", "2026-01-15", "2027-01-15", "Em andamento", "Uso de estações automáticas", 6),
    (9, "Controle Biológico de Pragas", "Uso de parasitoides na cultura", "Pesquisa", "Reduzir defensivos químicos", "FCA", "Fundação MS", "FINEP", "2026-07-01", "2027-07-01", "Em andamento", "Monitoramento diário", 2),
    (10, "Qualidade de Sementes", "Vigor e germinação de cultivares", "Ensino", "Análise laboratorial e campo", "FCA", "MAPA", "UFGD", "2026-08-10", "2026-12-20", "Em andamento", "Aulas práticas", 4),
]
sql.append("-- 10 projetos\n" + insert(
    "projeto",
    ["id_projeto", "titulo", "descricao", "tipo_projeto", "objetivos", "unidade_academica", "instituicao_parceira", "fonte_financiamento", "data_inicio", "data_termino", "situacao", "observacoes", "id_coordenador"],
    projetos))

participa = [
    (2, 1, "Coordenadora"), (3, 1, "Técnico de campo"), (7, 1, "Bolsista"),
    (1, 2, "Coordenador"), (8, 2, "Estudante"), (5, 2, "Apoio de campo"),
    (4, 3, "Coordenadora"), (5, 3, "Técnico de campo"), (7, 3, "Bolsista"),
    (6, 4, "Coordenadora"), (3, 4, "Técnico"),
    (2, 5, "Coordenadora"), (8, 5, "Estudante"),
    (4, 6, "Coordenadora"), (7, 6, "Pós-graduando"),
    (1, 7, "Coordenador"), (8, 7, "Estudante"),
    (6, 8, "Coordenadora"), (9, 8, "Suporte de TI"),
    (2, 9, "Coordenadora"), (3, 9, "Técnico"),
    (4, 10, "Coordenadora"), (5, 10, "Técnico"),
]
sql.append("-- participação de usuários em projetos (N:M)\n" + insert(
    "participa", ["id_usuario", "id_projeto", "funcao"], participa))

pua = [(1, 1), (1, 3), (2, 2), (2, 4), (3, 2), (3, 9), (4, 5), (5, 6), (5, 7), (6, 1), (6, 4),
       (7, 8), (8, 1), (8, 10), (9, 2), (9, 3), (10, 1), (10, 3)]
sql.append("-- áreas utilizadas por projeto (N:M)\n" + insert(
    "projeto_utiliza_area", ["id_projeto", "id_area"], pua))

# ---------------------------------------------------------------- cultura
culturas = [
    (1, "Soja", "BRS 1001", "2026/2027", "Plantio direto", 5.50, "2026-10-15", "2027-02-15", "Plantio direto", 1),
    (2, "Milho", "AG 8088", "2026/2027", "Plantio direto", 2.00, "2026-09-10", "2027-01-20", "Teste de híbrido", 2),
    (3, "Soja", "TMG 7062", "2026/2027", "Plantio direto", 10.20, "2026-10-20", "2027-02-25", "Área comercial", 3),
    (4, "Feijão", "Pérola", "2026/2027", "Convencional", 4.10, "2026-09-15", "2026-12-20", "Safra das águas", 4),
    (5, "Laranja", "Valência", "2026", "Pomar perene", 1.50, "2024-01-10", "2026-11-15", "Pomar adulto", 5),
    (6, "Alface", "Crespa Americana", "2026", "Canteiro", 0.40, "2026-09-01", "2026-10-15", "Horta didática", 6),
    (7, "Tomate", "Saladete", "2026", "Cultivo protegido", 0.20, "2026-08-20", "2026-12-10", "Cultivo protegido", 7),
    (8, "Eucalipto", "Urophylla", "2025", "Viveiro de mudas", 0.20, "2025-02-10", "2030-02-10", "Mudas florestais", 8),
    (9, "Sorgo", "BRS 332", "2026/2027", "Plantio direto", 3.30, "2026-09-25", "2027-01-30", "Forragem animal", 10),
    (10, "Milho", "Pioneer 30F53", "2026/2027", "Plantio direto", 3.00, "2026-09-12", "2027-01-22", "Milho safrinha", 9),
]
# (observacao fica depois; reordenar colunas)
sql.append("-- 10 culturas (ciclos de cultivo)\n" + insert(
    "cultura",
    ["id_cultura", "nome_cultura", "variedade", "safra", "sistema_plantio", "area_cultivada", "data_plantio", "previsao_colheita", "observacoes", "id_area"],
    culturas))

# ------------------------------------------------------------- experimentos
# (id, titulo, objetivo, hipotese, delineamento, repeticoes, inicio, fim, situacao, obs, projeto, area, responsavel)
experimentos = [
    (1, "Espaçamento entre linhas da soja", "Avaliar o efeito do espaçamento na produtividade", "Menor espaçamento aumenta a produtividade", "Blocos casualizados", 4, "2026-10-01", None, "Em andamento", "Parcelas de 20 m²", 1, 1, 2),
    (2, "Resistência do milho a lagartas", "Comparar híbridos sob pressão de pragas", "O híbrido AG 8088 tem menor dano foliar", "Blocos casualizados", 3, "2026-09-01", "2026-11-30", "Concluído", "Avaliação semanal de dano", 3, 2, 4),
    (3, "Adubação orgânica em citros", "Medir resposta do pomar ao composto orgânico", "Composto orgânico melhora o vigor das plantas", "Inteiramente casualizado", 5, "2026-11-01", None, "Em andamento", "Início após análise de solo", 4, 5, 6),
    (4, "Microclima em cultivo protegido", "Correlacionar temperatura da estufa e produtividade do tomate", "Temperaturas acima de 33 °C reduzem a produção", "Inteiramente casualizado", 4, "2026-10-15", None, "Em andamento", "Usa a estação EMA-03", 5, 7, 2),
    (5, "Fixação biológica no feijão", "Testar bactérias promotoras na redução de ureia", "A inoculação substitui parte da adubação nitrogenada", "Blocos casualizados", 4, "2027-02-01", None, "Planejado", "Aguardando próxima safra", 6, 4, 4),
]
sql.append("-- 5 experimentos (área pertence às áreas do projeto)\n" + insert(
    "experimento",
    ["id_experimento", "titulo", "objetivo", "hipotese", "delineamento", "repeticoes", "data_inicio", "data_fim", "situacao", "observacoes", "id_projeto", "id_area", "id_responsavel"],
    experimentos))
# atividade -> experimento (mesmo projeto e mesma área do experimento, dentro do período)
ATIV_EXP = {1: 1, 2: 1, 13: 1, 14: 2, 4: 2, 6: 3, 5: 4, 10: 4}

resultados = [
    ("2026-11-15", "Medição", "Estande de plantas", 280000.0, "plantas/ha", "Contagem de estande aos 30 dias", None, 1, 2),
    ("2026-11-25", "Observação", "Dano foliar", None, None, "Dano médio baixo no híbrido AG 8088", None, 2, 4),
    ("2026-11-30", "Análise estatística", "Dano foliar médio", 12.5, "%", "ANOVA indica diferença entre híbridos (p<0,05)", None, 2, 4),
    ("2026-11-30", "Relatório", None, None, None, "Relatório final do experimento de resistência a lagartas", "Relatório técnico FCA/UFGD 2026-11", 2, 4),
    ("2026-11-20", "Medição", "Altura de plantas", 1.85, "m", "Altura média das plantas de tomate", None, 4, 2),
    ("2026-11-28", "Medição", "Produção por planta", 1.2, "kg", "Primeira colheita parcial", None, 4, 2),
]
sql.append("-- 6 resultados científicos\n" + insert(
    "resultado_cientifico",
    ["data_registro", "tipo", "variavel", "valor", "unidade", "descricao", "referencia", "id_experimento", "id_responsavel"],
    resultados))

# ------------------------------------------------------------- atividades
# (id, tipo, data, horario, descricao, resp, projeto, area, [culturas])
atividades = [
    (1, "Plantio", "2026-10-15", "07:00:00", "Plantio direto da soja BRS 1001", 5, 1, 1, [1]),
    (2, "Adubação de Cobertura", "2026-10-20", "08:00:00", "Aplicação de ureia na soja", 3, 1, 1, [1]),
    (3, "Adubação de Base", "2026-10-21", "09:30:00", "Aplicação de cloreto de potássio na Gleba C3", 5, 1, 3, [3]),
    (4, "Pulverização de Defensivos", "2026-10-22", "07:15:00", "Controle de lagarta no milho", 3, 3, 2, [2]),
    (5, "Irrigação Controlada", "2026-10-23", "14:00:00", "Irrigação por gotejamento na estufa", 3, 5, 7, [7]),
    (6, "Adubação Orgânica", "2026-11-05", "08:30:00", "Composto orgânico nos citros", 5, 4, 5, [5]),
    (7, "Pulverização de Defensivos", "2026-11-10", "07:30:00", "Fungicida preventivo no feijão", 3, 6, 4, [4]),
    (8, "Colheita", "2026-10-15", "06:30:00", "Colheita das alfaces da horta didática", 3, 5, 6, [6]),
    (9, "Colheita", "2026-11-20", "06:00:00", "Colheita de laranja Valência", 5, 4, 5, [5]),
    (10, "Colheita", "2026-11-28", "08:00:00", "Primeira colheita parcial do tomate", 3, 5, 7, [7]),
    (11, "Roçada", "2026-11-12", "07:00:00", "Roçada das entrelinhas do milho safrinha", 5, 3, 9, [10]),
    (12, "Plantio", "2026-09-25", "07:30:00", "Plantio do sorgo forrageiro", 3, 8, 10, [9]),
    (13, "Dessecação", "2026-10-10", "06:30:00", "Dessecação pré-plantio com glifosato", 3, 1, 1, [1]),
    (14, "Plantio", "2026-09-10", "07:00:00", "Plantio do milho híbrido AG 8088", 5, 3, 2, [2]),
]
sql.append("-- 14 atividades agrícolas\n" + insert(
    "atividade_agricola",
    ["id_atividade", "tipo_atividade", "data_atividade", "horario", "descricao", "id_responsavel", "id_projeto", "id_area", "id_experimento"],
    [a[:8] + (ATIV_EXP.get(a[0]),) for a in atividades]))
ac = [(a[0], c) for a in atividades for c in a[8]]
sql.append("-- culturas envolvidas em cada atividade (N:M)\n" + insert(
    "atividade_cultura", ["id_atividade", "id_cultura"], ac))

# --------------------------------------------------------------- colheita
colheitas = [
    # id, data, qtde, unidade, qualidade, destinacao, obs, atividade, cultura, area_cultivada
    (1, "2026-10-15", 1500.00, "Pés", "Boa", "Consumo e ensino", "Colheita total da horta", 8, 6, 0.40),
    (2, "2026-11-20", 120.00, "Caixas", "Boa", "Restaurante universitário", None, 9, 5, 1.50),
    (3, "2026-11-28", 50.00, "Kg", "Excelente", "Consumo e ensino", "Colheita parcial", 10, 7, 0.20),
]
sql.append("-- 3 colheitas (produtividade = quantidade / área cultivada)\n" + insert(
    "colheita",
    ["id_colheita", "data_colheita", "qtde_produzida", "unidade_medida", "qualidade", "produtividade", "destinacao", "observacoes", "id_atividade", "id_cultura"],
    [(c[0], c[1], c[2], c[3], c[4], round(c[2] / c[9], 2), c[5], c[6], c[7], c[8]) for c in colheitas]))

# ---------------------------------------------------------------- insumos
# (id, nome, cat, unid, saldo_final, minimo, entrada, validade, fornecedor, local, resp)
insumos = [
    (1, "Ureia Agrícola", "Fertilizante", "kg", 500.00, 100.00, "2026-08-15", "2028-08-15", "AgroMS", "Galpão Principal", 3),
    (2, "Semente BRS 1001", "Semente", "Saco 40kg", 50.00, 10.00, "2026-09-20", "2027-06-01", "Embrapa", "Câmara Fria", 3),
    (3, "Cloreto de Potássio", "Fertilizante", "kg", 300.00, 50.00, "2026-08-20", "2028-08-20", "FertilizaMS", "Galpão Principal", 5),
    (4, "Superfosfato Simples", "Fertilizante", "kg", 400.00, 80.00, "2026-08-22", "2028-08-22", "NutriSolo", "Galpão Principal", 5),
    (5, "Glifosato 480", "Defensivo", "Litros", 120.00, 20.00, "2026-09-01", "2027-09-01", "AgroQuímica", "Depósito de Defensivos", 3),
    (6, "Inseticida Imidacloprido", "Defensivo", "Litros", 45.00, 10.00, "2026-09-05", "2027-09-05", "Bayer", "Depósito de Defensivos", 3),
    (7, "Semente de Milho AG 8088", "Semente", "Saco 20kg", 40.00, 10.00, "2026-09-10", "2027-01-15", "Agroeste", "Câmara Fria", 5),
    (8, "Adubo Orgânico Composto", "Fertilizante", "Toneladas", 15.00, 3.00, "2026-09-12", "2027-12-31", "Compostagem Local", "Pátio de Insumos", 5),
    (9, "Fungicida Azoxistrobina", "Defensivo", "Litros", 30.00, 5.00, "2026-09-15", "2027-10-01", "Syngenta", "Depósito de Defensivos", 3),
    (10, "EPI Completo (Luvas/Máscaras)", "Segurança", "Kit", 4.00, 5.00, "2026-09-18", "2030-01-01", "Segurança Total", "Almoxarifado", 5),
]
# consumo registrado em insumo_usado: (id, atividade, insumo, qtde, prevista, aplicada)
usados = [
    (1, 1, 2, 8.00, "2026-10-15", "2026-10-15"),
    (2, 2, 1, 50.00, "2026-10-20", "2026-10-20"),
    (3, 3, 3, 300.00, "2026-10-21", "2026-10-21"),
    (4, 4, 6, 8.00, "2026-10-22", "2026-10-22"),
    (5, 6, 8, 2.00, "2026-11-05", "2026-11-05"),
    (6, 7, 9, 6.00, "2026-11-10", "2026-11-10"),
    (7, 13, 5, 12.00, "2026-10-10", "2026-10-10"),
    (8, 14, 7, 3.00, "2026-09-10", "2026-09-10"),
]
saida_por_insumo = defaultdict(float)
for u in usados:
    saida_por_insumo[u[2]] += u[3]
ativ_resp = {a[0]: a[5] for a in atividades}

sql.append("-- 10 insumos (saldo = entradas - saídas; ver movimentacao_estoque)\n" + insert(
    "insumo",
    ["id_insumo", "nome", "categoria", "unidade_medida", "qtde_disponivel", "estoque_minimo", "data_entrada", "data_validade", "fornecedor", "local_armazenamento", "id_responsavel"],
    [(i[0], i[1], i[2], i[3], i[4], i[5], i[6], i[7], i[8], i[9], i[10]) for i in insumos]))

sql.append("-- consumo de insumos por atividade (N:M com PK própria)\n" + insert(
    "insumo_usado",
    ["id_insumo_usado", "id_atividade", "id_insumo", "qtde_utilizada", "data_prevista", "data_aplicacao"], usados))

movs = []  # (insumo, tipo, qtde, data, lote, validade, obs, resp, insumo_usado)
for i in insumos:
    entrada_total = round(i[4] + saida_por_insumo[i[0]], 2)
    if i[0] == 1:  # ureia: dois lotes com validades diferentes
        lote2 = 150.00
        movs.append((1, "Entrada", round(entrada_total - lote2, 2), "2026-08-15", "U-2026-08", "2028-08-15", "Compra inicial", i[10], None))
        movs.append((1, "Entrada", lote2, "2026-11-02", "U-2026-11", "2028-11-20", "Reposição - lote com validade distinta", i[10], None))
    else:
        movs.append((i[0], "Entrada", entrada_total, i[6], f"L-{i[0]:03d}-2026", i[7], "Compra inicial", i[10], None))
for u in usados:
    movs.append((u[2], "Saída", u[3], u[5], None, None, f"Uso na atividade {u[1]}", ativ_resp[u[1]], u[0]))
movs.sort(key=lambda m: (m[3], m[0]))
sql.append("-- movimentações de estoque (entradas por lote e saídas vinculadas ao uso)\n" + insert(
    "movimentacao_estoque",
    ["id_insumo", "tipo", "quantidade", "data_movimentacao", "lote", "data_validade", "observacoes", "id_responsavel", "id_insumo_usado"],
    movs))

# ---------------------------------------------------------------- maquinas
# (id, atividade, maquina, operador, prevista, inicio, fim, horas, obs)
usos = [
    (1, 1, 2, 5, "2026-10-15", "2026-10-15", "2026-10-15", 6.00, "Acoplada ao trator"),
    (2, 1, 1, 5, "2026-10-15", "2026-10-15", "2026-10-15", 6.00, None),
    (3, 2, 1, 3, "2026-10-20", "2026-10-20", "2026-10-20", 3.00, None),
    (4, 3, 1, 5, "2026-10-21", "2026-10-21", "2026-10-21", 5.00, None),
    (5, 4, 3, 3, "2026-10-22", "2026-10-22", "2026-10-22", 2.50, None),
    (6, 6, 1, 5, "2026-11-05", "2026-11-05", "2026-11-05", 2.00, None),
    (7, 7, 3, 5, "2026-11-10", "2026-11-10", "2026-11-10", 3.00, None),
    (8, 11, 6, 5, "2026-11-12", "2026-11-12", "2026-11-12", 4.00, None),
    (9, 13, 3, 3, "2026-10-10", "2026-10-10", "2026-10-10", 2.00, None),
]
horas_seed = defaultdict(float)
for u in usos:
    horas_seed[u[2]] += u[7]

maquinas = [
    (1, "Trator John Deere 5078E", "Trator", "John Deere", "5078E", "PAT-0001", 2019, "Bom", "Galpão de Máquinas", 1850.50, "2026-09-05", "2027-03-05", "Revisão das 1800h realizada em set/2026", "Operacional", 3),
    (2, "Plantadeira Jumil Exacta Air", "Implemento", "Jumil", "Exacta Air", "PAT-0002", 2020, "Bom", "Galpão de Máquinas", 640.00, "2026-07-15", "2027-07-15", "Troca de discos de corte em jul/2026", "Operacional", 5),
    (3, "Pulverizador Jacto Uniport 3030", "Pulverizador", "Jacto", "Uniport 3030", "PAT-0003", 2021, "Regular", "Galpão de Máquinas", 420.50, "2026-08-10", "2026-12-10", "Calibração de bicos em ago/2026", "Operacional", 3),
    (4, "Colheitadeira New Holland TC5090", "Colheitadeira", "New Holland", "TC5090", "PAT-0004", 2015, "Regular", "Galpão de Máquinas", 3100.00, "2025-12-01", "2026-12-15", "Em reparo do sistema hidráulico", "Em manutenção", 5),
    (5, "Caminhonete Toyota Hilux", "Veículo", "Toyota", "Hilux SRV", "PAT-0005", 2022, "Bom", "Garagem", 2100.00, "2026-06-20", "2026-12-20", "Troca de óleo em jun/2026", "Operacional", 5),
    (6, "Roçadeira Tatu", "Implemento", "Tatu", "Triton", "PAT-0006", 2018, "Regular", "Galpão de Máquinas", 760.00, "2026-10-30", None, "Afiação e troca de lâminas em out/2026", "Operacional", 5),
]
sql.append("-- 6 máquinas e implementos\n" + insert(
    "maquina",
    ["id_maquina", "nome", "tipo", "marca", "modelo", "numero_patrimonio", "ano_aquisicao", "estado_conservacao", "localizacao", "horas_utilizacao", "data_ultima_manutencao", "proxima_manutencao", "historico_manutencao", "situacao", "id_responsavel"],
    [(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], round(m[9] + horas_seed[m[0]], 2), m[10], m[11], m[12], m[13], m[14]) for m in maquinas]))

sql.append("-- uso de máquinas nas atividades\n" + insert(
    "uso_maquina",
    ["id_uso_maquina", "id_atividade", "id_maquina", "id_operador", "data_prevista", "data_inicio", "data_fim", "horas_uso", "observacoes"], usos))

manut = [
    (1, "Preventiva", "2026-09-05", "Revisão das 1800 horas", "Troca de óleo e filtros", "Óleo 15W40; filtros de óleo e ar", 1250.00, "AgroTrator MS", "2027-03-05", "Concluída", 1, 3),
    (2, "Preventiva", "2026-08-10", "Revisão periódica", "Calibração de bicos e limpeza do sistema", "Bicos de pulverização", 380.00, "Jacto Assistência", "2026-12-10", "Concluída", 3, 5),
    (3, "Corretiva", "2026-11-25", "Falha no sistema hidráulico da plataforma", "Diagnóstico e troca de mangueiras em andamento", "Mangueiras hidráulicas", 2400.00, "Mecânica Dourados", "2026-12-15", "Em andamento", 4, 5),
    (4, "Preventiva", "2026-07-15", "Revisão pré-safra da plantadeira", "Troca dos discos de corte", "Discos de corte", 900.00, "Jumil Peças", "2027-07-15", "Concluída", 2, 3),
    (5, "Preventiva", "2026-12-10", "Revisão pré-safra do pulverizador", None, None, 0.00, "Jacto Assistência", None, "Agendada", 3, 3),
    (6, "Corretiva", "2026-10-30", "Corte irregular da roçadeira", "Afiação e troca das lâminas", "Lâminas", 150.00, "Casa do Agricultor", None, "Concluída", 6, 5),
    (7, "Preventiva", "2026-06-20", "Troca de óleo e filtros", "Troca de óleo do motor e filtros", "Óleo 5W30; filtros", 520.00, "Toyota Dourados", "2026-12-20", "Concluída", 5, 5),
]
sql.append("-- 7 manutenções\n" + insert(
    "manutencao",
    ["id_manutencao", "tipo_manutencao", "data_manutencao", "descricao_problema", "servico_realizado", "pecas_utilizadas", "custo", "fornecedor", "proxima_manutencao", "situacao", "id_maquina", "id_responsavel"],
    manut))

# -------------------------------------------------------------- solicitações
solic = [
    (1, "2026-10-01", "Preparo de solo", "Gradagem da área para plantio de soja", "Alta", "2026-10-10", "2026-10-10", "Concluída", None, 2, 3, 1, 1, 1),
    (2, "2026-10-18", "Pulverização", "Aplicação de inseticida no milho", "Alta", "2026-10-22", "2026-10-22", "Concluída", None, 4, 3, 2, 3, 3),
    (3, "2026-11-20", "Colheita mecanizada", "Colheita do feijão (safra das águas)", "Alta", "2026-12-18", None, "Aprovada", "Atenção: colheitadeira em manutenção", 4, 5, 4, 6, 4),
    (4, "2026-11-22", "Irrigação", "Revisão do sistema de gotejamento da estufa", "Média", "2026-12-02", None, "Em análise", None, 8, None, 7, 5, None),
    (5, "2026-11-25", "Transporte", "Transporte de mudas para a agrofloresta", "Baixa", "2026-12-05", None, "Aberta", None, 7, None, 8, 7, 5),
    (6, "2026-11-10", "Análise de solo", "Coleta de amostras para análise química", "Média", "2026-11-15", "2026-11-15", "Concluída", None, 6, 5, 10, 8, None),
]
sql.append("-- 6 solicitações de serviço\n" + insert(
    "solicitacao_servico",
    ["id_solicitacao", "data_solicitacao", "tipo_servico", "descricao", "prioridade", "data_prevista", "data_execucao", "situacao", "observacoes", "id_solicitante", "id_responsavel", "id_area", "id_projeto", "id_maquina"],
    solic))

# ------------------------------------------------------------ meteorologia
meteo = [
    # data, hora, temp, umid, precip, vento, dir, rad, pressao, evap, estacao
    ("2026-11-24", "12:00:00", 31.2, 55.0, 0.0, 3.4, "NE", 842.0, 957.8, 6.1, 1),
    ("2026-11-25", "12:00:00", 33.5, 48.0, 0.0, 2.9, "N", 880.0, 956.9, 7.0, 1),
    ("2026-11-26", "12:00:00", 29.8, 66.0, 12.4, 4.8, "SE", 530.0, 958.6, 3.2, 1),
    ("2026-11-27", "12:00:00", 27.4, 78.0, 21.0, 5.6, "S", 320.0, 960.2, 2.1, 1),
    ("2026-11-28", "12:00:00", 28.9, 70.0, 0.4, 3.1, "L", 690.0, 959.5, 4.4, 1),
    ("2026-11-29", "12:00:00", 30.6, 60.0, 0.0, 2.7, "NE", 810.0, 958.1, 5.8, 1),
    ("2026-11-26", "12:00:00", 29.5, 68.0, 14.2, 5.0, "SE", 510.0, 958.4, 3.0, 2),
    ("2026-11-27", "12:00:00", 27.1, 80.0, 23.6, 5.9, "S", 300.0, 960.0, 2.0, 2),
    ("2026-11-28", "12:00:00", 28.5, 72.0, 0.2, 3.3, "L", 670.0, 959.3, 4.2, 2),
    ("2026-11-27", "12:00:00", 31.8, 82.0, 0.0, 0.8, "S", 150.0, 960.1, 1.2, 3),
    ("2026-11-28", "12:00:00", 33.4, 75.0, 0.0, 0.9, "L", 310.0, 959.4, 1.9, 3),
    ("2026-11-29", "12:00:00", 34.1, 70.0, 0.0, 1.0, "NE", 340.0, 958.0, 2.2, 3),
    ("2026-11-29", "06:00:00", 22.4, 86.0, 0.0, 1.2, "N", 40.0, 957.6, 0.8, 1),
    ("2026-11-29", "18:00:00", 29.7, 62.0, 0.0, 2.2, "NE", 120.0, 957.9, 1.6, 1),
    # leituras nas datas de atividades e experimentos (associação clima x atividade/experimento)
    ("2026-09-10", "12:00:00", 30.1, 58.0, 0.0, 3.0, "NE", 800.0, 958.0, 5.5, 1),
    ("2026-09-25", "12:00:00", 31.0, 52.0, 0.0, 3.2, "N", 830.0, 957.5, 6.0, 1),
    ("2026-10-10", "12:00:00", 32.4, 50.0, 0.0, 2.8, "N", 850.0, 957.0, 6.5, 2),
    ("2026-10-15", "12:00:00", 31.5, 55.0, 2.0, 3.1, "NE", 760.0, 957.9, 5.2, 2),
    ("2026-10-20", "12:00:00", 30.2, 62.0, 8.5, 4.0, "SE", 600.0, 958.8, 4.0, 2),
    ("2026-10-21", "12:00:00", 29.0, 70.0, 10.2, 4.5, "S", 480.0, 959.2, 3.1, 2),
    ("2026-10-22", "12:00:00", 30.8, 60.0, 0.0, 3.3, "NE", 790.0, 958.1, 5.0, 1),
    ("2026-10-23", "12:00:00", 33.0, 64.0, 0.0, 0.9, "L", 300.0, 958.5, 2.0, 3),
    ("2026-11-05", "12:00:00", 29.4, 68.0, 5.0, 3.7, "SE", 640.0, 958.9, 3.8, 1),
    ("2026-11-10", "12:00:00", 31.9, 54.0, 0.0, 2.6, "N", 860.0, 957.4, 6.3, 1),
    ("2026-11-12", "12:00:00", 30.5, 57.0, 0.0, 3.0, "NE", 820.0, 957.8, 5.7, 2),
    ("2026-11-20", "12:00:00", 32.2, 49.0, 0.0, 2.5, "N", 870.0, 956.8, 6.8, 1),
]
sql.append("-- 26 leituras meteorológicas\n" + insert(
    "dado_meteorologico",
    ["data_medicao", "horario", "temperatura", "umidade_relativa", "precipitacao", "vel_vento", "direcao_vento", "radiacao_solar", "pressao_atmosferica", "evaporacao", "id_estacao"],
    meteo))

solo = [
    # coleta, temp, prof, umid, ph, mo, textura, obs, area, estacao
    ("2026-11-15", 24.5, 20.0, 31.0, 5.8, 3.2, "Argilosa", "Amostra pré-cobertura", 1, 2),
    ("2026-11-15", 25.1, 20.0, 29.5, 5.6, 2.9, "Argilosa", None, 3, 2),
    ("2026-11-15", 23.8, 20.0, 34.2, 6.1, 3.8, "Argilo-arenosa", None, 2, 1),
    ("2026-11-15", 24.0, 20.0, 27.0, 5.4, 2.4, "Média", None, 4, 1),
    ("2026-11-15", 26.3, 10.0, 41.5, 6.4, 5.1, "Orgânica", "Horta didática", 6, None),
    ("2026-11-15", 25.2, 20.0, 30.2, 5.9, 3.0, "Argilosa", "Gleba F6", 10, 1),
]
sql.append("-- 6 coletas de dados de solo (vinculadas à área)\n" + insert(
    "dado_solo",
    ["data_coleta", "temperatura_solo", "profundidade_medicao", "umidade_solo", "ph", "materia_organica", "textura", "observacoes", "id_area", "id_estacao"],
    solo))

animais = [
    (1, "BR-0001", "Bovino", "Nelore", "Fêmea", "2024-03-10", "Nascido na fazenda", "Ativo", None, 3, None, None),
    (2, "BR-0002", "Bovino", "Nelore", "Macho", "2024-05-22", "Nascido na fazenda", "Ativo", None, 3, None, None),
    (3, "BR-0003", "Bovino", "Angus", "Fêmea", "2023-11-02", "Aquisição", "Ativo", "Matriz", 3, None, None),
    (4, "OV-0001", "Ovino", "Santa Inês", "Fêmea", "2025-01-15", "Nascido na fazenda", "Ativo", None, 10, None, None),
    (5, "OV-0002", "Ovino", "Santa Inês", "Macho", "2025-02-03", "Nascido na fazenda", "Ativo", None, 10, None, None),
    (6, "OV-0003", "Ovino", "Dorper", "Macho", "2024-09-12", "Aquisição", "Vendido", "Vendido em 10/2026", 10, None, None),
]
sql.append("-- 6 animais (lotados em áreas de pastagem/forragem)\n" + insert(
    "animal",
    ["id_animal", "identificacao", "especie", "raca", "sexo", "data_nascimento", "origem", "situacao", "observacoes", "id_area", "id_projeto", "id_experimento"],
    animais))
manejos = [
    ("2026-10-01", "Pesagem", 412.0, "Pesagem inicial", 1, 3),
    ("2026-11-01", "Pesagem", 431.5, "Pesagem mensal", 1, 3),
    ("2026-10-01", "Pesagem", 388.0, "Pesagem inicial", 2, 3),
    ("2026-11-01", "Pesagem", 409.0, "Pesagem mensal", 2, 3),
    ("2026-10-10", "Vacinação", None, "Vacina contra febre aftosa", 1, 3),
    ("2026-10-10", "Vacinação", None, "Vacina contra febre aftosa", 3, 3),
    ("2026-11-05", "Tratamento", None, "Vermifugação", 4, 5),
    ("2026-11-05", "Tratamento", None, "Vermifugação", 5, 5),
    ("2026-11-20", "Pesagem", 41.5, "Pesagem", 4, 5),
    ("2026-11-20", "Pesagem", 47.0, "Pesagem", 5, 5),
]
sql.append("-- 10 registros de manejo\n" + insert(
    "manejo_animal",
    ["data_manejo", "tipo", "peso_kg", "descricao", "id_animal", "id_responsavel"], manejos))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(sql))
print("gerado:", os.path.abspath(OUT))
