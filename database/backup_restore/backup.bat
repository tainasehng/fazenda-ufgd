@echo off
REM ====================================================================
REM BACKUP do banco fazenda_ufgd (MySQL) - Windows
REM Uso:  backup.bat   (ajuste as variaveis abaixo ou defina-as antes)
REM Requer: mysqldump no PATH (pasta bin do MySQL)
REM ====================================================================
if "%DB_HOST%"=="" set DB_HOST=127.0.0.1
if "%DB_PORT%"=="" set DB_PORT=3306
if "%DB_USER%"=="" set DB_USER=root
if "%DB_NAME%"=="" set DB_NAME=fazenda_ufgd

if not exist "%~dp0backups" mkdir "%~dp0backups"
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set STAMP=%%i
set FILE=%~dp0backups\%DB_NAME%_%STAMP%.sql

set MYSQL_PWD=%DB_PASSWORD%
mysqldump -h %DB_HOST% -P %DB_PORT% -u %DB_USER% --single-transaction --routines --triggers --default-character-set=utf8mb4 --result-file="%FILE%" %DB_NAME%
if errorlevel 1 ( echo Falha no backup & exit /b 1 )
echo Backup gerado: %FILE%
