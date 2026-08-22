@echo off
REM ============================================================
REM  Backup de My Pocket RH Assistant (Enterprise 1X)
REM  Crea un ZIP del proyecto (sin .venv, __pycache__ ni el .bat
REM  con la clave API) en el Escritorio, con fecha y hora.
REM  Doble clic para ejecutar. (Archivo en ASCII puro: los emojis
REM  UTF-8 rompen el parser de cmd.exe.)
REM ============================================================
setlocal
chcp 437 >nul
cd /d "%~dp0"

REM Timestamp independiente del idioma (PowerShell)
for /f %%i in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmm"') do set MARCA=%%i
set NOMBRE=backup_NestorRH_%MARCA%
set DESTINO=%USERPROFILE%\Desktop\%NOMBRE%.zip

echo.
echo  [My Pocket RH Assistant] Creando copia de seguridad...
echo  Destino: %DESTINO%
echo  (Se excluyen .venv, __pycache__ y iniciar_web_con_llm.bat por seguridad de la clave)
echo.

REM Crear carpeta temporal y copiar el proyecto (sin lo excluido)
set TMP=backup_tmp
if exist %TMP% rmdir /s /q %TMP%
mkdir %TMP%
xcopy /e /i /q /y agente %TMP%\agente >nul
xcopy /e /i /q /y base_conocimientos %TMP%\base_conocimientos >nul
copy /y readme.md %TMP%\ >nul
copy /y verificar.py %TMP%\ >nul
copy /y requirements.txt %TMP%\ >nul

REM Comprimir con PowerShell
powershell -NoProfile -Command "Compress-Archive -Path '%TMP%\*' -DestinationPath '%DESTINO%' -Force"

REM Limpiar
rmdir /s /q %TMP%

if not exist "%DESTINO%" goto error
echo.
echo  [OK] Copia de seguridad creada: %DESTINO%
echo  [!] IMPORTANTE: guarda aparte el archivo iniciar_web_con_llm.bat
echo      (contiene la clave API) - NO se incluye en el ZIP.
goto fin

:error
echo.
echo  [ERROR] Fallo al crear el backup.

:fin
echo.
pause
