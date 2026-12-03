"""Registro de entidades: descreve tabelas, campos, relacionamentos e permissões.

A API genérica (crud.py) e a interface (frontend) são geradas a partir deste
registro, o que garante coerência entre o modelo lógico, a API e as telas.
"""

ADMIN = "Administrador"
PESQ = "Pesquisador"
TEC = "Servidor técnico"
EST = "Estudante"
TODOS = [ADMIN, PESQ, TEC, EST]


def col(name, label, type="text", required=False, **kw):
    d = {"name": name, "label": label, "type": type, "required": required}
    d.update(kw)
    return d


def fk(name, label, ref, required=True, **kw):
    return col(name, label, "fk", required, ref=ref, **kw)


def sel(name, label, options, required=True, **kw):
    return col(name, label, "select", required, options=options, **kw)


# ---------------------------------------------------------------------------
# Listas de valores
# ---------------------------------------------------------------------------
PERFIS = [ADMIN, PESQ, TEC, EST]
SIT_AREA = ["Em uso", "Descanso", "Disponível", "Interditada"]
TIPO_PROJ = ["Ensino", "Pesquisa", "Extensão"]
SIT_PROJ = ["Planejado", "Em andamento", "Concluído", "Suspenso", "Cancelado"]
SIT_MAQ = ["Operacional", "Em manutenção", "Inativa"]
TIPO_MANUT = ["Preventiva", "Corretiva"]
SIT_MANUT = ["Agendada", "Em andamento", "Concluída", "Cancelada"]
PRIORIDADE = ["Baixa", "Média", "Alta", "Urgente"]
SIT_SOL = ["Aberta", "Em análise", "Aprovada", "Em execução", "Concluída", "Cancelada"]
STATUS_EST = ["Ativa", "Inativa", "Em manutenção"]
SIT_EXP = ["Planejado", "Em andamento", "Concluído", "Cancelado"]
TIPO_RESULT = ["Medição", "Análise estatística", "Observação", "Publicação", "Relatório"]
SIT_ANIMAL = ["Ativo", "Vendido", "Óbito", "Transferido"]
TIPO_MANEJO = ["Pesagem", "Vacinação", "Tratamento", "Alimentação", "Observação"]

ENTITIES = {}


def entity(key, table, label, plural, pk, columns, **kw):
    e = {
        "key": key, "table": table, "label": label, "plural": plural, "pk": pk,
        "columns": columns, "search": [], "order": None, "label_tpl": None,
        "read": TODOS, "write": [ADMIN], "ops": ["list", "get", "create", "update", "delete"],
        "children": [], "date_col": None, "nav": None, "detail": False,
    }
    e.update(kw)
    ENTITIES[key] = e
    return e


ID = lambda name: col(name, "ID", "int", readonly=True, list=True)

# ---------------------------------------------------------------------------
# Usuários
# ---------------------------------------------------------------------------
entity("usuario", "usuario", "Usuário", "Usuários", ["id_usuario"], [
    ID("id_usuario"),
    col("nome_completo", "Nome completo", required=True, maxlength=255, list=True),
    col("cpf", "CPF", required=True, maxlength=14, list=True, pattern="cpf"),
    col("email", "E-mail", required=True, maxlength=100, list=True, pattern="email"),
    col("telefone", "Telefone", maxlength=20),
    col("unidade_setor", "Unidade/Setor", maxlength=100),
    col("cargo_funcao", "Cargo/Função", maxlength=100, list=True),
    col("login", "Login", required=True, maxlength=50, list=True),
    col("senha", "Senha", "password", required=True, maxlength=255,
        help="Ao editar, deixe em branco para manter a senha atual."),
    sel("perfil_acesso", "Perfil de acesso", PERFIS, list=True, default="Estudante"),
    sel("status", "Status", ["Ativo", "Inativo"], list=True, default="Ativo"),
], search=["nome_completo", "email", "login", "cpf"], order=("nome_completo", "asc"),
    label_tpl="{nome_completo}", read=[ADMIN], write=[ADMIN], nav=("Cadastros", 10))

# ---------------------------------------------------------------------------
# Áreas
# ---------------------------------------------------------------------------
entity("area", "area", "Área", "Áreas", ["id_area"], [
    ID("id_area"),
    col("nome_identificacao", "Nome/Identificação", required=True, maxlength=100, list=True),
    col("localizacao", "Localização", maxlength=100, list=True),
    col("tamanho_ha", "Tamanho (ha)", "decimal", required=True, list=True, min=0.01),
    col("tipo_area", "Tipo de área", maxlength=100, list=True),
    col("caracteristicas_solo", "Características do solo", "textarea"),
    sel("situacao_uso", "Situação de uso", SIT_AREA, list=True, default="Em uso"),
    col("historico_uso", "Histórico de uso", "textarea"),
    fk("id_estacao", "Estação de referência", "estacao", required=False,
       help="Estação cujas leituras são associadas às atividades e experimentos desta área."),
], search=["nome_identificacao", "localizacao", "tipo_area"], order=("nome_identificacao", "asc"),
    label_tpl="{nome_identificacao}", write=[ADMIN, TEC], nav=("Cadastros", 20), detail=True,
    children=[
        {"entity": "cultura", "fk": "id_area", "title": "Culturas na área"},
        {"entity": "dado_solo", "fk": "id_area", "title": "Dados de solo"},
        {"entity": "experimento", "fk": "id_area", "title": "Experimentos na área"},
        {"entity": "animal", "fk": "id_area", "title": "Animais na área"},
        {"entity": "projeto_area", "fk": "id_area", "title": "Projetos que utilizam a área"},
    ])

# ---------------------------------------------------------------------------
# Estações meteorológicas
# ---------------------------------------------------------------------------
entity("estacao", "estacao_meteorologica", "Estação meteorológica", "Estações meteorológicas", ["id_estacao"], [
    ID("id_estacao"),
    col("identificacao", "Identificação", required=True, maxlength=100, list=True),
    col("localizacao", "Localização", maxlength=100, list=True),
    col("latitude", "Latitude", "decimal", min=-90, max=90, step=0.000001),
    col("longitude", "Longitude", "decimal", min=-180, max=180, step=0.000001),
    col("data_instalacao", "Data de instalação", "date", list=True),
    sel("status", "Status", STATUS_EST, list=True, default="Ativa"),
], search=["identificacao", "localizacao"], order=("identificacao", "asc"),
    label_tpl="{identificacao}", write=[ADMIN, TEC], nav=("Monitoramento", 30), detail=True,
    children=[{"entity": "dado_meteo", "fk": "id_estacao", "title": "Leituras meteorológicas"}])

# ---------------------------------------------------------------------------
# Projetos
# ---------------------------------------------------------------------------
entity("projeto", "projeto", "Projeto", "Projetos", ["id_projeto"], [
    ID("id_projeto"),
    col("titulo", "Título", required=True, maxlength=255, list=True),
    sel("tipo_projeto", "Tipo", TIPO_PROJ, list=True),
    sel("situacao", "Situação", SIT_PROJ, list=True, default="Planejado"),
    fk("id_coordenador", "Coordenador", "usuario", list=True),
    col("data_inicio", "Data de início", "date", required=True, list=True),
    col("data_termino", "Data de término", "date", list=True),
    col("unidade_academica", "Unidade acadêmica", maxlength=100),
    col("instituicao_parceira", "Instituição parceira", maxlength=100),
    col("fonte_financiamento", "Fonte de financiamento", maxlength=100),
    col("descricao", "Descrição", "textarea"),
    col("objetivos", "Objetivos", "textarea"),
    col("observacoes", "Observações", "textarea"),
], search=["titulo", "descricao", "instituicao_parceira"], order=("data_inicio", "desc"),
    label_tpl="{titulo}", write=[ADMIN, PESQ], nav=("Cadastros", 15), detail=True, date_col="data_inicio",
    children=[
        {"entity": "participa", "fk": "id_projeto", "title": "Participantes"},
        {"entity": "projeto_area", "fk": "id_projeto", "title": "Áreas utilizadas"},
        {"entity": "experimento", "fk": "id_projeto", "title": "Experimentos"},
        {"entity": "atividade", "fk": "id_projeto", "title": "Atividades do projeto"},
        {"entity": "solicitacao", "fk": "id_projeto", "title": "Solicitações de serviço"},
    ])

entity("participa", "participa", "Participante", "Participantes", ["id_usuario", "id_projeto"], [
    fk("id_usuario", "Usuário", "usuario", list=True),
    fk("id_projeto", "Projeto", "projeto", list=True),
    col("funcao", "Função no projeto", maxlength=100, list=True),
], order=("id_projeto", "asc"), write=[ADMIN, PESQ])

entity("projeto_area", "projeto_utiliza_area", "Área do projeto", "Áreas do projeto", ["id_projeto", "id_area"], [
    fk("id_projeto", "Projeto", "projeto", list=True),
    fk("id_area", "Área", "area", list=True),
], order=("id_projeto", "asc"), write=[ADMIN, PESQ])

# ---------------------------------------------------------------------------
# Culturas, atividades, colheitas
# ---------------------------------------------------------------------------
entity("cultura", "cultura", "Cultura", "Culturas", ["id_cultura"], [
    ID("id_cultura"),
    col("nome_cultura", "Cultura", required=True, maxlength=100, list=True),
    col("variedade", "Variedade", maxlength=100, list=True),
    col("safra", "Safra/Ciclo", maxlength=20, list=True),
    fk("id_area", "Área", "area", list=True),
    col("area_cultivada", "Área cultivada (ha)", "decimal", required=True, list=True, min=0.01),
    col("sistema_plantio", "Sistema de plantio", maxlength=100),
    col("data_plantio", "Data de plantio", "date", list=True),
    col("previsao_colheita", "Previsão de colheita", "date", list=True),
    col("observacoes", "Observações", "textarea"),
], search=["nome_cultura", "variedade", "safra"], order=("data_plantio", "desc"),
    label_tpl="{nome_cultura} {variedade} ({safra})", write=[ADMIN, PESQ, TEC],
    nav=("Operação agrícola", 10), detail=True, date_col="data_plantio",
    children=[
        {"entity": "colheita", "fk": "id_cultura", "title": "Colheitas"},
        {"entity": "atividade_cultura", "fk": "id_cultura", "title": "Atividades que envolveram a cultura"},
    ])

entity("atividade", "atividade_agricola", "Atividade agrícola", "Atividades agrícolas", ["id_atividade"], [
    ID("id_atividade"),
    col("tipo_atividade", "Tipo de atividade", required=True, maxlength=100, list=True),
    col("data_atividade", "Data", "date", required=True, list=True),
    col("horario", "Horário", "time", list=True),
    fk("id_projeto", "Projeto", "projeto", list=True),
    fk("id_area", "Área", "area", list=True),
    fk("id_responsavel", "Responsável", "usuario", list=True),
    fk("id_experimento", "Experimento (opcional)", "experimento", required=False,
       help="Deve ser do mesmo projeto e da mesma área, e a data deve estar no período do experimento."),
    col("descricao", "Descrição", "textarea"),
    col("observacoes", "Observações", "textarea"),
], search=["tipo_atividade", "descricao"], order=("data_atividade", "desc"),
    label_tpl="#{id_atividade} {tipo_atividade} - {data_atividade}", write=[ADMIN, PESQ, TEC],
    nav=("Operação agrícola", 20), detail=True, date_col="data_atividade",
    children=[
        {"entity": "atividade_cultura", "fk": "id_atividade", "title": "Culturas envolvidas"},
        {"entity": "insumo_usado", "fk": "id_atividade", "title": "Insumos utilizados"},
        {"entity": "uso_maquina", "fk": "id_atividade", "title": "Máquinas utilizadas"},
        {"entity": "colheita", "fk": "id_atividade", "title": "Colheitas geradas"},
    ])

entity("atividade_cultura", "atividade_cultura", "Cultura da atividade", "Culturas da atividade",
       ["id_atividade", "id_cultura"], [
    fk("id_atividade", "Atividade", "atividade", list=True),
    fk("id_cultura", "Cultura", "cultura", list=True),
], order=("id_atividade", "desc"), write=[ADMIN, PESQ, TEC])

entity("colheita", "colheita", "Colheita", "Colheitas", ["id_colheita"], [
    ID("id_colheita"),
    col("data_colheita", "Data da colheita", "date", required=True, list=True),
    fk("id_cultura", "Cultura", "cultura", list=True),
    fk("id_atividade", "Atividade", "atividade", list=True),
    col("qtde_produzida", "Quantidade produzida", "decimal", required=True, list=True, min=0),
    col("unidade_medida", "Unidade", maxlength=50, list=True),
    col("produtividade", "Produtividade (por ha)", "decimal", readonly=True, list=True,
        help="Calculada automaticamente: quantidade ÷ área cultivada."),
    col("qualidade", "Qualidade", maxlength=100, list=True),
    col("destinacao", "Destinação", maxlength=100),
    col("observacoes", "Observações", "textarea"),
], search=["qualidade", "destinacao"], order=("data_colheita", "desc"),
    label_tpl="Colheita #{id_colheita} - {data_colheita}", write=[ADMIN, PESQ, TEC],
    nav=("Operação agrícola", 30), date_col="data_colheita")

# ---------------------------------------------------------------------------
# Insumos e estoque
# ---------------------------------------------------------------------------
entity("insumo", "insumo", "Insumo", "Insumos", ["id_insumo"], [
    ID("id_insumo"),
    col("nome", "Nome", required=True, maxlength=100, list=True),
    col("categoria", "Categoria", maxlength=100, list=True),
    col("unidade_medida", "Unidade", required=True, maxlength=50, list=True),
    col("qtde_disponivel", "Saldo em estoque", "decimal", list=True, min=0, default=0,
        help="Atualizado automaticamente pelas movimentações e usos."),
    col("estoque_minimo", "Estoque mínimo", "decimal", list=True, min=0, default=0),
    col("data_entrada", "Data de entrada", "date"),
    col("data_validade", "Validade", "date", list=True),
    col("fornecedor", "Fornecedor", maxlength=100),
    col("local_armazenamento", "Local de armazenamento", maxlength=100, list=True),
    fk("id_responsavel", "Responsável", "usuario"),
], search=["nome", "categoria", "fornecedor"], order=("nome", "asc"),
    label_tpl="{nome} ({unidade_medida})", write=[ADMIN, TEC], nav=("Estoque", 10), detail=True,
    children=[
        {"entity": "movimentacao", "fk": "id_insumo", "title": "Movimentações de estoque"},
        {"entity": "insumo_usado", "fk": "id_insumo", "title": "Usos em atividades"},
    ])

entity("insumo_usado", "insumo_usado", "Insumo utilizado", "Insumos utilizados", ["id_insumo_usado"], [
    ID("id_insumo_usado"),
    fk("id_atividade", "Atividade", "atividade", list=True),
    fk("id_insumo", "Insumo", "insumo", list=True),
    col("qtde_utilizada", "Quantidade utilizada", "decimal", required=True, list=True, min=0.01),
    col("data_prevista", "Data prevista", "date", list=True),
    col("data_aplicacao", "Data de aplicação", "date", list=True),
], order=("id_insumo_usado", "desc"), write=[ADMIN, PESQ, TEC], date_col="data_aplicacao")

entity("movimentacao", "movimentacao_estoque", "Movimentação de estoque", "Movimentações de estoque",
       ["id_movimentacao"], [
    ID("id_movimentacao"),
    col("data_movimentacao", "Data", "date", required=True, list=True),
    fk("id_insumo", "Insumo", "insumo", list=True),
    sel("tipo", "Tipo", ["Entrada", "Saída"], list=True),
    col("quantidade", "Quantidade", "decimal", required=True, list=True, min=0.01),
    col("lote", "Lote", maxlength=50, list=True),
    col("data_validade", "Validade do lote", "date", list=True),
    col("observacoes", "Observações", "textarea"),
    fk("id_responsavel", "Responsável", "usuario", required=False, readonly=True, list=True, auto="user"),
    fk("id_insumo_usado", "Uso vinculado", "insumo_usado", required=False, readonly=True),
], order=("id_movimentacao", "desc"), write=[ADMIN, TEC], ops=["list", "get", "create"],
    nav=("Estoque", 20), date_col="data_movimentacao", search=["lote", "observacoes"],
    label_tpl="Movimentação #{id_movimentacao}",
    note="O histórico é imutável: para corrigir um lançamento, registre uma nova movimentação.")

# ---------------------------------------------------------------------------
# Máquinas
# ---------------------------------------------------------------------------
entity("maquina", "maquina", "Máquina/Equipamento", "Máquinas e equipamentos", ["id_maquina"], [
    ID("id_maquina"),
    col("nome", "Nome", required=True, maxlength=100, list=True),
    col("tipo", "Tipo", maxlength=100, list=True),
    col("marca", "Marca", maxlength=100),
    col("modelo", "Modelo", maxlength=100),
    col("numero_patrimonio", "Nº de patrimônio", required=True, maxlength=100, list=True),
    col("ano_aquisicao", "Ano de aquisição", "int", min=1950, max=2100),
    col("estado_conservacao", "Estado de conservação", maxlength=100, list=True),
    col("localizacao", "Localização", maxlength=100),
    col("horas_utilizacao", "Horas de utilização", "decimal", list=True, min=0, default=0,
        help="Acumulada automaticamente pelos registros de uso."),
    col("data_ultima_manutencao", "Última manutenção", "date", list=True),
    col("proxima_manutencao", "Próxima manutenção", "date", list=True),
    col("historico_manutencao", "Histórico (resumo)", "textarea"),
    sel("situacao", "Situação", SIT_MAQ, list=True, default="Operacional"),
    fk("id_responsavel", "Responsável", "usuario"),
], search=["nome", "tipo", "marca", "modelo", "numero_patrimonio"], order=("nome", "asc"),
    label_tpl="{nome}", write=[ADMIN, TEC], nav=("Máquinas", 10), detail=True,
    children=[
        {"entity": "manutencao", "fk": "id_maquina", "title": "Manutenções"},
        {"entity": "uso_maquina", "fk": "id_maquina", "title": "Usos em atividades"},
    ])

entity("uso_maquina", "uso_maquina", "Uso de máquina", "Usos de máquinas", ["id_uso_maquina"], [
    ID("id_uso_maquina"),
    fk("id_atividade", "Atividade", "atividade", list=True),
    fk("id_maquina", "Máquina", "maquina", list=True),
    fk("id_operador", "Operador", "usuario", list=True),
    col("data_prevista", "Data prevista", "date"),
    col("data_inicio", "Data de início", "date", list=True),
    col("data_fim", "Data de fim", "date"),
    col("horas_uso", "Horas de uso", "decimal", required=True, list=True, min=0, default=0),
    col("observacoes", "Observações", "textarea"),
], order=("id_uso_maquina", "desc"), write=[ADMIN, PESQ, TEC], date_col="data_inicio")

entity("manutencao", "manutencao", "Manutenção", "Manutenções", ["id_manutencao"], [
    ID("id_manutencao"),
    fk("id_maquina", "Máquina", "maquina", list=True),
    sel("tipo_manutencao", "Tipo", TIPO_MANUT, list=True),
    col("data_manutencao", "Data", "date", required=True, list=True),
    sel("situacao", "Situação", SIT_MANUT, list=True, default="Agendada"),
    col("custo", "Custo (R$)", "decimal", list=True, min=0, default=0),
    col("fornecedor", "Fornecedor", maxlength=100),
    col("proxima_manutencao", "Próxima manutenção", "date"),
    col("descricao_problema", "Descrição do problema", "textarea"),
    col("servico_realizado", "Serviço realizado", "textarea"),
    col("pecas_utilizadas", "Peças utilizadas", "textarea"),
    fk("id_responsavel", "Responsável", "usuario"),
], search=["descricao_problema", "servico_realizado", "fornecedor"], order=("data_manutencao", "desc"),
    label_tpl="Manutenção #{id_manutencao} - {tipo_manutencao}", write=[ADMIN, TEC],
    nav=("Máquinas", 20), date_col="data_manutencao")

# ---------------------------------------------------------------------------
# Solicitações de serviço
# ---------------------------------------------------------------------------
entity("solicitacao", "solicitacao_servico", "Solicitação de serviço", "Solicitações de serviço",
       ["id_solicitacao"], [
    ID("id_solicitacao"),
    col("data_solicitacao", "Data da solicitação", "date", required=True, list=True),
    col("tipo_servico", "Tipo de serviço", required=True, maxlength=100, list=True),
    sel("prioridade", "Prioridade", PRIORIDADE, list=True, default="Média"),
    sel("situacao", "Situação", SIT_SOL, list=True, default="Aberta"),
    fk("id_solicitante", "Solicitante", "usuario", list=True),
    fk("id_responsavel", "Responsável", "usuario", required=False),
    fk("id_area", "Área", "area", list=True),
    fk("id_projeto", "Projeto", "projeto", required=False),
    fk("id_maquina", "Máquina", "maquina", required=False),
    col("data_prevista", "Data prevista", "date", list=True),
    col("data_execucao", "Data de execução", "date"),
    col("descricao", "Descrição", "textarea"),
    col("observacoes", "Observações", "textarea"),
], search=["tipo_servico", "descricao"], order=("data_solicitacao", "desc"),
    label_tpl="#{id_solicitacao} {tipo_servico}", write=TODOS, nav=("Operação agrícola", 40),
    date_col="data_solicitacao")

# ---------------------------------------------------------------------------
# Experimentos e resultados científicos
# ---------------------------------------------------------------------------
entity("experimento", "experimento", "Experimento", "Experimentos", ["id_experimento"], [
    ID("id_experimento"),
    col("titulo", "Título", required=True, maxlength=255, list=True),
    fk("id_projeto", "Projeto", "projeto", list=True),
    fk("id_area", "Área", "area", list=True),
    fk("id_responsavel", "Responsável", "usuario", list=True),
    sel("situacao", "Situação", SIT_EXP, list=True, default="Planejado"),
    col("data_inicio", "Início", "date", required=True, list=True),
    col("data_fim", "Fim", "date", list=True),
    col("delineamento", "Delineamento", maxlength=100),
    col("repeticoes", "Repetições", "int", min=1),
    col("objetivo", "Objetivo", "textarea"),
    col("hipotese", "Hipótese", "textarea"),
    col("observacoes", "Observações", "textarea"),
], search=["titulo", "objetivo", "hipotese"], order=("data_inicio", "desc"),
    label_tpl="{titulo}", write=[ADMIN, PESQ], nav=("Pesquisa", 10), detail=True, date_col="data_inicio",
    children=[
        {"entity": "resultado", "fk": "id_experimento", "title": "Resultados científicos"},
        {"entity": "atividade", "fk": "id_experimento", "title": "Atividades do experimento"},
        {"entity": "animal", "fk": "id_experimento", "title": "Animais no experimento"},
    ])

entity("resultado", "resultado_cientifico", "Resultado científico", "Resultados científicos", ["id_resultado"], [
    ID("id_resultado"),
    fk("id_experimento", "Experimento", "experimento", list=True),
    col("data_registro", "Data", "date", required=True, list=True),
    sel("tipo", "Tipo", TIPO_RESULT, list=True),
    col("variavel", "Variável", maxlength=100, list=True),
    col("valor", "Valor", "decimal", list=True),
    col("unidade", "Unidade", maxlength=30, list=True),
    col("descricao", "Descrição", "textarea", required=True),
    col("referencia", "Referência/publicação", maxlength=255),
    fk("id_responsavel", "Responsável", "usuario", required=False, readonly=True, list=True, auto="user"),
], search=["variavel", "descricao", "referencia"], order=("data_registro", "desc"),
    label_tpl="Resultado #{id_resultado} - {data_registro}", write=[ADMIN, PESQ], nav=("Pesquisa", 20),
    date_col="data_registro")

# ---------------------------------------------------------------------------
# Animais e manejo
# ---------------------------------------------------------------------------
entity("animal", "animal", "Animal", "Animais", ["id_animal"], [
    ID("id_animal"),
    col("identificacao", "Identificação (brinco)", required=True, maxlength=30, list=True),
    col("especie", "Espécie", required=True, maxlength=50, list=True),
    col("raca", "Raça", maxlength=50, list=True),
    sel("sexo", "Sexo", ["Macho", "Fêmea"], required=False, list=True),
    col("data_nascimento", "Nascimento", "date", list=True),
    sel("situacao", "Situação", SIT_ANIMAL, list=True, default="Ativo"),
    fk("id_area", "Área", "area", list=True),
    fk("id_projeto", "Projeto (opcional)", "projeto", required=False),
    fk("id_experimento", "Experimento (opcional)", "experimento", required=False),
    col("origem", "Origem", maxlength=100),
    col("observacoes", "Observações", "textarea"),
], search=["identificacao", "especie", "raca"], order=("identificacao", "asc"),
    label_tpl="{identificacao} ({especie})", write=[ADMIN, TEC, PESQ], nav=("Pesquisa", 30), detail=True,
    children=[{"entity": "manejo", "fk": "id_animal", "title": "Manejo (pesagens, vacinas, tratamentos)"}])

entity("manejo", "manejo_animal", "Manejo de animal", "Manejos de animais", ["id_manejo"], [
    ID("id_manejo"),
    fk("id_animal", "Animal", "animal", list=True),
    col("data_manejo", "Data", "date", required=True, list=True),
    sel("tipo", "Tipo", TIPO_MANEJO, list=True),
    col("peso_kg", "Peso (kg)", "decimal", list=True, min=0.01, help="Obrigatório para pesagem."),
    col("descricao", "Descrição", "textarea"),
    fk("id_responsavel", "Responsável", "usuario", required=False, readonly=True, list=True, auto="user"),
], search=["descricao"], order=("data_manejo", "desc"), label_tpl="Manejo #{id_manejo} - {data_manejo}",
    write=[ADMIN, TEC, PESQ], nav=("Pesquisa", 40), date_col="data_manejo")

# ---------------------------------------------------------------------------
# Monitoramento
# ---------------------------------------------------------------------------
entity("dado_meteo", "dado_meteorologico", "Leitura meteorológica", "Dados meteorológicos",
       ["id_dado_meteo"], [
    ID("id_dado_meteo"),
    fk("id_estacao", "Estação", "estacao", list=True),
    col("data_medicao", "Data", "date", required=True, list=True),
    col("horario", "Horário", "time", list=True),
    col("temperatura", "Temperatura (°C)", "decimal", list=True),
    col("umidade_relativa", "Umidade relativa (%)", "decimal", list=True, min=0, max=100),
    col("precipitacao", "Precipitação (mm)", "decimal", list=True, min=0),
    col("vel_vento", "Vel. do vento (m/s)", "decimal", min=0),
    col("direcao_vento", "Direção do vento", maxlength=50),
    col("radiacao_solar", "Radiação solar (W/m²)", "decimal"),
    col("pressao_atmosferica", "Pressão (hPa)", "decimal"),
    col("evaporacao", "Evaporação (mm)", "decimal"),
], order=("data_medicao", "desc"), write=[ADMIN, TEC, PESQ], nav=("Monitoramento", 10),
    date_col="data_medicao", label_tpl="Leitura #{id_dado_meteo}")

entity("dado_solo", "dado_solo", "Dado de solo", "Dados de solo", ["id_dado_solo"], [
    ID("id_dado_solo"),
    fk("id_area", "Área", "area", list=True),
    col("data_coleta", "Data da coleta", "date", required=True, list=True),
    col("ph", "pH", "decimal", list=True, min=0, max=14),
    col("materia_organica", "Matéria orgânica (%)", "decimal", list=True, min=0),
    col("umidade_solo", "Umidade do solo (%)", "decimal", list=True, min=0, max=100),
    col("temperatura_solo", "Temperatura do solo (°C)", "decimal"),
    col("profundidade_medicao", "Profundidade (cm)", "decimal", min=0),
    col("textura", "Textura", maxlength=50, list=True),
    fk("id_estacao", "Estação (opcional)", "estacao", required=False),
    col("observacoes", "Observações", "textarea"),
], order=("data_coleta", "desc"), write=[ADMIN, TEC, PESQ], nav=("Monitoramento", 20),
    date_col="data_coleta", label_tpl="Coleta #{id_dado_solo}")

entity("auditoria", "auditoria", "Registro de auditoria", "Auditoria", ["id_auditoria"], [
    ID("id_auditoria"),
    col("data_hora", "Data/hora", "text", list=True),
    fk("id_usuario", "Usuário", "usuario", required=False, list=True),
    col("acao", "Ação", list=True),
    col("tabela", "Tabela", list=True),
    col("id_registro", "Registro", list=True),
    col("detalhes", "Detalhes", "textarea"),
], order=("id_auditoria", "desc"), read=[ADMIN], write=[], ops=["list", "get"],
    nav=("Administração", 20), search=["acao", "tabela", "detalhes"])


def col_by_name(ent, name):
    for c in ent["columns"]:
        if c["name"] == name:
            return c
    return None


def public_meta(user_role):
    """Metadados enviados ao frontend (somente entidades legíveis pelo perfil)."""
    out = {}
    for key, e in ENTITIES.items():
        if user_role not in e["read"]:
            continue
        out[key] = {
            "key": key, "label": e["label"], "plural": e["plural"], "pk": e["pk"],
            "columns": e["columns"], "order": e["order"], "ops": e["ops"],
            "can_write": user_role in e["write"], "nav": e["nav"], "detail": e["detail"],
            "date_col": e["date_col"], "searchable": bool(e["search"]),
            "children": [c for c in e["children"] if user_role in ENTITIES[c["entity"]]["read"]],
            "note": e.get("note"),
        }
    return out
