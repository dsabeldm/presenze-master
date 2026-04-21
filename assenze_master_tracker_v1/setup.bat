@echo off
REM =========================================================
REM  Setup iniziale: crea virtual environment e installa dep.
REM  Esegui questo file UNA SOLA VOLTA al primo utilizzo.
REM =========================================================
setlocal

cd /d "%~dp0"

echo.
echo [1/3] Verifica Python...
python --version
if errorlevel 1 (
    echo.
    echo ERRORE: Python non trovato. Installa Python 3.11+ da https://www.python.org/downloads/
    echo        e assicurati di spuntare "Add Python to PATH" durante l'installazione.
    pause
    exit /b 1
)

echo.
echo [2/3] Creazione virtual environment in .venv ...
if not exist ".venv" (
    python -m venv .venv
    if errorlevel 1 (
        echo ERRORE: impossibile creare il virtual environment.
        pause
        exit /b 1
    )
) else (
    echo Virtual environment gia' presente, salto.
)

echo.
echo [3/3] Installazione dipendenze...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERRORE: installazione dipendenze fallita.
    pause
    exit /b 1
)

echo.
echo =========================================================
echo  Setup completato. Ora puoi avviare l'app con avvia.bat
echo =========================================================
pause
endlocal
