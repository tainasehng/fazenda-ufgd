@echo off
REM ====================================================================
REM RESTAURACAO do banco fazenda_ufgd a partir de um arquivo .sql - Windows
REM Uso:  restore.bat caminho\fazenda_ufgd_AAAAMMDD_HHMMSS.sql
REM ATENCAO: substitui o conteudo atual do banco.
REM ====================================================================
if "%~1"=="" ( echo Uso: restore.bat arquivo_de_backup.sql & exit /b 1 )
if "%DB_HOST%"=="" set DB_HOST=127.0.0.1
if "%DB_PORT%"=="" set DB_PORT=3306
if "%DB_USER%"=="" set DB_USER=root
if "%DB_NAME%"=="" set DB_NAME=fazenda_ufgd

set MYSQL_PWD=%DB_PASSWORD%
mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% -e "CREATE DATABASE IF NOT EXISTS %DB_NAME% CHARACTER SET utf8mb4;"
mysql -h %DB_HOST% -P %DB_PORT% -u %DB_USER% %DB_NAME% < "%~1"
if errorlevel 1 ( echo Falha na restauracao & exit /b 1 )
echo Restauracao concluida a partir de: %~1
