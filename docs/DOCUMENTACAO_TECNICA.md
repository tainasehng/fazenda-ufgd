---
title: "Sistema de Gestão da Fazenda Experimental – UFGD"
subtitle: "Projeto de Banco de Dados – N2 (Implementação) – Documentação Técnica"
author: "Equipe: Mateus Renato Ibanhes do Nascimento; Tainá Nascimento Sehn Garcia"
date: "03/12/2026"
---

Disciplina: Projeto de Banco de Dados (Engenharia de Computação, UFGD) – Prof. Everton Castelão Tetila.

# 1. Visão geral

O sistema gerencia a Fazenda Experimental: áreas, estações meteorológicas, projetos de pesquisa e seus participantes, **experimentos e resultados científicos**, **animais e seu manejo**, culturas, atividades agrícolas, insumos e estoque (com lotes e validade), máquinas (uso e manutenção), solicitações de serviço e dados meteorológicos/de solo (associados às atividades e experimentos). Possui login com quatro perfis de acesso, relatórios e trilha de auditoria.

| Camada | Tecnologia |
|---|---|
| Banco de dados | MySQL 8.0.16+ (CHECK aplicado a partir desta versão); SQL em subconjunto portável |
| Backend | Python 3, Flask 3, PyMySQL, gunicorn/waitress |
| Frontend | SPA em JavaScript (módulos ES), HTML e CSS, sem etapa de build, servida pelo Flask |
| Testes | pytest (77 testes; usam SQLite apenas como banco descartável de teste) |
| Implantação | Docker Compose (local) ou Render + TiDB Cloud (nuvem) |

# 2. Arquitetura

```
Navegador (SPA)  --HTTP/JSON-->  Flask (API REST)  --PyMySQL-->  MySQL 8
   frontend/                       backend/app/                  database/
```

Organização do repositório:

| Caminho | Conteúdo |
|---|---|
| `database/01_schema.sql` | DDL completo (24 tabelas, restrições, 19 índices, 5 views) |
| `database/02_seed.sql` | Carga de dados coerentes (gerada por `tools/gen_seed.py`) |
| `database/03_consultas.sql` | 13 consultas de validação, EXPLAIN e testes de integridade |
| `database/backup_restore/` | Scripts de backup e restauração (`.sh` e `.bat`) |
| `backend/app/` | `config.py`, `db.py`, `errors.py`, `meta.py`, `crud.py`, `hooks.py`, `auth.py`, `insights.py`, `__init__.py` |
| `backend/manage.py` | `check`, `init-db [--no-seed]`, `reset-db --yes` |
| `backend/tests/` | Suíte de testes automatizados |
| `frontend/` | `index.html`, `js/`, `css/` |
| `docs/` | Esta documentação, roteiro do vídeo, imagens |

**Projeto orientado a metadados.** `meta.py` registra cada entidade (tabela, colunas, tipos, validações, chaves estrangeiras, filhos em relações mestre-detalhe e permissões por perfil). Dele derivam a API CRUD genérica e os formulários/tabelas do frontend. As **regras de negócio** ficam em `hooks.py` e executam na **mesma transação** da operação: qualquer erro causa *rollback* completo.

# 3. Modelo de dados

Diagrama do modelo físico gerado a partir do esquema real:

![Modelo físico](img/modelo_fisico.png)

## 3.1 Tabelas

| Tabela | Descrição |
|---|---|
| usuario | Usuários do sistema; perfil de acesso (Administrador, Servidor técnico, Pesquisador, Estudante); senha com hash |
| area | Áreas/glebas da fazenda (tamanho em ha, tipo de solo, situação) e estação meteorológica de referência |
| estacao_meteorologica | Estações (lat/long DECIMAL, data de instalação, status) |
| projeto | Projetos de pesquisa/extensão, com coordenador (FK usuario) |
| participa | Usuário × Projeto (N:M) com função |
| projeto_utiliza_area | Projeto × Área (N:M) |
| cultura | Cultura plantada em uma área (safra, sistema de plantio, área cultivada) |
| experimento | Experimento científico de um projeto, conduzido em uma área (hipótese, delineamento, período, situação) |
| resultado_cientifico | Resultados de um experimento (medições, análises estatísticas, observações, publicações, relatórios) |
| atividade_agricola | Atividade em uma área/projeto, opcionalmente vinculada a um experimento |
| atividade_cultura | Atividade × Cultura (N:M) |
| colheita | Colheita de uma cultura em uma atividade; produtividade calculada |
| insumo | Catálogo de insumos e saldo atual (`qtde_disponivel`) |
| insumo_usado | Insumo consumido por atividade (PK própria, quantidade, data prevista) |
| movimentacao_estoque | Entradas/saídas por insumo, com lote e validade; imutável |
| maquina | Máquinas e implementos (situação, horas de uso) |
| uso_maquina | Uso de máquina em atividade (PK própria, horas, data prevista) |
| manutencao | Manutenções de máquinas |
| solicitacao_servico | Solicitações de usuários (área obrigatória; projeto e máquina opcionais) |
| dado_meteorologico | Leituras de uma estação |
| dado_solo | Análises de solo vinculadas a uma área (estação opcional) |
| animal | Animais da fazenda (identificação, espécie, raça, situação), lotados em uma área e opcionalmente ligados a projeto/experimento |
| manejo_animal | Pesagens, vacinações, tratamentos e demais manejos de um animal |
| auditoria | Registro de operações (somente leitura, administrador) |

Views: `vw_estoque_insumo`, `vw_producao_cultura`, `vw_consumo_insumo`, `vw_clima_atividade`, `vw_clima_experimento`.

## 3.2 Cardinalidades e obrigatoriedade

| Relacionamento | Cardinalidade | Participação |
|---|---|---|
| Usuário coordena Projeto | 1:N | Projeto: total (coordenador obrigatório); Usuário: parcial |
| Usuário participa de Projeto | N:M (`participa`) | Parcial em ambos |
| Projeto utiliza Área | N:M (`projeto_utiliza_area`) | Parcial em ambos |
| Área possui Cultura | 1:N | Cultura: total (área obrigatória); Área: parcial |
| Área sedia Atividade | 1:N | Atividade: total |
| Projeto tem Atividade | 1:N | Atividade: total |
| Atividade envolve Cultura | N:M (`atividade_cultura`) | Parcial; a cultura deve pertencer à área da atividade |
| Atividade gera Colheita (de uma Cultura) | 1:N | Colheita: total |
| Atividade usa Insumo | N:M (`insumo_usado`) | Parcial |
| Insumo tem Movimentações | 1:N | Movimentação: total |
| Atividade usa Máquina | N:M (`uso_maquina`) | Parcial |
| Máquina tem Manutenções | 1:N | Manutenção: total |
| Estação gera Dados meteorológicos | 1:N | Dado: total |
| Área tem Dados de solo | 1:N | Dado: total (área); estação: opcional |
| Solicitação refere-se a Área | N:1 | Total (área obrigatória) |
| Solicitação refere-se a Projeto / Máquina | N:1 | Opcional |
| Usuário solicita Solicitação | 1:N | Total |
| Projeto tem Experimento | 1:N | Experimento: total; a área deve ser uma das áreas do projeto |
| Área sedia Experimento | 1:N | Experimento: total |
| Experimento tem Resultados científicos | 1:N | Resultado: total |
| Experimento envolve Atividades | 1:N | Atividade: parcial (`id_experimento` opcional) |
| Área abriga Animais | 1:N | Animal: total |
| Projeto / Experimento utilizam Animais | 1:N | Animal: parcial (opcionais) |
| Animal recebe Manejos | 1:N | Manejo: total |
| Estação é referência de Áreas | 1:N | Área: parcial (`id_estacao` opcional) |

# 4. Correções feitas após a N1 (anotações do professor)

Cada observação feita pelo professor na primeira entrega e como foi tratada.

## 4.1 Script SQL

| Anotação | Tratamento |
|---|---|
| Tabelas/associações faltando | Esquema completo com 24 tabelas, incluindo `atividade_cultura`, `movimentacao_estoque`, `uso_maquina`, `insumo_usado`, `experimento`, `resultado_cientifico`, `animal`, `manejo_animal` e `auditoria` |
| Sem dados de Estação Meteorológica | 3 estações e 26 leituras na carga (inclui leituras nas datas das atividades e experimentos) |
| Dados de teste inconsistentes | Carga regenerada: atividade de "Calagem" com KCl renomeada para "Adubação de Base"; projetos, áreas e culturas coerentes; gleba "Descanso" que tinha cultura passou a "Em uso"; atividade de irrigação sem fungicida; saldos de estoque = entradas − saídas (verificado) |
| Faltavam restrições de integridade | 45 CHECK, 8 UNIQUE, 46 FK com regras ON DELETE, NOT NULL e DEFAULT |
| Backup/restauração não demonstrado | Scripts `backup`/`restore` (sh e bat) e procedimento na seção 9; demonstração no vídeo |

## 4.2 Modelo lógico

| Anotação | Tratamento |
|---|---|
| Relação Envolve Cultura deveria ser N:M | Tabela `atividade_cultura` |
| Solicitação sem vínculo com máquina | `solicitacao_servico.id_maquina` (opcional) |
| Datas previstas e PK composta problemática em uso de máquina/insumo | PK substituta própria e coluna `data_prevista` em `uso_maquina` e `insumo_usado` |
| Dado de solo ligado à estação | `dado_solo.id_area` (obrigatório); estação opcional |
| Faltavam sistema de plantio e data de instalação | `cultura.sistema_plantio`, `cultura.safra`, `estacao_meteorologica.data_instalacao` e `status` |
| Redundâncias (Atividade×InsumoUsado, Cultura×Colheita) | Removidos `qtde_insumo`/`id_cultura` de atividade e os campos de colheita de cultura |
| Normalização até 3FN não apresentada | Seção 5 |

## 4.3 Diagrama Entidade-Relacionamento (conceitual)

O modelo físico foi corrigido e o DER deve refletir as mesmas decisões. Pontos apontados e a decisão correspondente:

| Anotação | Decisão incorporada |
|---|---|
| Atributos de Projeto soltos; `id_projeto` indevido em Usuário | Atributos ligados à entidade Projeto; a associação Usuário–Projeto é a N:M `participa` e a coordenação é `projeto.id_coordenador` |
| Chave primária deve ser sublinhada | Notação a aplicar no DER |
| Coordena ligada ao status do usuário | Status pertence somente ao Usuário |
| Atributos de Máquina ligados ao relacionamento Possui | Atributos pertencem à entidade Máquina |
| Mistura de modelagem conceitual e lógica (FKs no DER) | DER sem FKs; FKs aparecem apenas no modelo lógico/físico |
| Cardinalidades de Utiliza invertidas | Uma atividade possui vários registros de uso (1:N → `uso_maquina`, `insumo_usado`) |
| Usa deveria ser 1:N | Ver linha anterior |
| Faltava cardinalidade do lado Usuário em Coordena e em Possui | Tabela 3.2 |
| Ramo ambíguo em Participa | N:M com atributo `funcao` |
| Participação total/parcial não indicada | Tabela 3.2 |
| Dado de solo sem relação com Área | `dado_solo.id_area` |
| Cultura mistura cadastro e ciclos de plantio | Coluna `safra` identifica o ciclo; produção em `colheita` |

## 4.4 Requisitos e itens do DER

| Anotação | Situação |
|---|---|
| Faltam experimentos, resultados científicos e animais | **Implementado:** tabelas `experimento`, `resultado_cientifico`, `animal` e `manejo_animal`, com telas, API, regras e carga de dados (seção 7B) |
| Sobreposição cultura/plantio/produção/colheita | Separados: `cultura` (plantio), `colheita` (produção) |
| Movimentações com lotes e validades diferentes | `movimentacao_estoque` (lote e validade nas entradas) |
| Quantidade de cada insumo por atividade | `insumo_usado` |
| Cardinalidades mínimas e participação obrigatória | NOT NULL + tabela 3.2 |
| Ambiguidade nas seções 3.8 e 7 sobre vínculo de solicitações com áreas/projetos | Premissa adotada: área obrigatória; projeto e máquina opcionais |
| Registro de uso de recursos | `uso_maquina` e `insumo_usado` |
| Preservar histórico | Movimentações imutáveis e tabela `auditoria` |
| Critérios para associar dados meteorológicos a atividades/experimentos | **Implementado:** cada área tem uma estação de referência (`area.id_estacao`); as views `vw_clima_atividade` (leituras da estação na data da atividade) e `vw_clima_experimento` (leituras durante o período do experimento) e dois relatórios aplicam o critério (seção 7B) |

# 5. Normalização (até 3FN)

**1FN.** Todos os atributos são atômicos; não há grupos repetitivos (relações N:M são tabelas próprias). Endereço e contato estão em colunas simples.

**2FN.** As tabelas de associação têm chave própria (`atividade_cultura`, `participa`, `projeto_utiliza_area` têm PK composta e nenhum atributo parcialmente dependente; `insumo_usado` e `uso_maquina` usam PK substituta e dependem totalmente dela).

**3FN.** Não há dependência transitiva entre atributos não-chave: dados do coordenador ficam em `usuario`; dados da área em `area`; os da estação em `estacao_meteorologica`. Os campos antes redundantes (`qtde_insumo` em atividade, campos de colheita em cultura) foram removidos.

**Desnormalizações controladas (decisão consciente, mantidas consistentes pelas regras de negócio, na mesma transação):**

| Atributo derivado | Origem | Motivo |
|---|---|---|
| `insumo.qtde_disponivel` | Σ entradas − Σ saídas | Consulta rápida de saldo e verificação atômica |
| `colheita.produtividade` | quantidade / área cultivada | Evita recálculo em relatórios |
| `maquina.horas_utilizacao` | Σ horas de `uso_maquina` | Controle de manutenção |
| datas de última/próxima manutenção em `maquina` | `manutencao` | Consulta rápida |

A consulta 9 de `03_consultas.sql` confere saldo × movimentações. Observações: `maquina.historico_manutencao` é redundante com a tabela `manutencao`; campos de parceiros e financiadores de projeto são texto livre (possível melhoria: tabela própria).

# 6. Restrições de integridade

- **Chaves:** PK em todas as tabelas; 8 UNIQUE (CPF, e-mail, login, identificação do animal, título do experimento por projeto etc.).
- **Referencial:** 46 FKs; ON DELETE RESTRICT onde o histórico deve ser preservado (ex.: coordenador, insumo com movimentação) e CASCADE nas tabelas filhas de composição.
- **Domínio:** 45 CHECK (valores positivos, datas coerentes, listas de valores permitidos) e NOT NULL/DEFAULT.
- **Mensagens amigáveis:** erros do banco (CHECK 3819, UNIQUE 1062, FK 1451/1452) são traduzidos para mensagens claras na API.
- **Testes de integridade:** comentados no fim de `03_consultas.sql` (cada comando deve falhar).

## 6.1 Índices (19)

`idx_usuario_nome`, `idx_projeto_titulo`, `idx_projeto_situacao`, `idx_cultura_nome`, `idx_insumo_nome`, `idx_atividade_data`, `idx_atividade_projeto`, `idx_atividade_area`, `idx_colheita_cultura_data`, `idx_mov_insumo_data`, `idx_manutencao_maquina_data`, `idx_solicitacao_situacao`, `idx_meteo_estacao_data`, `idx_solo_area_data`, `idx_experimento_projeto`, `idx_resultado_experimento`, `idx_animal_area`, `idx_manejo_animal_data`, `idx_auditoria_data`. O uso do índice por período é demonstrado com `EXPLAIN` na consulta final de `03_consultas.sql`.

# 7. Regras de negócio (integração da lógica principal)

| Entidade | Regra |
|---|---|
| Insumo usado | Registrar consumo baixa o estoque de forma atômica (`UPDATE ... WHERE qtde_disponivel >= x`); se insuficiente, a operação é recusada. Gera movimentação de saída. Alterar ou excluir faz o estorno/ajuste |
| Movimentação | Entrada soma saldo e registra lote/validade; saída consome. Movimentações são imutáveis |
| Uso de máquina | Acumula `horas_utilizacao`; recusa máquina que não esteja "Operacional" |
| Manutenção | Atualiza situação e datas da máquina |
| Atividade | Valida mudança de área; ao excluir, devolve estoque e horas (antes do CASCADE) |
| Atividade × Cultura | Cultura deve pertencer à área da atividade |
| Colheita | Cultura deve estar vinculada à atividade; calcula produtividade |
| Solicitação | Estudante só cria em seu nome, com situação "Aberta", e só edita/exclui enquanto "Aberta" |
| Usuário | Senha com hash (PBKDF2-SHA256); mínimo 6 caracteres; não pode inativar ou excluir a si mesmo; referências só a usuários ativos |
| Experimento | A área deve estar entre as áreas usadas pelo projeto; datas coerentes; projeto, área e período não mudam enquanto houver atividades vinculadas; não se exclui experimento com resultados (histórico preservado) |
| Resultado científico | Só em experimento em andamento ou concluído; data não anterior ao início; responsável é o usuário logado |
| Atividade × Experimento | Atividade vinculada deve ser do mesmo projeto e da mesma área, com data dentro do período do experimento |
| Animal | Identificação única; nascimento não futuro; ao informar o experimento, o projeto é herdado dele |
| Manejo | Só animais ativos; data não anterior ao nascimento; pesagem exige peso |
| Clima × atividade/experimento | Associação por estação de referência da área + data (atividade) ou período (experimento) |
| Autenticação | Token assinado (12 h); bloqueio de 60 s após 5 falhas de login |

## 7B. Experimentos, animais e clima associado

Itens que o professor apontou como ausentes na N1 e que foram implementados nesta entrega:

- **Experimentos e resultados científicos:** `experimento` (projeto, área, responsável, hipótese, delineamento, repetições, período e situação) e `resultado_cientifico` (medição, análise estatística, observação, publicação ou relatório). A atividade agrícola pode referenciar o experimento a que pertence.
- **Animais:** `animal` e `manejo_animal` (pesagens, vacinações, tratamentos). O relatório "Animais" calcula o ganho de peso entre a primeira e a última pesagem.
- **Critério de associação dos dados meteorológicos:** cada área possui uma estação de referência. Uma atividade é associada às leituras dessa estação **na data da atividade**; um experimento, às leituras **do período do experimento** (fim em aberto = data atual). Implementado nas views `vw_clima_atividade` e `vw_clima_experimento` e nos relatórios "Clima nas datas das atividades" e "Clima durante os experimentos".

# 8. API REST

Todas as rotas (exceto login e health) exigem `Authorization: Bearer <token>`.

| Método e rota | Função |
|---|---|
| GET `/api/health` | Verificação de saúde |
| POST `/api/auth/login` | Login (retorna token) |
| GET `/api/auth/me` | Usuário atual |
| POST `/api/auth/trocar-senha` | Troca de senha |
| GET `/api/meta` | Metadados das entidades conforme o perfil |
| GET `/api/lookup/<entidade>` | Opções para campos de chave estrangeira |
| GET `/api/dashboard` | Indicadores do painel |
| GET `/api/relatorios` e `/api/relatorios/<chave>` | Relatórios: consumo_insumos, estoque, producao, manutencao, atividades, clima, solicitacoes, clima_atividades, clima_experimentos, animais |
| GET/POST `/api/<entidade>` | Listar (busca `q`, filtros `f_<coluna>`, período `de`/`ate`, ordenação, paginação) / criar |
| GET/PUT/DELETE `/api/<entidade>/<pk>` | Consultar / alterar / excluir. Chaves compostas usam `a~b` (ex.: `8~1`) |

Entidades: usuario, area, estacao, projeto, participa, projeto_area, experimento, resultado, animal, manejo, cultura, atividade, atividade_cultura, colheita, insumo, insumo_usado, movimentacao (listar/obter/criar), maquina, uso_maquina, manutencao, solicitacao, dado_meteo, dado_solo, auditoria (leitura, admin).

# 9. Perfis e permissões

| Perfil | Escrita |
|---|---|
| Administrador | Tudo, incluindo usuários e auditoria |
| Servidor técnico | Área, estação, animal, manejo, cultura, atividade e filhos, colheita, insumo, movimentação, máquina, manutenção, uso de máquina, dados meteorológicos e de solo |
| Pesquisador | Projeto, participação, áreas do projeto, experimento, resultado científico, animal, manejo, cultura, atividade e filhos, colheita, dados meteorológicos e de solo, solicitação |
| Estudante | Somente leitura, exceto criar solicitação em seu próprio nome |

# 10. Instalação, configuração e execução

## 10.1 Local

Requisitos: Python 3.10+, MySQL 8.0.16+.

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cp .env.example .env                                    # ajustar credenciais
mysql -u root -p -e "CREATE DATABASE fazenda_ufgd CHARACTER SET utf8mb4"
python backend/manage.py init-db                        # esquema + carga
python backend/wsgi.py                                  # http://localhost:5000
```

Alternativa manual: `mysql -u root -p fazenda_ufgd < database/01_schema.sql` e depois `02_seed.sql`.

Variáveis (`.env` ou ambiente): `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_SSL`, `DB_SSL_CA`, `SECRET_KEY`, `PORT`; ou `DATABASE_URL=mysql://usuario:senha@host:3306/banco`.

## 10.2 Docker

```bash
docker compose up --build        # sobe MySQL (com esquema e carga) e a aplicação em http://localhost:5000
```

## 10.3 Credenciais de acesso

Senha de todos os usuários da carga: **`senha123`**.

| Login | Perfil |
|---|---|
| carlosm, marcosv | Administrador |
| joaop, robertos, patriciaa | Servidor técnico |
| marianas, anas, fernandal | Pesquisador |
| lucaso, julianac | Estudante |

# 11. Testes, backup e implantação

## 11.1 Testes automatizados

```bash
pytest backend/tests
```

77 testes: autenticação e bloqueio, permissões por perfil, CRUD de todas as entidades, validações, UNIQUE/FK/CHECK, regras de estoque e máquinas, cultura/colheita, entidade de chave composta, experimentos/resultados/animais/manejo, associação clima × atividade/experimento, painel, relatórios, auditoria e entrega do frontend.

## 11.2 Backup e restauração

Scripts em `database/backup_restore/` (usam `mysqldump`/`mysql`; variáveis `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).

```bash
# backup (gera backups/fazenda_ufgd_AAAAMMDD_HHMMSS.sql.gz)
DB_PASSWORD=xxx ./database/backup_restore/backup.sh
# restauração
DB_PASSWORD=xxx ./database/backup_restore/restore.sh backups/fazenda_ufgd_AAAAMMDD_HHMMSS.sql.gz
```

No Windows: `backup.bat` e `restore.bat`. Agendamento diário com cron, exemplo: `0 2 * * * DB_PASSWORD=xxx /caminho/backup.sh`. O backup usa `--single-transaction` (cópia consistente sem bloquear tabelas InnoDB).

Roteiro de demonstração: (1) `SELECT COUNT(*) FROM area;` (2) executar o backup; (3) `DELETE FROM atividade_agricola;` (ou apagar dados de teste); (4) conferir a perda; (5) restaurar; (6) conferir que os dados voltaram.

## 11.3 Implantação (Render + TiDB Cloud)

1. Criar cluster gratuito no TiDB Cloud (compatível com MySQL, TLS obrigatório) e um banco `fazenda_ufgd`; anotar host, porta, usuário e senha.
2. Executar localmente, apontando para o banco em nuvem: `DATABASE_URL=mysql://usuario:senha@host:4000/fazenda_ufgd DB_SSL=true python backend/manage.py init-db`.
3. Publicar o repositório no GitHub e criar um Web Service no Render a partir do `render.yaml` (ou manualmente: build `pip install -r backend/requirements.txt`; start `gunicorn --chdir backend wsgi:app --bind 0.0.0.0:$PORT`).
4. Definir as variáveis `DATABASE_URL`, `DB_SSL=true` e `SECRET_KEY`.
5. Conferir `https://<app>.onrender.com/api/health` e fazer login.

Ressalvas: o plano gratuito do Render hiberna após inatividade (a primeira requisição demora); o TiDB aceita a sintaxe usada, mas CHECK e demais recursos devem ser conferidos no ambiente real. A URL pública da implantação deve ser informada na entrega: **[preencher]**.

# 12. Limitações e itens em aberto

- Os testes automatizados rodam em SQLite (tradutor de SQL); a validação em MySQL real (incluindo as consultas 2, 3 e 11 de `03_consultas.sql`, que usam funções/sintaxe do MySQL) deve ser feita no ambiente de execução.
- `solicitacao_servico.id_responsavel` é opcional (solicitação pode ainda não ter responsável).
- Premissa adotada: solicitação–máquina é N:1 opcional.
- Experimentos: modelados com delineamento e repetições como atributos; não há tabela de tratamentos/parcelas (possível evolução).
- Animais: manejo registra pesagem, vacinação, tratamento, alimentação e observação; não há controle de genealogia.

# 13. Telas do sistema

![Login](img/01_login.png)

![Painel](img/02_painel.png)

![Lista de áreas](img/03_lista_areas.png)

![Validação de formulário](img/04_form_validacao.png)

![Detalhe de atividade (mestre-detalhe)](img/05_detalhe_atividade.png)

![Regra de estoque insuficiente](img/06_estoque_insuficiente.png)

![Detalhe de insumo](img/07_detalhe_insumo.png)

![Relatório](img/08_relatorio.png)

![Máquinas](img/09_maquinas.png)

![Layout responsivo](img/10_mobile.png)

![Detalhe de experimento (resultados, atividades e animais)](img/11_detalhe_experimento.png)

![Animais](img/12_animais.png)

![Detalhe de animal e manejo](img/13_detalhe_animal.png)

![Relatório de clima durante os experimentos](img/14_relatorio_clima_experimento.png)
