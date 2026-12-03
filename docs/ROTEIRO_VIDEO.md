# Roteiro do vídeo de apresentação final (N2) – 2 a 5 minutos

O professor pede um vídeo de **2 a 5 min** mostrando as operações **CRUD funcionando**. Alvo: ~4min30. Grave com a aplicação implantada (URL pública) e deixe tudo logado e preparado antes de gravar. Não leia o código; mostre o sistema funcionando.

Preparação: banco recém carregado (`python backend/manage.py reset-db --yes`), navegador em tela cheia, senha de todos `senha123`.

| Tempo | O que mostrar | O que falar |
|---|---|---|
| 0:00–0:20 | Tela de login → entrar como **marianas** (pesquisador) | Nome, disciplina e objetivo do sistema (Fazenda Experimental UFGD). URL no ar e credenciais no README |
| 0:20–0:40 | Pasta do repositório (backend, frontend, database, docs) e README | Estrutura em camadas, dependências e configuração do banco |
| 0:40–1:15 | **Consultar**: menu Experimentos → filtro/busca | Visualização integrada ao backend e ao MySQL |
| 1:15–2:00 | **Inserir**: criar um Experimento (ex.: "Teste de vídeo", projeto 1, área 1); mostrar também um erro de validação (área que não é do projeto) | Cadastro com validações e regras de negócio |
| 2:00–2:45 | **Relacionamento (3+ tabelas)**: abrir o experimento → registrar um Resultado científico e vincular uma Atividade; mostrar as seções filhas | Experimento, resultado e atividade relacionados (mestre-detalhe) |
| 2:45–3:15 | **Alterar**: editar o experimento (situação → Em andamento) | Alteração refletida na lista |
| 3:15–3:45 | **Excluir**: excluir o resultado/atividade criados; tentar excluir um experimento com resultados (bloqueado, histórico preservado) | Integridade referencial |
| 3:45–4:15 | Regra de estoque: em uma atividade, lançar insumo maior que o saldo (erro) e depois um valor válido (saldo baixa) | Lógica principal integrada ao banco |
| 4:15–4:40 | Relatório de clima durante os experimentos; sair e entrar como **lucaso** (só leitura) | Associação clima × experimento e permissões por perfil |
| 4:40–5:00 | Fechamento | Resumo e onde estão README, código e documentação |

O backup/restauração (apontado na N1) e o `pytest` (77 testes) ficam na documentação; se sobrar tempo, mostre o `pytest` em 10 s no final, sem passar de 5 min.
