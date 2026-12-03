-- =========================================================================
-- 03_consultas.sql : consultas de teste e validação (MySQL 8)
-- Executar depois de 01_schema.sql e 02_seed.sql
--   mysql -u root -p fazenda_ufgd < database/03_consultas.sql
-- =========================================================================

-- Consulta 1: Projetos em andamento e seus coordenadores (JOIN 2 tabelas)
SELECT p.titulo AS 'Nome do Projeto', p.tipo_projeto AS 'Categoria',
       p.situacao AS 'Status', u.nome_completo AS 'Coordenador Responsável'
FROM projeto p
INNER JOIN usuario u ON p.id_coordenador = u.id_usuario
WHERE p.situacao = 'Em andamento'
ORDER BY p.titulo;

-- Consulta 2: Controle de estoque com situação (JOIN + view)
SELECT e.nome AS 'Insumo', e.categoria AS 'Categoria',
       CONCAT(e.qtde_disponivel, ' ', e.unidade_medida) AS 'Estoque Atual',
       e.estoque_minimo AS 'Mínimo', e.situacao_estoque AS 'Situação',
       u.nome_completo AS 'Responsável'
FROM vw_estoque_insumo e
INNER JOIN insumo i ON i.id_insumo = e.id_insumo
INNER JOIN usuario u ON u.id_usuario = i.id_responsavel
ORDER BY e.nome;

-- Consulta 3: Atividades, áreas, culturas (N:M) e insumos aplicados (JOIN 6 tabelas)
SELECT a.tipo_atividade AS 'Atividade', DATE_FORMAT(a.data_atividade, '%d/%m/%Y') AS 'Data',
       ar.nome_identificacao AS 'Área', c.nome_cultura AS 'Cultura',
       i.nome AS 'Insumo Aplicado', iu.qtde_utilizada AS 'Quantidade'
FROM atividade_agricola a
INNER JOIN area ar ON a.id_area = ar.id_area
INNER JOIN atividade_cultura ac ON ac.id_atividade = a.id_atividade
INNER JOIN cultura c ON c.id_cultura = ac.id_cultura
INNER JOIN insumo_usado iu ON iu.id_atividade = a.id_atividade
INNER JOIN insumo i ON i.id_insumo = iu.id_insumo
ORDER BY a.data_atividade, a.id_atividade;

-- Consulta 4: Consumo total de insumos por projeto (GROUP BY + view)
SELECT projeto AS 'Projeto', insumo AS 'Insumo', unidade_medida AS 'Unidade',
       SUM(qtde_utilizada) AS 'Total Consumido'
FROM vw_consumo_insumo
GROUP BY projeto, insumo, unidade_medida
ORDER BY projeto, insumo;

-- Consulta 5: Produção por cultura (view com LEFT JOIN, só quem já colheu)
SELECT nome_cultura AS 'Cultura', variedade AS 'Variedade', area AS 'Área',
       qtde_colheitas AS 'Colheitas', total_produzido AS 'Total', unidade_medida AS 'Unidade'
FROM vw_producao_cultura
WHERE qtde_colheitas > 0
ORDER BY nome_cultura;

-- Consulta 6: Custo de manutenção e horas de uso por máquina (GROUP BY + HAVING)
SELECT m.nome AS 'Máquina', COUNT(mt.id_manutencao) AS 'Manutenções',
       SUM(mt.custo) AS 'Custo Total', m.horas_utilizacao AS 'Horas de Uso'
FROM maquina m
INNER JOIN manutencao mt ON mt.id_maquina = m.id_maquina
GROUP BY m.id_maquina, m.nome, m.horas_utilizacao
HAVING SUM(mt.custo) > 0
ORDER BY SUM(mt.custo) DESC;

-- Consulta 7: Insumos que NUNCA foram usados em atividades (subconsulta NOT EXISTS)
SELECT i.nome AS 'Insumo sem uso', i.qtde_disponivel AS 'Saldo'
FROM insumo i
WHERE NOT EXISTS (SELECT 1 FROM insumo_usado iu WHERE iu.id_insumo = i.id_insumo);

-- Consulta 8: Resumo meteorológico por estação (agregações)
SELECT e.identificacao AS 'Estação', COUNT(*) AS 'Leituras',
       ROUND(AVG(d.temperatura), 1) AS 'Temp. média (°C)',
       ROUND(SUM(d.precipitacao), 1) AS 'Chuva total (mm)'
FROM dado_meteorologico d
INNER JOIN estacao_meteorologica e ON e.id_estacao = d.id_estacao
GROUP BY e.id_estacao, e.identificacao;

-- Consulta 9: Conferência de integridade do estoque (saldo x movimentações)
SELECT i.nome AS 'Insumo', i.qtde_disponivel AS 'Saldo cadastrado',
       COALESCE(SUM(CASE WHEN m.tipo = 'Entrada' THEN m.quantidade ELSE -m.quantidade END), 0) AS 'Saldo por movimentações'
FROM insumo i
LEFT JOIN movimentacao_estoque m ON m.id_insumo = i.id_insumo
GROUP BY i.id_insumo, i.nome, i.qtde_disponivel;

-- Consulta 10: Experimentos com projeto, área, responsável e quantidade de resultados (JOIN + LEFT JOIN + GROUP BY)
SELECT x.titulo AS 'Experimento', p.titulo AS 'Projeto', a.nome_identificacao AS 'Área',
       u.nome_completo AS 'Responsável', x.situacao AS 'Situação', COUNT(r.id_resultado) AS 'Resultados'
FROM experimento x
JOIN projeto p ON p.id_projeto = x.id_projeto
JOIN area a ON a.id_area = x.id_area
JOIN usuario u ON u.id_usuario = x.id_responsavel
LEFT JOIN resultado_cientifico r ON r.id_experimento = x.id_experimento
GROUP BY x.id_experimento, x.titulo, p.titulo, a.nome_identificacao, u.nome_completo, x.situacao
ORDER BY x.data_inicio;

-- Consulta 11: Ganho de peso dos animais entre a primeira e a última pesagem (subconsultas correlacionadas)
SELECT an.identificacao AS 'Animal', an.especie AS 'Espécie',
       (SELECT m.peso_kg FROM manejo_animal m WHERE m.id_animal = an.id_animal AND m.tipo = 'Pesagem'
         ORDER BY m.data_manejo ASC LIMIT 1)  AS 'Peso inicial (kg)',
       (SELECT m.peso_kg FROM manejo_animal m WHERE m.id_animal = an.id_animal AND m.tipo = 'Pesagem'
         ORDER BY m.data_manejo DESC LIMIT 1) AS 'Peso atual (kg)'
FROM animal an
WHERE EXISTS (SELECT 1 FROM manejo_animal m WHERE m.id_animal = an.id_animal AND m.tipo = 'Pesagem')
ORDER BY an.identificacao;

-- Consulta 12: Clima nas datas das atividades (view: atividade x área x estação de referência x leituras)
SELECT data_atividade AS 'Data', tipo_atividade AS 'Atividade', area AS 'Área', estacao AS 'Estação',
       leituras AS 'Leituras', ROUND(temp_media, 1) AS 'Temp. média', ROUND(chuva_total, 1) AS 'Chuva (mm)'
FROM vw_clima_atividade
ORDER BY data_atividade;

-- Consulta 13: Clima durante cada experimento (view com período do experimento)
SELECT titulo AS 'Experimento', area AS 'Área', estacao AS 'Estação', leituras AS 'Leituras',
       ROUND(temp_media, 1) AS 'Temp. média', ROUND(temp_max, 1) AS 'Máx', ROUND(chuva_total, 1) AS 'Chuva (mm)'
FROM vw_clima_experimento
ORDER BY data_inicio;

-- -------------------------------------------------------------------------
-- Demonstração de uso de índice (análise de desempenho - MySQL):
--   EXPLAIN mostra se o índice idx_atividade_data é usado na busca por período.
-- -------------------------------------------------------------------------
EXPLAIN SELECT * FROM atividade_agricola
WHERE data_atividade BETWEEN '2026-10-01' AND '2026-10-31';

-- -------------------------------------------------------------------------
-- Testes das restrições de integridade (cada comando abaixo DEVE falhar):
-- -------------------------------------------------------------------------
-- INSERT INTO area (nome_identificacao, tamanho_ha) VALUES ('Gleba Teste', -5);          -- CHECK tamanho_ha > 0
-- INSERT INTO usuario (nome_completo,cpf,email,login,senha) VALUES ('X','11122233344','x@x.com','x','x'); -- UNIQUE cpf
-- INSERT INTO cultura (nome_cultura,area_cultivada,id_area) VALUES ('Soja',1,999);        -- FK id_area inexistente
-- DELETE FROM usuario WHERE id_usuario = 1;                                               -- FK RESTRICT (coordena projeto)
-- UPDATE insumo SET qtde_disponivel = -1 WHERE id_insumo = 1;                             -- CHECK >= 0
