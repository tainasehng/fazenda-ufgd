SET NAMES utf8mb4;

-- =========================================================================
-- 02_seed.sql : carga de dados de teste (gerado por tools/gen_seed.py)
-- Todos os usuários possuem a senha  senha123  (gravada como hash).
-- Dados coerentes entre tabelas: culturas pertencem à área da atividade,
-- saldos de estoque = soma das entradas - soma das saídas, etc.
-- =========================================================================

-- 10 usuários
INSERT INTO usuario (id_usuario, nome_completo, cpf, email, telefone, unidade_setor, cargo_funcao, login, senha, perfil_acesso, status) VALUES
(1, 'Carlos Mendes', '11122233344', 'carlos.mendes@ufgd.edu.br', '67999991111', 'FCA', 'Coordenador', 'carlosm', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Administrador', 'Ativo'),
(2, 'Mariana Silva', '55566677788', 'mariana.silva@ufgd.edu.br', '67988882222', 'FCA', 'Professora', 'marianas', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Pesquisador', 'Ativo'),
(3, 'João Pereira', '99900011122', 'joao.pereira@ufgd.edu.br', '67977773333', 'FCA', 'Técnico Agrícola', 'joaop', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Servidor técnico', 'Ativo'),
(4, 'Ana Paula Souza', '22233344455', 'ana.souza@ufgd.edu.br', '67966664444', 'FCA', 'Pesquisadora', 'anas', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Pesquisador', 'Ativo'),
(5, 'Roberto Santos', '33344455566', 'roberto.santos@ufgd.edu.br', '67955555555', 'FCA', 'Técnico de Campo', 'robertos', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Servidor técnico', 'Ativo'),
(6, 'Fernanda Lima', '44455566677', 'fernanda.lima@ufgd.edu.br', '67944446666', 'FCA', 'Professora', 'fernandal', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Pesquisador', 'Ativo'),
(7, 'Lucas Oliveira', '55566688899', 'lucas.oliveira@ufgd.edu.br', '67933337777', 'FCA', 'Estudante Pós', 'lucaso', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Estudante', 'Ativo'),
(8, 'Juliana Costa', '66677799900', 'juliana.costa@ufgd.edu.br', '67922228888', 'FCA', 'Estudante Graduação', 'julianac', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Estudante', 'Ativo'),
(9, 'Marcos Vinicius', '77788800011', 'marcos.vinicius@ufgd.edu.br', '67911119999', 'FCA', 'Administrador de Redes', 'marcosv', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Administrador', 'Ativo'),
(10, 'Patrícia Alves', '88899911122', 'patricia.alves@ufgd.edu.br', '67900000000', 'FCA', 'Secretária', 'patriciaa', 'pbkdf2:sha256:260000$kisFBcZ6SDU0MEKq$bd55bfabdb88a62566f2da77c097052351f90db9afcea6fcfc681d0bfc68eeb4', 'Servidor técnico', 'Ativo');

-- 3 estações meteorológicas
INSERT INTO estacao_meteorologica (id_estacao, identificacao, localizacao, latitude, longitude, data_instalacao, status) VALUES
(1, 'EMA-01 Sede', 'Sede da Fazenda', -22.2231, -54.812, '2024-03-10', 'Ativa'),
(2, 'EMA-02 Gleba Norte', 'Setor Norte', -22.2198, -54.8085, '2024-03-10', 'Ativa'),
(3, 'EMA-03 Estufas', 'Setor Protegido', -22.2264, -54.8153, '2025-06-20', 'Ativa');

-- 10 áreas (Gleba E5 passou a 'Em uso': há cultura plantada nela)
INSERT INTO area (id_area, nome_identificacao, localizacao, tamanho_ha, tipo_area, caracteristicas_solo, situacao_uso, historico_uso, id_estacao) VALUES
(1, 'Gleba A1', 'Setor Norte', 5.5, 'Produção', 'Latossolo Vermelho', 'Em uso', 'Soja na safra anterior', 2),
(2, 'Gleba B2', 'Setor Sul', 2.0, 'Pesquisa', 'Nitossolo', 'Em uso', 'Milho safrinha', 1),
(3, 'Gleba C3', 'Setor Leste', 10.2, 'Produção', 'Latossolo Roxo', 'Em uso', 'Pastagem degradada recuperada', 2),
(4, 'Gleba D4', 'Setor Oeste', 4.1, 'Pesquisa', 'Argissolo', 'Em uso', 'Feijão', 1),
(5, 'Pomar 01', 'Setor Fruticultura', 1.5, 'Produção', 'Latossolo Vermelho', 'Em uso', 'Citros', 1),
(6, 'Horta Didática', 'Setor Didático', 0.8, 'Ensino', 'Organossolo', 'Em uso', 'Hortaliças diversas', 1),
(7, 'Estufa 01', 'Setor Protegido', 0.2, 'Pesquisa', 'Substrato Arenoso', 'Em uso', 'Tomate em cultivo protegido', 3),
(8, 'Estufa 02', 'Setor Protegido', 0.2, 'Pesquisa', 'Substrato Orgânico', 'Em uso', 'Mudas florestais', 3),
(9, 'Gleba E5', 'Setor Norte', 7.5, 'Reserva Técnica', 'Latossolo', 'Em uso', 'Pousio na safra anterior', 2),
(10, 'Gleba F6', 'Setor Sul', 3.3, 'Produção', 'Nitossolo', 'Em uso', 'Sorgo forrageiro', 1);

-- 10 projetos
INSERT INTO projeto (id_projeto, titulo, descricao, tipo_projeto, objetivos, unidade_academica, instituicao_parceira, fonte_financiamento, data_inicio, data_termino, situacao, observacoes, id_coordenador) VALUES
(1, 'Otimização da Soja', 'Estudo sobre espaçamento', 'Pesquisa', 'Aumentar produtividade', 'FCA', 'Embrapa', 'CNPq', '2026-08-01', '2027-02-28', 'Em andamento', 'Acompanhamento semanal', 2),
(2, 'Manejo de Solo', 'Análise de cobertura', 'Ensino', 'Treinar alunos', 'FCA', 'Nenhuma', 'UFGD', '2026-09-01', '2026-12-15', 'Em andamento', 'Aulas práticas às terças', 1),
(3, 'Melhoria do Milho', 'Cruzamento genético', 'Pesquisa', 'Resistência a pragas', 'FCA', 'FUNDECT', 'FINEP', '2026-02-10', '2027-01-10', 'Em andamento', 'Testes de campo', 4),
(4, 'Fruticultura Sustentável', 'Adubação orgânica em citros', 'Extensão', 'Capacitar produtores locais', 'FCA', 'AGRAER', 'Governo Estadual', '2026-03-01', '2026-11-30', 'Em andamento', 'Visitas mensais', 6),
(5, 'Horticultura Urbana', 'Produção limpa em estufa', 'Ensino', 'Práticas de horticultura', 'FCA', 'Nenhuma', 'UFGD', '2026-04-01', '2026-12-20', 'Em andamento', 'Excelente engajamento', 2),
(6, 'Fixação Biológica de Nitrogênio', 'Uso de bactérias promotoras', 'Pesquisa', 'Reduzir ureia sintética', 'FCA', 'Embrapa Soja', 'CNPq', '2026-05-15', '2027-05-15', 'Em andamento', 'Parceria internacional', 4),
(7, 'Agrofloresta Educativa', 'Sistema agroflorestal didático', 'Extensão', 'Recuperar áreas degradadas', 'FCA', 'Prefeitura de Dourados', 'MEC', '2026-06-01', '2028-06-01', 'Em andamento', 'Plantio de mudas nativas', 1),
(8, 'Monitoramento Climático', 'Correlação microclima e safra', 'Pesquisa', 'Avaliar impacto térmico', 'FCA', 'INMET', 'CAPES', '2026-01-15', '2027-01-15', 'Em andamento', 'Uso de estações automáticas', 6),
(9, 'Controle Biológico de Pragas', 'Uso de parasitoides na cultura', 'Pesquisa', 'Reduzir defensivos químicos', 'FCA', 'Fundação MS', 'FINEP', '2026-07-01', '2027-07-01', 'Em andamento', 'Monitoramento diário', 2),
(10, 'Qualidade de Sementes', 'Vigor e germinação de cultivares', 'Ensino', 'Análise laboratorial e campo', 'FCA', 'MAPA', 'UFGD', '2026-08-10', '2026-12-20', 'Em andamento', 'Aulas práticas', 4);

-- participação de usuários em projetos (N:M)
INSERT INTO participa (id_usuario, id_projeto, funcao) VALUES
(2, 1, 'Coordenadora'),
(3, 1, 'Técnico de campo'),
(7, 1, 'Bolsista'),
(1, 2, 'Coordenador'),
(8, 2, 'Estudante'),
(5, 2, 'Apoio de campo'),
(4, 3, 'Coordenadora'),
(5, 3, 'Técnico de campo'),
(7, 3, 'Bolsista'),
(6, 4, 'Coordenadora'),
(3, 4, 'Técnico'),
(2, 5, 'Coordenadora'),
(8, 5, 'Estudante'),
(4, 6, 'Coordenadora'),
(7, 6, 'Pós-graduando'),
(1, 7, 'Coordenador'),
(8, 7, 'Estudante'),
(6, 8, 'Coordenadora'),
(9, 8, 'Suporte de TI'),
(2, 9, 'Coordenadora'),
(3, 9, 'Técnico'),
(4, 10, 'Coordenadora'),
(5, 10, 'Técnico');

-- áreas utilizadas por projeto (N:M)
INSERT INTO projeto_utiliza_area (id_projeto, id_area) VALUES
(1, 1),
(1, 3),
(2, 2),
(2, 4),
(3, 2),
(3, 9),
(4, 5),
(5, 6),
(5, 7),
(6, 1),
(6, 4),
(7, 8),
(8, 1),
(8, 10),
(9, 2),
(9, 3),
(10, 1),
(10, 3);

-- 10 culturas (ciclos de cultivo)
INSERT INTO cultura (id_cultura, nome_cultura, variedade, safra, sistema_plantio, area_cultivada, data_plantio, previsao_colheita, observacoes, id_area) VALUES
(1, 'Soja', 'BRS 1001', '2026/2027', 'Plantio direto', 5.5, '2026-10-15', '2027-02-15', 'Plantio direto', 1),
(2, 'Milho', 'AG 8088', '2026/2027', 'Plantio direto', 2.0, '2026-09-10', '2027-01-20', 'Teste de híbrido', 2),
(3, 'Soja', 'TMG 7062', '2026/2027', 'Plantio direto', 10.2, '2026-10-20', '2027-02-25', 'Área comercial', 3),
(4, 'Feijão', 'Pérola', '2026/2027', 'Convencional', 4.1, '2026-09-15', '2026-12-20', 'Safra das águas', 4),
(5, 'Laranja', 'Valência', '2026', 'Pomar perene', 1.5, '2024-01-10', '2026-11-15', 'Pomar adulto', 5),
(6, 'Alface', 'Crespa Americana', '2026', 'Canteiro', 0.4, '2026-09-01', '2026-10-15', 'Horta didática', 6),
(7, 'Tomate', 'Saladete', '2026', 'Cultivo protegido', 0.2, '2026-08-20', '2026-12-10', 'Cultivo protegido', 7),
(8, 'Eucalipto', 'Urophylla', '2025', 'Viveiro de mudas', 0.2, '2025-02-10', '2030-02-10', 'Mudas florestais', 8),
(9, 'Sorgo', 'BRS 332', '2026/2027', 'Plantio direto', 3.3, '2026-09-25', '2027-01-30', 'Forragem animal', 10),
(10, 'Milho', 'Pioneer 30F53', '2026/2027', 'Plantio direto', 3.0, '2026-09-12', '2027-01-22', 'Milho safrinha', 9);

-- 5 experimentos (área pertence às áreas do projeto)
INSERT INTO experimento (id_experimento, titulo, objetivo, hipotese, delineamento, repeticoes, data_inicio, data_fim, situacao, observacoes, id_projeto, id_area, id_responsavel) VALUES
(1, 'Espaçamento entre linhas da soja', 'Avaliar o efeito do espaçamento na produtividade', 'Menor espaçamento aumenta a produtividade', 'Blocos casualizados', 4, '2026-10-01', NULL, 'Em andamento', 'Parcelas de 20 m²', 1, 1, 2),
(2, 'Resistência do milho a lagartas', 'Comparar híbridos sob pressão de pragas', 'O híbrido AG 8088 tem menor dano foliar', 'Blocos casualizados', 3, '2026-09-01', '2026-11-30', 'Concluído', 'Avaliação semanal de dano', 3, 2, 4),
(3, 'Adubação orgânica em citros', 'Medir resposta do pomar ao composto orgânico', 'Composto orgânico melhora o vigor das plantas', 'Inteiramente casualizado', 5, '2026-11-01', NULL, 'Em andamento', 'Início após análise de solo', 4, 5, 6),
(4, 'Microclima em cultivo protegido', 'Correlacionar temperatura da estufa e produtividade do tomate', 'Temperaturas acima de 33 °C reduzem a produção', 'Inteiramente casualizado', 4, '2026-10-15', NULL, 'Em andamento', 'Usa a estação EMA-03', 5, 7, 2),
(5, 'Fixação biológica no feijão', 'Testar bactérias promotoras na redução de ureia', 'A inoculação substitui parte da adubação nitrogenada', 'Blocos casualizados', 4, '2027-02-01', NULL, 'Planejado', 'Aguardando próxima safra', 6, 4, 4);

-- 6 resultados científicos
INSERT INTO resultado_cientifico (data_registro, tipo, variavel, valor, unidade, descricao, referencia, id_experimento, id_responsavel) VALUES
('2026-11-15', 'Medição', 'Estande de plantas', 280000.0, 'plantas/ha', 'Contagem de estande aos 30 dias', NULL, 1, 2),
('2026-11-25', 'Observação', 'Dano foliar', NULL, NULL, 'Dano médio baixo no híbrido AG 8088', NULL, 2, 4),
('2026-11-30', 'Análise estatística', 'Dano foliar médio', 12.5, '%', 'ANOVA indica diferença entre híbridos (p<0,05)', NULL, 2, 4),
('2026-11-30', 'Relatório', NULL, NULL, NULL, 'Relatório final do experimento de resistência a lagartas', 'Relatório técnico FCA/UFGD 2026-11', 2, 4),
('2026-11-20', 'Medição', 'Altura de plantas', 1.85, 'm', 'Altura média das plantas de tomate', NULL, 4, 2),
('2026-11-28', 'Medição', 'Produção por planta', 1.2, 'kg', 'Primeira colheita parcial', NULL, 4, 2);

-- 14 atividades agrícolas
INSERT INTO atividade_agricola (id_atividade, tipo_atividade, data_atividade, horario, descricao, id_responsavel, id_projeto, id_area, id_experimento) VALUES
(1, 'Plantio', '2026-10-15', '07:00:00', 'Plantio direto da soja BRS 1001', 5, 1, 1, 1),
(2, 'Adubação de Cobertura', '2026-10-20', '08:00:00', 'Aplicação de ureia na soja', 3, 1, 1, 1),
(3, 'Adubação de Base', '2026-10-21', '09:30:00', 'Aplicação de cloreto de potássio na Gleba C3', 5, 1, 3, NULL),
(4, 'Pulverização de Defensivos', '2026-10-22', '07:15:00', 'Controle de lagarta no milho', 3, 3, 2, 2),
(5, 'Irrigação Controlada', '2026-10-23', '14:00:00', 'Irrigação por gotejamento na estufa', 3, 5, 7, 4),
(6, 'Adubação Orgânica', '2026-11-05', '08:30:00', 'Composto orgânico nos citros', 5, 4, 5, 3),
(7, 'Pulverização de Defensivos', '2026-11-10', '07:30:00', 'Fungicida preventivo no feijão', 3, 6, 4, NULL),
(8, 'Colheita', '2026-10-15', '06:30:00', 'Colheita das alfaces da horta didática', 3, 5, 6, NULL),
(9, 'Colheita', '2026-11-20', '06:00:00', 'Colheita de laranja Valência', 5, 4, 5, NULL),
(10, 'Colheita', '2026-11-28', '08:00:00', 'Primeira colheita parcial do tomate', 3, 5, 7, 4),
(11, 'Roçada', '2026-11-12', '07:00:00', 'Roçada das entrelinhas do milho safrinha', 5, 3, 9, NULL),
(12, 'Plantio', '2026-09-25', '07:30:00', 'Plantio do sorgo forrageiro', 3, 8, 10, NULL),
(13, 'Dessecação', '2026-10-10', '06:30:00', 'Dessecação pré-plantio com glifosato', 3, 1, 1, 1),
(14, 'Plantio', '2026-09-10', '07:00:00', 'Plantio do milho híbrido AG 8088', 5, 3, 2, 2);

-- culturas envolvidas em cada atividade (N:M)
INSERT INTO atividade_cultura (id_atividade, id_cultura) VALUES
(1, 1),
(2, 1),
(3, 3),
(4, 2),
(5, 7),
(6, 5),
(7, 4),
(8, 6),
(9, 5),
(10, 7),
(11, 10),
(12, 9),
(13, 1),
(14, 2);

-- 3 colheitas (produtividade = quantidade / área cultivada)
INSERT INTO colheita (id_colheita, data_colheita, qtde_produzida, unidade_medida, qualidade, produtividade, destinacao, observacoes, id_atividade, id_cultura) VALUES
(1, '2026-10-15', 1500.0, 'Pés', 'Boa', 3750.0, 'Consumo e ensino', 'Colheita total da horta', 8, 6),
(2, '2026-11-20', 120.0, 'Caixas', 'Boa', 80.0, 'Restaurante universitário', NULL, 9, 5),
(3, '2026-11-28', 50.0, 'Kg', 'Excelente', 250.0, 'Consumo e ensino', 'Colheita parcial', 10, 7);

-- 10 insumos (saldo = entradas - saídas; ver movimentacao_estoque)
INSERT INTO insumo (id_insumo, nome, categoria, unidade_medida, qtde_disponivel, estoque_minimo, data_entrada, data_validade, fornecedor, local_armazenamento, id_responsavel) VALUES
(1, 'Ureia Agrícola', 'Fertilizante', 'kg', 500.0, 100.0, '2026-08-15', '2028-08-15', 'AgroMS', 'Galpão Principal', 3),
(2, 'Semente BRS 1001', 'Semente', 'Saco 40kg', 50.0, 10.0, '2026-09-20', '2027-06-01', 'Embrapa', 'Câmara Fria', 3),
(3, 'Cloreto de Potássio', 'Fertilizante', 'kg', 300.0, 50.0, '2026-08-20', '2028-08-20', 'FertilizaMS', 'Galpão Principal', 5),
(4, 'Superfosfato Simples', 'Fertilizante', 'kg', 400.0, 80.0, '2026-08-22', '2028-08-22', 'NutriSolo', 'Galpão Principal', 5),
(5, 'Glifosato 480', 'Defensivo', 'Litros', 120.0, 20.0, '2026-09-01', '2027-09-01', 'AgroQuímica', 'Depósito de Defensivos', 3),
(6, 'Inseticida Imidacloprido', 'Defensivo', 'Litros', 45.0, 10.0, '2026-09-05', '2027-09-05', 'Bayer', 'Depósito de Defensivos', 3),
(7, 'Semente de Milho AG 8088', 'Semente', 'Saco 20kg', 40.0, 10.0, '2026-09-10', '2027-01-15', 'Agroeste', 'Câmara Fria', 5),
(8, 'Adubo Orgânico Composto', 'Fertilizante', 'Toneladas', 15.0, 3.0, '2026-09-12', '2027-12-31', 'Compostagem Local', 'Pátio de Insumos', 5),
(9, 'Fungicida Azoxistrobina', 'Defensivo', 'Litros', 30.0, 5.0, '2026-09-15', '2027-10-01', 'Syngenta', 'Depósito de Defensivos', 3),
(10, 'EPI Completo (Luvas/Máscaras)', 'Segurança', 'Kit', 4.0, 5.0, '2026-09-18', '2030-01-01', 'Segurança Total', 'Almoxarifado', 5);

-- consumo de insumos por atividade (N:M com PK própria)
INSERT INTO insumo_usado (id_insumo_usado, id_atividade, id_insumo, qtde_utilizada, data_prevista, data_aplicacao) VALUES
(1, 1, 2, 8.0, '2026-10-15', '2026-10-15'),
(2, 2, 1, 50.0, '2026-10-20', '2026-10-20'),
(3, 3, 3, 300.0, '2026-10-21', '2026-10-21'),
(4, 4, 6, 8.0, '2026-10-22', '2026-10-22'),
(5, 6, 8, 2.0, '2026-11-05', '2026-11-05'),
(6, 7, 9, 6.0, '2026-11-10', '2026-11-10'),
(7, 13, 5, 12.0, '2026-10-10', '2026-10-10'),
(8, 14, 7, 3.0, '2026-09-10', '2026-09-10');

-- movimentações de estoque (entradas por lote e saídas vinculadas ao uso)
INSERT INTO movimentacao_estoque (id_insumo, tipo, quantidade, data_movimentacao, lote, data_validade, observacoes, id_responsavel, id_insumo_usado) VALUES
(1, 'Entrada', 400.0, '2026-08-15', 'U-2026-08', '2028-08-15', 'Compra inicial', 3, NULL),
(3, 'Entrada', 600.0, '2026-08-20', 'L-003-2026', '2028-08-20', 'Compra inicial', 5, NULL),
(4, 'Entrada', 400.0, '2026-08-22', 'L-004-2026', '2028-08-22', 'Compra inicial', 5, NULL),
(5, 'Entrada', 132.0, '2026-09-01', 'L-005-2026', '2027-09-01', 'Compra inicial', 3, NULL),
(6, 'Entrada', 53.0, '2026-09-05', 'L-006-2026', '2027-09-05', 'Compra inicial', 3, NULL),
(7, 'Entrada', 43.0, '2026-09-10', 'L-007-2026', '2027-01-15', 'Compra inicial', 5, NULL),
(7, 'Saída', 3.0, '2026-09-10', NULL, NULL, 'Uso na atividade 14', 5, 8),
(8, 'Entrada', 17.0, '2026-09-12', 'L-008-2026', '2027-12-31', 'Compra inicial', 5, NULL),
(9, 'Entrada', 36.0, '2026-09-15', 'L-009-2026', '2027-10-01', 'Compra inicial', 3, NULL),
(10, 'Entrada', 4.0, '2026-09-18', 'L-010-2026', '2030-01-01', 'Compra inicial', 5, NULL),
(2, 'Entrada', 58.0, '2026-09-20', 'L-002-2026', '2027-06-01', 'Compra inicial', 3, NULL),
(5, 'Saída', 12.0, '2026-10-10', NULL, NULL, 'Uso na atividade 13', 3, 7),
(2, 'Saída', 8.0, '2026-10-15', NULL, NULL, 'Uso na atividade 1', 5, 1),
(1, 'Saída', 50.0, '2026-10-20', NULL, NULL, 'Uso na atividade 2', 3, 2),
(3, 'Saída', 300.0, '2026-10-21', NULL, NULL, 'Uso na atividade 3', 5, 3),
(6, 'Saída', 8.0, '2026-10-22', NULL, NULL, 'Uso na atividade 4', 3, 4),
(1, 'Entrada', 150.0, '2026-11-02', 'U-2026-11', '2028-11-20', 'Reposição - lote com validade distinta', 3, NULL),
(8, 'Saída', 2.0, '2026-11-05', NULL, NULL, 'Uso na atividade 6', 5, 5),
(9, 'Saída', 6.0, '2026-11-10', NULL, NULL, 'Uso na atividade 7', 3, 6);

-- 6 máquinas e implementos
INSERT INTO maquina (id_maquina, nome, tipo, marca, modelo, numero_patrimonio, ano_aquisicao, estado_conservacao, localizacao, horas_utilizacao, data_ultima_manutencao, proxima_manutencao, historico_manutencao, situacao, id_responsavel) VALUES
(1, 'Trator John Deere 5078E', 'Trator', 'John Deere', '5078E', 'PAT-0001', 2019, 'Bom', 'Galpão de Máquinas', 1866.5, '2026-09-05', '2027-03-05', 'Revisão das 1800h realizada em set/2026', 'Operacional', 3),
(2, 'Plantadeira Jumil Exacta Air', 'Implemento', 'Jumil', 'Exacta Air', 'PAT-0002', 2020, 'Bom', 'Galpão de Máquinas', 646.0, '2026-07-15', '2027-07-15', 'Troca de discos de corte em jul/2026', 'Operacional', 5),
(3, 'Pulverizador Jacto Uniport 3030', 'Pulverizador', 'Jacto', 'Uniport 3030', 'PAT-0003', 2021, 'Regular', 'Galpão de Máquinas', 428.0, '2026-08-10', '2026-12-10', 'Calibração de bicos em ago/2026', 'Operacional', 3),
(4, 'Colheitadeira New Holland TC5090', 'Colheitadeira', 'New Holland', 'TC5090', 'PAT-0004', 2015, 'Regular', 'Galpão de Máquinas', 3100.0, '2025-12-01', '2026-12-15', 'Em reparo do sistema hidráulico', 'Em manutenção', 5),
(5, 'Caminhonete Toyota Hilux', 'Veículo', 'Toyota', 'Hilux SRV', 'PAT-0005', 2022, 'Bom', 'Garagem', 2100.0, '2026-06-20', '2026-12-20', 'Troca de óleo em jun/2026', 'Operacional', 5),
(6, 'Roçadeira Tatu', 'Implemento', 'Tatu', 'Triton', 'PAT-0006', 2018, 'Regular', 'Galpão de Máquinas', 764.0, '2026-10-30', NULL, 'Afiação e troca de lâminas em out/2026', 'Operacional', 5);

-- uso de máquinas nas atividades
INSERT INTO uso_maquina (id_uso_maquina, id_atividade, id_maquina, id_operador, data_prevista, data_inicio, data_fim, horas_uso, observacoes) VALUES
(1, 1, 2, 5, '2026-10-15', '2026-10-15', '2026-10-15', 6.0, 'Acoplada ao trator'),
(2, 1, 1, 5, '2026-10-15', '2026-10-15', '2026-10-15', 6.0, NULL),
(3, 2, 1, 3, '2026-10-20', '2026-10-20', '2026-10-20', 3.0, NULL),
(4, 3, 1, 5, '2026-10-21', '2026-10-21', '2026-10-21', 5.0, NULL),
(5, 4, 3, 3, '2026-10-22', '2026-10-22', '2026-10-22', 2.5, NULL),
(6, 6, 1, 5, '2026-11-05', '2026-11-05', '2026-11-05', 2.0, NULL),
(7, 7, 3, 5, '2026-11-10', '2026-11-10', '2026-11-10', 3.0, NULL),
(8, 11, 6, 5, '2026-11-12', '2026-11-12', '2026-11-12', 4.0, NULL),
(9, 13, 3, 3, '2026-10-10', '2026-10-10', '2026-10-10', 2.0, NULL);

-- 7 manutenções
INSERT INTO manutencao (id_manutencao, tipo_manutencao, data_manutencao, descricao_problema, servico_realizado, pecas_utilizadas, custo, fornecedor, proxima_manutencao, situacao, id_maquina, id_responsavel) VALUES
(1, 'Preventiva', '2026-09-05', 'Revisão das 1800 horas', 'Troca de óleo e filtros', 'Óleo 15W40; filtros de óleo e ar', 1250.0, 'AgroTrator MS', '2027-03-05', 'Concluída', 1, 3),
(2, 'Preventiva', '2026-08-10', 'Revisão periódica', 'Calibração de bicos e limpeza do sistema', 'Bicos de pulverização', 380.0, 'Jacto Assistência', '2026-12-10', 'Concluída', 3, 5),
(3, 'Corretiva', '2026-11-25', 'Falha no sistema hidráulico da plataforma', 'Diagnóstico e troca de mangueiras em andamento', 'Mangueiras hidráulicas', 2400.0, 'Mecânica Dourados', '2026-12-15', 'Em andamento', 4, 5),
(4, 'Preventiva', '2026-07-15', 'Revisão pré-safra da plantadeira', 'Troca dos discos de corte', 'Discos de corte', 900.0, 'Jumil Peças', '2027-07-15', 'Concluída', 2, 3),
(5, 'Preventiva', '2026-12-10', 'Revisão pré-safra do pulverizador', NULL, NULL, 0.0, 'Jacto Assistência', NULL, 'Agendada', 3, 3),
(6, 'Corretiva', '2026-10-30', 'Corte irregular da roçadeira', 'Afiação e troca das lâminas', 'Lâminas', 150.0, 'Casa do Agricultor', NULL, 'Concluída', 6, 5),
(7, 'Preventiva', '2026-06-20', 'Troca de óleo e filtros', 'Troca de óleo do motor e filtros', 'Óleo 5W30; filtros', 520.0, 'Toyota Dourados', '2026-12-20', 'Concluída', 5, 5);

-- 6 solicitações de serviço
INSERT INTO solicitacao_servico (id_solicitacao, data_solicitacao, tipo_servico, descricao, prioridade, data_prevista, data_execucao, situacao, observacoes, id_solicitante, id_responsavel, id_area, id_projeto, id_maquina) VALUES
(1, '2026-10-01', 'Preparo de solo', 'Gradagem da área para plantio de soja', 'Alta', '2026-10-10', '2026-10-10', 'Concluída', NULL, 2, 3, 1, 1, 1),
(2, '2026-10-18', 'Pulverização', 'Aplicação de inseticida no milho', 'Alta', '2026-10-22', '2026-10-22', 'Concluída', NULL, 4, 3, 2, 3, 3),
(3, '2026-11-20', 'Colheita mecanizada', 'Colheita do feijão (safra das águas)', 'Alta', '2026-12-18', NULL, 'Aprovada', 'Atenção: colheitadeira em manutenção', 4, 5, 4, 6, 4),
(4, '2026-11-22', 'Irrigação', 'Revisão do sistema de gotejamento da estufa', 'Média', '2026-12-02', NULL, 'Em análise', NULL, 8, NULL, 7, 5, NULL),
(5, '2026-11-25', 'Transporte', 'Transporte de mudas para a agrofloresta', 'Baixa', '2026-12-05', NULL, 'Aberta', NULL, 7, NULL, 8, 7, 5),
(6, '2026-11-10', 'Análise de solo', 'Coleta de amostras para análise química', 'Média', '2026-11-15', '2026-11-15', 'Concluída', NULL, 6, 5, 10, 8, NULL);

-- 26 leituras meteorológicas
INSERT INTO dado_meteorologico (data_medicao, horario, temperatura, umidade_relativa, precipitacao, vel_vento, direcao_vento, radiacao_solar, pressao_atmosferica, evaporacao, id_estacao) VALUES
('2026-11-24', '12:00:00', 31.2, 55.0, 0.0, 3.4, 'NE', 842.0, 957.8, 6.1, 1),
('2026-11-25', '12:00:00', 33.5, 48.0, 0.0, 2.9, 'N', 880.0, 956.9, 7.0, 1),
('2026-11-26', '12:00:00', 29.8, 66.0, 12.4, 4.8, 'SE', 530.0, 958.6, 3.2, 1),
('2026-11-27', '12:00:00', 27.4, 78.0, 21.0, 5.6, 'S', 320.0, 960.2, 2.1, 1),
('2026-11-28', '12:00:00', 28.9, 70.0, 0.4, 3.1, 'L', 690.0, 959.5, 4.4, 1),
('2026-11-29', '12:00:00', 30.6, 60.0, 0.0, 2.7, 'NE', 810.0, 958.1, 5.8, 1),
('2026-11-26', '12:00:00', 29.5, 68.0, 14.2, 5.0, 'SE', 510.0, 958.4, 3.0, 2),
('2026-11-27', '12:00:00', 27.1, 80.0, 23.6, 5.9, 'S', 300.0, 960.0, 2.0, 2),
('2026-11-28', '12:00:00', 28.5, 72.0, 0.2, 3.3, 'L', 670.0, 959.3, 4.2, 2),
('2026-11-27', '12:00:00', 31.8, 82.0, 0.0, 0.8, 'S', 150.0, 960.1, 1.2, 3),
('2026-11-28', '12:00:00', 33.4, 75.0, 0.0, 0.9, 'L', 310.0, 959.4, 1.9, 3),
('2026-11-29', '12:00:00', 34.1, 70.0, 0.0, 1.0, 'NE', 340.0, 958.0, 2.2, 3),
('2026-11-29', '06:00:00', 22.4, 86.0, 0.0, 1.2, 'N', 40.0, 957.6, 0.8, 1),
('2026-11-29', '18:00:00', 29.7, 62.0, 0.0, 2.2, 'NE', 120.0, 957.9, 1.6, 1),
('2026-09-10', '12:00:00', 30.1, 58.0, 0.0, 3.0, 'NE', 800.0, 958.0, 5.5, 1),
('2026-09-25', '12:00:00', 31.0, 52.0, 0.0, 3.2, 'N', 830.0, 957.5, 6.0, 1),
('2026-10-10', '12:00:00', 32.4, 50.0, 0.0, 2.8, 'N', 850.0, 957.0, 6.5, 2),
('2026-10-15', '12:00:00', 31.5, 55.0, 2.0, 3.1, 'NE', 760.0, 957.9, 5.2, 2),
('2026-10-20', '12:00:00', 30.2, 62.0, 8.5, 4.0, 'SE', 600.0, 958.8, 4.0, 2),
('2026-10-21', '12:00:00', 29.0, 70.0, 10.2, 4.5, 'S', 480.0, 959.2, 3.1, 2),
('2026-10-22', '12:00:00', 30.8, 60.0, 0.0, 3.3, 'NE', 790.0, 958.1, 5.0, 1),
('2026-10-23', '12:00:00', 33.0, 64.0, 0.0, 0.9, 'L', 300.0, 958.5, 2.0, 3),
('2026-11-05', '12:00:00', 29.4, 68.0, 5.0, 3.7, 'SE', 640.0, 958.9, 3.8, 1),
('2026-11-10', '12:00:00', 31.9, 54.0, 0.0, 2.6, 'N', 860.0, 957.4, 6.3, 1),
('2026-11-12', '12:00:00', 30.5, 57.0, 0.0, 3.0, 'NE', 820.0, 957.8, 5.7, 2),
('2026-11-20', '12:00:00', 32.2, 49.0, 0.0, 2.5, 'N', 870.0, 956.8, 6.8, 1);

-- 6 coletas de dados de solo (vinculadas à área)
INSERT INTO dado_solo (data_coleta, temperatura_solo, profundidade_medicao, umidade_solo, ph, materia_organica, textura, observacoes, id_area, id_estacao) VALUES
('2026-11-15', 24.5, 20.0, 31.0, 5.8, 3.2, 'Argilosa', 'Amostra pré-cobertura', 1, 2),
('2026-11-15', 25.1, 20.0, 29.5, 5.6, 2.9, 'Argilosa', NULL, 3, 2),
('2026-11-15', 23.8, 20.0, 34.2, 6.1, 3.8, 'Argilo-arenosa', NULL, 2, 1),
('2026-11-15', 24.0, 20.0, 27.0, 5.4, 2.4, 'Média', NULL, 4, 1),
('2026-11-15', 26.3, 10.0, 41.5, 6.4, 5.1, 'Orgânica', 'Horta didática', 6, NULL),
('2026-11-15', 25.2, 20.0, 30.2, 5.9, 3.0, 'Argilosa', 'Gleba F6', 10, 1);

-- 6 animais (lotados em áreas de pastagem/forragem)
INSERT INTO animal (id_animal, identificacao, especie, raca, sexo, data_nascimento, origem, situacao, observacoes, id_area, id_projeto, id_experimento) VALUES
(1, 'BR-0001', 'Bovino', 'Nelore', 'Fêmea', '2024-03-10', 'Nascido na fazenda', 'Ativo', NULL, 3, NULL, NULL),
(2, 'BR-0002', 'Bovino', 'Nelore', 'Macho', '2024-05-22', 'Nascido na fazenda', 'Ativo', NULL, 3, NULL, NULL),
(3, 'BR-0003', 'Bovino', 'Angus', 'Fêmea', '2023-11-02', 'Aquisição', 'Ativo', 'Matriz', 3, NULL, NULL),
(4, 'OV-0001', 'Ovino', 'Santa Inês', 'Fêmea', '2025-01-15', 'Nascido na fazenda', 'Ativo', NULL, 10, NULL, NULL),
(5, 'OV-0002', 'Ovino', 'Santa Inês', 'Macho', '2025-02-03', 'Nascido na fazenda', 'Ativo', NULL, 10, NULL, NULL),
(6, 'OV-0003', 'Ovino', 'Dorper', 'Macho', '2024-09-12', 'Aquisição', 'Vendido', 'Vendido em 10/2026', 10, NULL, NULL);

-- 10 registros de manejo
INSERT INTO manejo_animal (data_manejo, tipo, peso_kg, descricao, id_animal, id_responsavel) VALUES
('2026-10-01', 'Pesagem', 412.0, 'Pesagem inicial', 1, 3),
('2026-11-01', 'Pesagem', 431.5, 'Pesagem mensal', 1, 3),
('2026-10-01', 'Pesagem', 388.0, 'Pesagem inicial', 2, 3),
('2026-11-01', 'Pesagem', 409.0, 'Pesagem mensal', 2, 3),
('2026-10-10', 'Vacinação', NULL, 'Vacina contra febre aftosa', 1, 3),
('2026-10-10', 'Vacinação', NULL, 'Vacina contra febre aftosa', 3, 3),
('2026-11-05', 'Tratamento', NULL, 'Vermifugação', 4, 5),
('2026-11-05', 'Tratamento', NULL, 'Vermifugação', 5, 5),
('2026-11-20', 'Pesagem', 41.5, 'Pesagem', 4, 5),
('2026-11-20', 'Pesagem', 47.0, 'Pesagem', 5, 5);
