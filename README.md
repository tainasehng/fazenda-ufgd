# Sistema de Gestão da Fazenda Experimental – UFGD (Projeto de Banco de Dados, N2)

Aplicação web (Flask + MySQL 8 + frontend SPA em JavaScript puro) para gestão de áreas, projetos, experimentos e resultados científicos, animais e manejo, culturas, atividades, insumos/estoque, máquinas, solicitações e dados meteorológicos/solo (associados a atividades e experimentos).

## Acesso à aplicação implantada
- **URL:** _[preencher com o link do Render antes da entrega]_
- Login de teste: `marianas` / `senha123` (pesquisador) ou `carlosm` / `senha123` (administrador)
- Vídeo de apresentação: _[preencher com o link]_

## Estrutura (camadas)
- `database/` – `01_schema.sql` (DDL), `02_seed.sql` (carga), `03_consultas.sql`, `backup_restore/`
- `backend/` – API Flask (`app/`), `manage.py`, `wsgi.py`, `tests/`
- `frontend/` – interface (SPA em JavaScript puro), servida pelo próprio Flask
- Camadas do backend: rotas e servidor (`app/__init__.py`), acesso ao banco (`db.py`), CRUD genérico (`crud.py`), regras de negócio (`hooks.py`), autenticação (`auth.py`), relatórios (`insights.py`), metadados das entidades (`meta.py`)
- `docs/` – documentação técnica, roteiro do vídeo, imagens
- `tools/` – geradores de seed e diagrama

## Execução local
Requisitos: Python 3.10+ e MySQL 8.0.16+.
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cp .env.example .env                                  # ajuste usuário/senha do MySQL
mysql -u root -p -e "CREATE DATABASE fazenda_ufgd CHARACTER SET utf8mb4"
python backend/manage.py init-db                      # cria tabelas e carrega dados
python backend/wsgi.py                                # http://localhost:5000
```
`python backend/manage.py reset-db --yes` recria tudo do zero. `--no-seed` cria só o esquema.

## Docker
```bash
docker compose up --build     # http://localhost:5000
```

## Credenciais (senha de todos: `senha123`)
| Usuário | Perfil |
|---|---|
| carlosm | Administrador |
| joaop | Servidor técnico |
| marianas | Pesquisador |
| lucaso | Estudante |

(Há 10 usuários na carga; veja a tabela `usuario`.)

## Operações CRUD
Todas as entidades (áreas, projetos, experimentos, resultados, animais, atividades, insumos, máquinas etc.) possuem inserir, consultar, alterar e excluir pela interface e pela API REST (`/api/<entidade>`), com relacionamentos entre tabelas (ex.: experimento → resultados científicos → atividades). Detalhes em `docs/DOCUMENTACAO_TECNICA.md`.

## Testes
```bash
pytest backend/tests        # 77 testes (usa SQLite em memória)
```

## Deploy
Render (aplicação) + TiDB Cloud ou outro MySQL: ver `docs/DOCUMENTACAO_TECNICA.md`, seção Deploy.
