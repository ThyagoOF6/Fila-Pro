@echo off
REM ==========================================
REM   FilaPro - Iniciador Completo
REM   Inicia Backend + Frontend
REM ==========================================

echo.
echo ==========================================
echo   FilaPro - Sistema de Fila
echo   Iniciando Backend + Frontend
echo ==========================================
echo.

REM Obter diretório atual
setlocal enabledelayedexpansion
set SCRIPT_DIR=%~dp0

REM Verificar se estamos no diretório correto
if not exist "backend" (
    echo [ERRO] Pasta 'backend' nao encontrada
    echo Verifique se esta executando do diretorio raiz do projeto
    pause
    exit /b 1
)

if not exist "frontend" (
    echo [ERRO] Pasta 'frontend' nao encontrada
    echo Verifique se esta executando do diretorio raiz do projeto
    pause
    exit /b 1
)

REM Verificar Python
echo [1/4] Verificando Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado
    echo Instale Python de: https://www.python.org/
    pause
    exit /b 1
)
echo [OK] Python encontrado

REM Instalar dependências do backend se necessário
echo.
echo [2/4] Verificando dependencias...
if not exist "backend\venv" (
    if not exist "backend\.venv" (
        echo [AVISO] Dependencias nao encontradas, instalando...
        cd backend
        pip install -r requirements.txt >nul 2>&1
        cd ..
    )
)
echo [OK] Dependencias verificadas

REM Iniciar Backend
echo.
echo [3/4] Iniciando Backend (porta 5000)...
start "FilaPro - Backend" cmd /k "cd backend && python app.py"
timeout /t 3 /nobreak

REM Iniciar Frontend
echo.
echo [4/4] Iniciando Frontend (porta 8000)...
start "FilaPro - Frontend" cmd /k "cd frontend && python -m http.server 8000"

echo.
echo ==========================================
echo   SISTEMA INICIANDO!
echo ==========================================
echo.
echo Aguarde 5 segundos para que os servidores iniciem...
echo.
echo Acesse: http://localhost:8000
echo.
echo Pressione Ctrl+C em qualquer janela para parar
echo.
echo ==========================================
