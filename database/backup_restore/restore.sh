#!/usr/bin/env bash
# =========================================================================
# RESTAURAÇÃO do banco fazenda_ufgd a partir de um backup .sql ou .sql.gz
# Uso:   ./restore.sh backups/fazenda_ufgd_20261130_020000.sql.gz
# ATENÇÃO: o conteúdo atual do banco é SUBSTITUÍDO pelo do backup
#          (o dump contém DROP TABLE IF EXISTS antes de cada CREATE TABLE).
# =========================================================================
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Uso: $0 <arquivo_de_backup.sql[.gz]>"; exit 1
fi
FILE="$1"
[ -f "$FILE" ] || { echo "Arquivo não encontrado: $FILE"; exit 1; }

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_NAME="${DB_NAME:-fazenda_ufgd}"
DB_PASSWORD="${DB_PASSWORD:-}"

# garante que o banco existe
MYSQL_PWD="$DB_PASSWORD" mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
  -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\` CHARACTER SET utf8mb4;"

if [[ "$FILE" == *.gz ]]; then
  gunzip -c "$FILE" | MYSQL_PWD="$DB_PASSWORD" mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" "$DB_NAME"
else
  MYSQL_PWD="$DB_PASSWORD" mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" "$DB_NAME" < "$FILE"
fi
echo "Restauração concluída a partir de: $FILE"
