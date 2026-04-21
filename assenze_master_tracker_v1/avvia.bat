@echo off
REM =========================================================
REM  Avvia l'applicazione Assenze Master Tracker.
REM  Doppio clic su questo file per lanciare il server.
REM  Chiudi questa finestra per fermare l'app.
REM =========================================================
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo.
    echo ERRORE: virtual environment non trovato.
    echo Esegui prima setup.bat per l'installazione iniziale.
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat

echo.
echo =========================================================
echo  Assenze Master Tracker
echo  Server in ascolto su http://127.0.0.1:5000
echo  Per fermare il server: chiudi questa finestra o Ctrl+C
echo =========================================================
echo.

python run.py

endlocal
