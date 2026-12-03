SET NAMES utf8mb4;
-- =========================================================================
-- SISTEMA DE GESTÃO DE DADOS DA FAZENDA EXPERIMENTAL DA UFGD (FAECA)
-- Projeto de Banco de Dados - N2
-- 01_schema.sql : criação das tabelas, restrições de integridade, índices e views
--
-- SGBD alvo: MySQL 8.0.16+ (CHECK só é imposto a partir desta versão)
--            Compatível com MariaDB 10.2+ e TiDB (MySQL-compatível).
--
-- Execução:
--   mysql -u root -p -e "CREATE DATABASE fazenda_ufgd CHARACTER SET utf8mb4"
--   mysql -u root -p fazenda_ufgd < database/01_schema.sql
--   mysql -u root -p fazenda_ufgd < database/02_seed.sql
--
-- Correções em relação ao script da N1 (anotações do professor):
--   * Todas as 24 tabelas do modelo lógico foram criadas (a N1 criava 7), incluindo experimento,
--     resultado_cientifico, animal e manejo_animal (itens que o professor apontou como ausentes).
--   * ENVOLVE_CULTURA (M:N) agora é a tabela atividade_cultura.
--   * insumo_usado e uso_maquina ganharam PK própria (permitem vários registros
--     por atividade/recurso) e datas previstas.
--   * dado_solo vinculado à AREA (e opcionalmente à estação), conforme o DER.
--   * Vínculo solicitação x máquina criado (solicitacao_servico.id_maquina).
--   * Atributos omitidos incluídos: cultura.sistema_plantio,
--     estacao_meteorologica.data_instalacao (+ status).
--   * Redundâncias removidas: atividade_agricola.qtde_insumo (o consumo está em
--     insumo_usado) e dados de colheita dentro de cultura (estão em colheita).
--   * movimentacao_estoque: histórico de entradas/saídas, com lote e validade.
--   * Restrições: NOT NULL, UNIQUE, CHECK, DEFAULT e regras de ON DELETE.
--   * auditoria: registro das operações relevantes (RNF07).
-- =========================================================================

-- -------------------------------------------------------------------------
-- 1. USUARIOS E ESTRUTURA FÍSICA
-- -------------------------------------------------------------------------

CREATE TABLE usuario (
  id_usuario     INT PRIMARY KEY AUTO_INCREMENT,
  nome_completo  VARCHAR(255) NOT NULL,
  cpf            VARCHAR(14)  NOT NULL,
  email          VARCHAR(100) NOT NULL,
  telefone       VARCHAR(20),
  unidade_setor  VARCHAR(100),
  cargo_funcao   VARCHAR(100),
  login          VARCHAR(50)  NOT NULL,
  senha          VARCHAR(255) NOT NULL,            -- hash (nunca texto puro)
  perfil_acesso  VARCHAR(50)  NOT NULL DEFAULT 'Estudante',
  status         VARCHAR(20)  NOT NULL DEFAULT 'Ativo',
  CONSTRAINT uq_usuario_cpf   UNIQUE (cpf),
  CONSTRAINT uq_usuario_email UNIQUE (email),
  CONSTRAINT uq_usuario_login UNIQUE (login),
  CONSTRAINT ck_usuario_perfil CHECK (perfil_acesso IN ('Administrador','Pesquisador','Servidor técnico','Estudante')),
  CONSTRAINT ck_usuario_status CHECK (status IN ('Ativo','Inativo'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Estação de referência (usada para associar dados meteorológicos a áreas, atividades e experimentos)
CREATE TABLE estacao_meteorologica (
  id_estacao       INT PRIMARY KEY AUTO_INCREMENT,
  identificacao    VARCHAR(100) NOT NULL,
  localizacao      VARCHAR(100),
  latitude         DECIMAL(9,6),
  longitude        DECIMAL(9,6),
  data_instalacao  DATE,
  status           VARCHAR(20) NOT NULL DEFAULT 'Ativa',
  CONSTRAINT uq_estacao_identificacao UNIQUE (identificacao),
  CONSTRAINT ck_estacao_status CHECK (status IN ('Ativa','Inativa','Em manutenção')),
  CONSTRAINT ck_estacao_lat CHECK (latitude IS NULL OR (latitude BETWEEN -90 AND 90)),
  CONSTRAINT ck_estacao_lon CHECK (longitude IS NULL OR (longitude BETWEEN -180 AND 180))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE area (
  id_area              INT PRIMARY KEY AUTO_INCREMENT,
  nome_identificacao   VARCHAR(100)  NOT NULL,
  localizacao          VARCHAR(100),
  tamanho_ha           DECIMAL(10,2) NOT NULL,
  tipo_area            VARCHAR(100),
  caracteristicas_solo TEXT,
  situacao_uso         VARCHAR(50)   NOT NULL DEFAULT 'Em uso',
  historico_uso        TEXT,
  id_estacao           INT,
  CONSTRAINT uq_area_nome UNIQUE (nome_identificacao),
  CONSTRAINT ck_area_tamanho CHECK (tamanho_ha > 0),
  CONSTRAINT ck_area_situacao CHECK (situacao_uso IN ('Em uso','Descanso','Disponível','Interditada')),
  CONSTRAINT fk_area_estacao FOREIGN KEY (id_estacao) REFERENCES estacao_meteorologica (id_estacao)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 2. PROJETOS
-- -------------------------------------------------------------------------

CREATE TABLE projeto (
  id_projeto           INT PRIMARY KEY AUTO_INCREMENT,
  titulo               VARCHAR(255) NOT NULL,
  descricao            TEXT,
  tipo_projeto         VARCHAR(100) NOT NULL,
  objetivos            TEXT,
  unidade_academica    VARCHAR(100),
  instituicao_parceira VARCHAR(100),
  fonte_financiamento  VARCHAR(100),
  data_inicio          DATE NOT NULL,
  data_termino         DATE,
  situacao             VARCHAR(50) NOT NULL DEFAULT 'Planejado',
  observacoes          TEXT,
  id_coordenador       INT NOT NULL,
  CONSTRAINT ck_projeto_tipo CHECK (tipo_projeto IN ('Ensino','Pesquisa','Extensão')),
  CONSTRAINT ck_projeto_situacao CHECK (situacao IN ('Planejado','Em andamento','Concluído','Suspenso','Cancelado')),
  CONSTRAINT ck_projeto_datas CHECK (data_termino IS NULL OR data_termino >= data_inicio),
  CONSTRAINT fk_projeto_coordenador FOREIGN KEY (id_coordenador) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- N:M Usuario x Projeto
CREATE TABLE participa (
  id_usuario INT NOT NULL,
  id_projeto INT NOT NULL,
  funcao     VARCHAR(100),
  PRIMARY KEY (id_usuario, id_projeto),
  CONSTRAINT fk_participa_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_participa_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- N:M Projeto x Area
CREATE TABLE projeto_utiliza_area (
  id_projeto INT NOT NULL,
  id_area    INT NOT NULL,
  PRIMARY KEY (id_projeto, id_area),
  CONSTRAINT fk_pua_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_pua_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 2B. EXPERIMENTOS E RESULTADOS CIENTÍFICOS (requisito apontado na N1)
-- -------------------------------------------------------------------------

CREATE TABLE experimento (
  id_experimento INT PRIMARY KEY AUTO_INCREMENT,
  titulo         VARCHAR(255) NOT NULL,
  objetivo       TEXT,
  hipotese       TEXT,
  delineamento   VARCHAR(100),
  repeticoes     INT,
  data_inicio    DATE NOT NULL,
  data_fim       DATE,
  situacao       VARCHAR(20) NOT NULL DEFAULT 'Planejado',
  observacoes    TEXT,
  id_projeto     INT NOT NULL,
  id_area        INT NOT NULL,
  id_responsavel INT NOT NULL,
  CONSTRAINT uq_experimento_projeto_titulo UNIQUE (id_projeto, titulo),
  CONSTRAINT ck_experimento_datas CHECK (data_fim IS NULL OR data_fim >= data_inicio),
  CONSTRAINT ck_experimento_repeticoes CHECK (repeticoes IS NULL OR repeticoes > 0),
  CONSTRAINT ck_experimento_situacao CHECK (situacao IN ('Planejado','Em andamento','Concluído','Cancelado')),
  CONSTRAINT fk_experimento_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_experimento_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_experimento_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE resultado_cientifico (
  id_resultado   INT PRIMARY KEY AUTO_INCREMENT,
  data_registro  DATE NOT NULL,
  tipo           VARCHAR(30) NOT NULL,
  variavel       VARCHAR(100),
  valor          DECIMAL(14,4),
  unidade        VARCHAR(30),
  descricao      TEXT NOT NULL,
  referencia     VARCHAR(255),
  id_experimento INT NOT NULL,
  id_responsavel INT NOT NULL,
  CONSTRAINT ck_resultado_tipo CHECK (tipo IN ('Medição','Análise estatística','Observação','Publicação','Relatório')),
  CONSTRAINT fk_resultado_experimento FOREIGN KEY (id_experimento) REFERENCES experimento (id_experimento)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_resultado_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 3. CULTURAS, ATIVIDADES E COLHEITAS
--    cultura = um ciclo de cultivo (cultura + variedade + safra) numa área.
-- -------------------------------------------------------------------------

CREATE TABLE cultura (
  id_cultura        INT PRIMARY KEY AUTO_INCREMENT,
  nome_cultura      VARCHAR(100) NOT NULL,
  variedade         VARCHAR(100),
  safra             VARCHAR(20),
  sistema_plantio   VARCHAR(100),
  area_cultivada    DECIMAL(10,2) NOT NULL,
  data_plantio      DATE,
  previsao_colheita DATE,
  observacoes       TEXT,
  id_area           INT NOT NULL,
  CONSTRAINT ck_cultura_area CHECK (area_cultivada > 0),
  CONSTRAINT ck_cultura_datas CHECK (previsao_colheita IS NULL OR data_plantio IS NULL OR previsao_colheita >= data_plantio),
  CONSTRAINT fk_cultura_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE atividade_agricola (
  id_atividade   INT PRIMARY KEY AUTO_INCREMENT,
  tipo_atividade VARCHAR(100) NOT NULL,
  data_atividade DATE NOT NULL,
  horario        TIME,
  descricao      TEXT,
  observacoes    TEXT,
  id_responsavel INT NOT NULL,
  id_projeto     INT NOT NULL,
  id_area        INT NOT NULL,
  id_experimento INT,
  CONSTRAINT fk_atividade_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_atividade_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_atividade_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_atividade_experimento FOREIGN KEY (id_experimento) REFERENCES experimento (id_experimento)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- N:M Atividade x Cultura (ENVOLVE_CULTURA do DER)
CREATE TABLE atividade_cultura (
  id_atividade INT NOT NULL,
  id_cultura   INT NOT NULL,
  PRIMARY KEY (id_atividade, id_cultura),
  CONSTRAINT fk_ac_atividade FOREIGN KEY (id_atividade) REFERENCES atividade_agricola (id_atividade)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_ac_cultura FOREIGN KEY (id_cultura) REFERENCES cultura (id_cultura)
    ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE colheita (
  id_colheita     INT PRIMARY KEY AUTO_INCREMENT,
  data_colheita   DATE NOT NULL,
  qtde_produzida  DECIMAL(10,2) NOT NULL,
  unidade_medida  VARCHAR(50),
  qualidade       VARCHAR(100),
  produtividade   DECIMAL(10,2),            -- qtde_produzida / area_cultivada (calculado pela aplicação)
  destinacao      VARCHAR(100),
  observacoes     TEXT,
  id_atividade    INT NOT NULL,
  id_cultura      INT NOT NULL,
  CONSTRAINT ck_colheita_qtde CHECK (qtde_produzida >= 0),
  CONSTRAINT fk_colheita_atividade FOREIGN KEY (id_atividade) REFERENCES atividade_agricola (id_atividade)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_colheita_cultura FOREIGN KEY (id_cultura) REFERENCES cultura (id_cultura)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 4. INSUMOS E ESTOQUE
-- -------------------------------------------------------------------------

CREATE TABLE insumo (
  id_insumo           INT PRIMARY KEY AUTO_INCREMENT,
  nome                VARCHAR(100)  NOT NULL,
  categoria           VARCHAR(100),
  unidade_medida      VARCHAR(50)   NOT NULL,
  qtde_disponivel     DECIMAL(10,2) NOT NULL DEFAULT 0,   -- saldo (mantido a cada movimentação)
  estoque_minimo      DECIMAL(10,2) NOT NULL DEFAULT 0,
  data_entrada        DATE,
  data_validade       DATE,
  fornecedor          VARCHAR(100),
  local_armazenamento VARCHAR(100),
  id_responsavel      INT NOT NULL,
  CONSTRAINT ck_insumo_qtde CHECK (qtde_disponivel >= 0),
  CONSTRAINT ck_insumo_minimo CHECK (estoque_minimo >= 0),
  CONSTRAINT ck_insumo_validade CHECK (data_validade IS NULL OR data_entrada IS NULL OR data_validade >= data_entrada),
  CONSTRAINT fk_insumo_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- N:M Atividade x Insumo. PK própria: a mesma atividade pode registrar o mesmo
-- insumo mais de uma vez (ex.: aplicações em horários/datas distintos).
CREATE TABLE insumo_usado (
  id_insumo_usado INT PRIMARY KEY AUTO_INCREMENT,
  id_atividade    INT NOT NULL,
  id_insumo       INT NOT NULL,
  qtde_utilizada  DECIMAL(10,2) NOT NULL,
  data_prevista   DATE,
  data_aplicacao  DATE,
  CONSTRAINT ck_iu_qtde CHECK (qtde_utilizada > 0),
  CONSTRAINT fk_iu_atividade FOREIGN KEY (id_atividade) REFERENCES atividade_agricola (id_atividade)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_iu_insumo FOREIGN KEY (id_insumo) REFERENCES insumo (id_insumo)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Histórico de movimentações (entradas com lote/validade distintos e saídas)
CREATE TABLE movimentacao_estoque (
  id_movimentacao   INT PRIMARY KEY AUTO_INCREMENT,
  id_insumo         INT NOT NULL,
  tipo              VARCHAR(10)   NOT NULL,
  quantidade        DECIMAL(10,2) NOT NULL,
  data_movimentacao DATE NOT NULL,
  lote              VARCHAR(50),
  data_validade     DATE,
  observacoes       TEXT,
  id_responsavel    INT NOT NULL,
  id_insumo_usado   INT,
  CONSTRAINT ck_mov_tipo CHECK (tipo IN ('Entrada','Saída')),
  CONSTRAINT ck_mov_qtde CHECK (quantidade > 0),
  CONSTRAINT fk_mov_insumo FOREIGN KEY (id_insumo) REFERENCES insumo (id_insumo)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_mov_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_mov_insumo_usado FOREIGN KEY (id_insumo_usado) REFERENCES insumo_usado (id_insumo_usado)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 5. MÁQUINAS, USO E MANUTENÇÃO
-- -------------------------------------------------------------------------

CREATE TABLE maquina (
  id_maquina             INT PRIMARY KEY AUTO_INCREMENT,
  nome                   VARCHAR(100) NOT NULL,
  tipo                   VARCHAR(100),
  marca                  VARCHAR(100),
  modelo                 VARCHAR(100),
  numero_patrimonio      VARCHAR(100) NOT NULL,
  ano_aquisicao          INT,
  estado_conservacao     VARCHAR(100),
  localizacao            VARCHAR(100),
  horas_utilizacao       DECIMAL(10,2) NOT NULL DEFAULT 0,
  data_ultima_manutencao DATE,
  proxima_manutencao     DATE,
  historico_manutencao   TEXT,
  situacao               VARCHAR(50) NOT NULL DEFAULT 'Operacional',
  id_responsavel         INT NOT NULL,
  CONSTRAINT uq_maquina_patrimonio UNIQUE (numero_patrimonio),
  CONSTRAINT ck_maquina_horas CHECK (horas_utilizacao >= 0),
  CONSTRAINT ck_maquina_ano CHECK (ano_aquisicao IS NULL OR (ano_aquisicao BETWEEN 1950 AND 2100)),
  CONSTRAINT ck_maquina_situacao CHECK (situacao IN ('Operacional','Em manutenção','Inativa')),
  CONSTRAINT fk_maquina_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- N:M Atividade x Maquina, com operador e datas (previstas e reais)
CREATE TABLE uso_maquina (
  id_uso_maquina INT PRIMARY KEY AUTO_INCREMENT,
  id_atividade   INT NOT NULL,
  id_maquina     INT NOT NULL,
  id_operador    INT NOT NULL,
  data_prevista  DATE,
  data_inicio    DATE,
  data_fim       DATE,
  horas_uso      DECIMAL(10,2) NOT NULL DEFAULT 0,
  observacoes    TEXT,
  CONSTRAINT ck_um_horas CHECK (horas_uso >= 0),
  CONSTRAINT ck_um_datas CHECK (data_fim IS NULL OR data_inicio IS NULL OR data_fim >= data_inicio),
  CONSTRAINT fk_um_atividade FOREIGN KEY (id_atividade) REFERENCES atividade_agricola (id_atividade)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_um_maquina FOREIGN KEY (id_maquina) REFERENCES maquina (id_maquina)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_um_operador FOREIGN KEY (id_operador) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE manutencao (
  id_manutencao      INT PRIMARY KEY AUTO_INCREMENT,
  tipo_manutencao    VARCHAR(100) NOT NULL,
  data_manutencao    DATE NOT NULL,
  descricao_problema TEXT,
  servico_realizado  TEXT,
  pecas_utilizadas   TEXT,
  custo              DECIMAL(10,2) NOT NULL DEFAULT 0,
  fornecedor         VARCHAR(100),
  proxima_manutencao DATE,
  situacao           VARCHAR(50) NOT NULL DEFAULT 'Agendada',
  id_maquina         INT NOT NULL,
  id_responsavel     INT NOT NULL,
  CONSTRAINT ck_manut_tipo CHECK (tipo_manutencao IN ('Preventiva','Corretiva')),
  CONSTRAINT ck_manut_custo CHECK (custo >= 0),
  CONSTRAINT ck_manut_situacao CHECK (situacao IN ('Agendada','Em andamento','Concluída','Cancelada')),
  CONSTRAINT fk_manut_maquina FOREIGN KEY (id_maquina) REFERENCES maquina (id_maquina)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_manut_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 6. SOLICITAÇÕES DE SERVIÇO
--    Cardinalidades: usuário(solicitante) 1:N solicitação; usuário(responsável)
--    0..1:N solicitação; área 1:N; projeto 0..1:N; máquina 0..1:N.
-- -------------------------------------------------------------------------

CREATE TABLE solicitacao_servico (
  id_solicitacao   INT PRIMARY KEY AUTO_INCREMENT,
  data_solicitacao DATE NOT NULL,
  tipo_servico     VARCHAR(100) NOT NULL,
  descricao        TEXT,
  prioridade       VARCHAR(50) NOT NULL DEFAULT 'Média',
  data_prevista    DATE,
  data_execucao    DATE,
  situacao         VARCHAR(50) NOT NULL DEFAULT 'Aberta',
  observacoes      TEXT,
  id_solicitante   INT NOT NULL,
  id_responsavel   INT,
  id_area          INT NOT NULL,
  id_projeto       INT,
  id_maquina       INT,
  CONSTRAINT ck_sol_prioridade CHECK (prioridade IN ('Baixa','Média','Alta','Urgente')),
  CONSTRAINT ck_sol_situacao CHECK (situacao IN ('Aberta','Em análise','Aprovada','Em execução','Concluída','Cancelada')),
  CONSTRAINT ck_sol_datas CHECK (data_prevista IS NULL OR data_prevista >= data_solicitacao),
  CONSTRAINT fk_sol_solicitante FOREIGN KEY (id_solicitante) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_sol_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_sol_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_sol_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_sol_maquina FOREIGN KEY (id_maquina) REFERENCES maquina (id_maquina)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 7. DADOS METEOROLÓGICOS E DE SOLO
-- -------------------------------------------------------------------------

CREATE TABLE dado_meteorologico (
  id_dado_meteo       INT PRIMARY KEY AUTO_INCREMENT,
  data_medicao        DATE NOT NULL,
  horario             TIME,
  temperatura         DECIMAL(10,2),
  umidade_relativa    DECIMAL(10,2),
  precipitacao        DECIMAL(10,2),
  vel_vento           DECIMAL(10,2),
  direcao_vento       VARCHAR(50),
  radiacao_solar      DECIMAL(10,2),
  pressao_atmosferica DECIMAL(10,2),
  evaporacao          DECIMAL(10,2),
  id_estacao          INT NOT NULL,
  CONSTRAINT ck_meteo_umidade CHECK (umidade_relativa IS NULL OR (umidade_relativa BETWEEN 0 AND 100)),
  CONSTRAINT ck_meteo_precip CHECK (precipitacao IS NULL OR precipitacao >= 0),
  CONSTRAINT ck_meteo_vento CHECK (vel_vento IS NULL OR vel_vento >= 0),
  CONSTRAINT fk_meteo_estacao FOREIGN KEY (id_estacao) REFERENCES estacao_meteorologica (id_estacao)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Dado de solo vinculado à ÁREA (DER); a estação é opcional
CREATE TABLE dado_solo (
  id_dado_solo         INT PRIMARY KEY AUTO_INCREMENT,
  data_coleta          DATE NOT NULL,
  temperatura_solo     DECIMAL(10,2),
  profundidade_medicao DECIMAL(10,2),
  umidade_solo         DECIMAL(10,2),
  ph                   DECIMAL(4,2),
  materia_organica     DECIMAL(10,2),
  textura              VARCHAR(50),
  observacoes          TEXT,
  id_area              INT NOT NULL,
  id_estacao           INT,
  CONSTRAINT ck_solo_umidade CHECK (umidade_solo IS NULL OR (umidade_solo BETWEEN 0 AND 100)),
  CONSTRAINT ck_solo_ph CHECK (ph IS NULL OR (ph BETWEEN 0 AND 14)),
  CONSTRAINT ck_solo_prof CHECK (profundidade_medicao IS NULL OR profundidade_medicao >= 0),
  CONSTRAINT fk_solo_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_solo_estacao FOREIGN KEY (id_estacao) REFERENCES estacao_meteorologica (id_estacao)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 7B. ANIMAIS E MANEJO (requisito apontado na N1)
-- -------------------------------------------------------------------------

CREATE TABLE animal (
  id_animal       INT PRIMARY KEY AUTO_INCREMENT,
  identificacao   VARCHAR(30) NOT NULL,
  especie         VARCHAR(50) NOT NULL,
  raca            VARCHAR(50),
  sexo            VARCHAR(10),
  data_nascimento DATE,
  origem          VARCHAR(100),
  situacao        VARCHAR(20) NOT NULL DEFAULT 'Ativo',
  observacoes     TEXT,
  id_area         INT NOT NULL,
  id_projeto      INT,
  id_experimento  INT,
  CONSTRAINT uq_animal_identificacao UNIQUE (identificacao),
  CONSTRAINT ck_animal_sexo CHECK (sexo IS NULL OR sexo IN ('Macho','Fêmea')),
  CONSTRAINT ck_animal_situacao CHECK (situacao IN ('Ativo','Vendido','Óbito','Transferido')),
  CONSTRAINT fk_animal_area FOREIGN KEY (id_area) REFERENCES area (id_area)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT fk_animal_projeto FOREIGN KEY (id_projeto) REFERENCES projeto (id_projeto)
    ON DELETE SET NULL ON UPDATE CASCADE,
  CONSTRAINT fk_animal_experimento FOREIGN KEY (id_experimento) REFERENCES experimento (id_experimento)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE manejo_animal (
  id_manejo      INT PRIMARY KEY AUTO_INCREMENT,
  data_manejo    DATE NOT NULL,
  tipo           VARCHAR(20) NOT NULL,
  peso_kg        DECIMAL(8,2),
  descricao      TEXT,
  id_animal      INT NOT NULL,
  id_responsavel INT NOT NULL,
  CONSTRAINT ck_manejo_tipo CHECK (tipo IN ('Pesagem','Vacinação','Tratamento','Alimentação','Observação')),
  CONSTRAINT ck_manejo_peso CHECK (peso_kg IS NULL OR peso_kg > 0),
  CONSTRAINT ck_manejo_pesagem CHECK (tipo <> 'Pesagem' OR peso_kg IS NOT NULL),
  CONSTRAINT fk_manejo_animal FOREIGN KEY (id_animal) REFERENCES animal (id_animal)
    ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_manejo_responsavel FOREIGN KEY (id_responsavel) REFERENCES usuario (id_usuario)
    ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 8. AUDITORIA (RNF07)
-- -------------------------------------------------------------------------

CREATE TABLE auditoria (
  id_auditoria INT PRIMARY KEY AUTO_INCREMENT,
  data_hora    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  id_usuario   INT,
  acao         VARCHAR(30) NOT NULL,
  tabela       VARCHAR(60),
  id_registro  VARCHAR(60),
  detalhes     TEXT,
  CONSTRAINT fk_audit_usuario FOREIGN KEY (id_usuario) REFERENCES usuario (id_usuario)
    ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- -------------------------------------------------------------------------
-- 9. ÍNDICES (além dos criados automaticamente para PK, UNIQUE e FK)
--    Justificativa: colunas usadas em filtros, ordenações e junções frequentes.
-- -------------------------------------------------------------------------
CREATE INDEX idx_usuario_nome            ON usuario (nome_completo);
CREATE INDEX idx_projeto_titulo          ON projeto (titulo);
CREATE INDEX idx_projeto_situacao        ON projeto (situacao);
CREATE INDEX idx_cultura_nome            ON cultura (nome_cultura);
CREATE INDEX idx_insumo_nome             ON insumo (nome);
CREATE INDEX idx_atividade_data          ON atividade_agricola (data_atividade);
CREATE INDEX idx_atividade_projeto       ON atividade_agricola (id_projeto);
CREATE INDEX idx_atividade_area          ON atividade_agricola (id_area);
CREATE INDEX idx_colheita_cultura_data   ON colheita (id_cultura, data_colheita);
CREATE INDEX idx_mov_insumo_data         ON movimentacao_estoque (id_insumo, data_movimentacao);
CREATE INDEX idx_manutencao_maquina_data ON manutencao (id_maquina, data_manutencao);
CREATE INDEX idx_solicitacao_situacao    ON solicitacao_servico (situacao);
CREATE INDEX idx_meteo_estacao_data      ON dado_meteorologico (id_estacao, data_medicao);
CREATE INDEX idx_solo_area_data          ON dado_solo (id_area, data_coleta);
CREATE INDEX idx_experimento_projeto     ON experimento (id_projeto, data_inicio);
CREATE INDEX idx_resultado_experimento   ON resultado_cientifico (id_experimento, data_registro);
CREATE INDEX idx_animal_area             ON animal (id_area);
CREATE INDEX idx_manejo_animal_data      ON manejo_animal (id_animal, data_manejo);
CREATE INDEX idx_auditoria_data          ON auditoria (data_hora);

-- -------------------------------------------------------------------------
-- 10. VIEWS (usadas pelos relatórios da aplicação)
-- -------------------------------------------------------------------------

CREATE VIEW vw_estoque_insumo AS
SELECT i.id_insumo, i.nome, i.categoria, i.unidade_medida, i.qtde_disponivel,
       i.estoque_minimo, i.data_validade, i.local_armazenamento,
       CASE WHEN i.qtde_disponivel <= i.estoque_minimo THEN 'Crítico' ELSE 'Normal' END AS situacao_estoque
FROM insumo i;

CREATE VIEW vw_producao_cultura AS
SELECT c.id_cultura, c.nome_cultura, c.variedade, c.safra, a.nome_identificacao AS area,
       c.area_cultivada,
       COUNT(h.id_colheita) AS qtde_colheitas,
       COALESCE(SUM(h.qtde_produzida), 0) AS total_produzido,
       MAX(h.unidade_medida) AS unidade_medida
FROM cultura c
JOIN area a ON a.id_area = c.id_area
LEFT JOIN colheita h ON h.id_cultura = c.id_cultura
GROUP BY c.id_cultura, c.nome_cultura, c.variedade, c.safra, a.nome_identificacao, c.area_cultivada;

CREATE VIEW vw_consumo_insumo AS
SELECT iu.id_insumo_usado, ativ.id_atividade, ativ.tipo_atividade, ativ.data_atividade,
       p.titulo AS projeto, ar.nome_identificacao AS area,
       i.nome AS insumo, i.unidade_medida, iu.qtde_utilizada
FROM insumo_usado iu
JOIN atividade_agricola ativ ON ativ.id_atividade = iu.id_atividade
JOIN projeto p ON p.id_projeto = ativ.id_projeto
JOIN area ar ON ar.id_area = ativ.id_area
JOIN insumo i ON i.id_insumo = iu.id_insumo;

-- Critério de associação clima x atividade: leituras da estação de referência da
-- área da atividade, na própria data da atividade.
CREATE VIEW vw_clima_atividade AS
SELECT a.id_atividade, a.tipo_atividade, a.data_atividade, ar.nome_identificacao AS area,
       e.identificacao AS estacao, COUNT(d.id_dado_meteo) AS leituras,
       AVG(d.temperatura) AS temp_media, AVG(d.umidade_relativa) AS umidade_media,
       SUM(d.precipitacao) AS chuva_total
FROM atividade_agricola a
JOIN area ar ON ar.id_area = a.id_area
JOIN estacao_meteorologica e ON e.id_estacao = ar.id_estacao
JOIN dado_meteorologico d ON d.id_estacao = e.id_estacao AND d.data_medicao = a.data_atividade
GROUP BY a.id_atividade, a.tipo_atividade, a.data_atividade, ar.nome_identificacao, e.identificacao;

-- Critério de associação clima x experimento: leituras da estação de referência da
-- área do experimento durante o período do experimento (fim em aberto = hoje).
CREATE VIEW vw_clima_experimento AS
SELECT x.id_experimento, x.titulo, x.data_inicio, x.data_fim, ar.nome_identificacao AS area,
       e.identificacao AS estacao, COUNT(d.id_dado_meteo) AS leituras,
       AVG(d.temperatura) AS temp_media, MAX(d.temperatura) AS temp_max,
       SUM(d.precipitacao) AS chuva_total
FROM experimento x
JOIN area ar ON ar.id_area = x.id_area
JOIN estacao_meteorologica e ON e.id_estacao = ar.id_estacao
JOIN dado_meteorologico d ON d.id_estacao = e.id_estacao
 AND d.data_medicao >= x.data_inicio AND d.data_medicao <= COALESCE(x.data_fim, CURRENT_DATE)
GROUP BY x.id_experimento, x.titulo, x.data_inicio, x.data_fim, ar.nome_identificacao, e.identificacao;
