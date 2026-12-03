#!/usr/bin/env bash
# =========================================================================
# BACKUP do banco fazenda_ufgd (MySQL) com mysqldump
# Uso:   ./backup.sh                       (usa variáveis de ambiente abaixo)
#        DB_USER=root DB_PASSWORD=xxx ./backup.sh
# Gera:  backups/fazenda_ufgd_AAAAMMDD_HHMMSS.sql.gz
# Agendar diariamente (RNF06), exemplo com cron (todo dia às 02:00):
#   0 2 * * * DB_PASSWORD=xxx /caminho/database/backup_restore/backup.sh
# =========================================================================
set -euo pipefail

DB_HOST="${DB_HOST:-127.0.0.1}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_NAME="${DB_NAME:-fazenda_ufgd}"
DB_PASSWORD="${DB_PASSWORD:-}"
OUT_DIR="${OUT_DIR:-$(dirname "$0")/backups}"

mkdir -p "$OUT_DIR"
STAMP="$(date +%Y%m%d_%H%M%S)"
FILE="$OUT_DIR/${DB_NAME}_${STAMP}.sql.gz"

# --single-transaction : cópia consistente sem travar tabelas InnoDB
# --routines --triggers: inclui procedimentos e gatilhos (se existirem)
MYSQL_PWD="$DB_PASSWORD" mysqldump -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" \
  --single-transaction --routines --triggers --default-character-set=utf8mb4 \
  "$DB_NAME" | gzip > "$FILE"

echo "Backup gerado: $FILE ($(du -h "$FILE" | cut -f1))"
