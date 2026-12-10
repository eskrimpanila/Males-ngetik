@echo off
setlocal
cd /d "%~dp0"

echo [1/5] Menutup aplikasi jika masih berjalan...
taskkill /f /im "Males Ngetik.exe" >nul 2>&1
taskkill /f /im PrivateDictation.exe >nul 2>&1
taskkill /f /im llama-server.exe >nul 2>&1
ping -n 2 127.0.0.1 >nul

echo [2/5] Mem-backup llama_bin, models, dan config.json jika sudah ada...
if exist "_backup_data" rmdir /s /q "_backup_data"
mkdir "_backup_data"
if exist "dist\Males Ngetik\llama_bin" (
    xcopy /e /i /y "dist\Males Ngetik\llama_bin" "_backup_data\llama_bin\" >nul
) else if exist "dist\PrivateDictation\llama_bin" (
    xcopy /e /i /y "dist\PrivateDictation\llama_bin" "_backup_data\llama_bin\" >nul
)
if exist "dist\Males Ngetik\models" (
    xcopy /e /i /y "dist\Males Ngetik\models" "_backup_data\models\" >nul
) else if exist "dist\PrivateDictation\models" (
    xcopy /e /i /y "dist\PrivateDictation\models" "_backup_data\models\" >nul
)
if exist "dist\Males Ngetik\config.json" (
    copy /y "dist\Males Ngetik\config.json" "_backup_data\config.json" >nul
) else if exist "dist\PrivateDictation\config.json" (
    copy /y "dist\PrivateDictation\config.json" "_backup_data\config.json" >nul
)

echo [3/5] Menyiapkan environment dan mem-build Males Ngetik.exe...
if not exist "venv" (
    python -m venv venv
    if errorlevel 1 goto :build_fail
)
call venv\Scripts\activate.bat
pip install -r requirements.txt
if errorlevel 1 goto :build_fail
pyinstaller --noconfirm --noconsole --onedir --noupx --name "Males Ngetik" --icon "app_icon.ico" --version-file "version_info.txt" ^
  --collect-all faster_whisper --collect-all ctranslate2 --collect-all onnxruntime ^
  --collect-all av --collect-all sounddevice --hidden-import pystray._win32 --hidden-import game_glossary app.py
if errorlevel 1 goto :build_fail
if not exist "dist\Males Ngetik\Males Ngetik.exe" goto :build_fail

echo [4/5] Menyalin DLL CUDA (cublas/cudnn) ke dist\Males Ngetik\cuda_dlls...
mkdir "dist\Males Ngetik\cuda_dlls" 2>nul
for /d %%D in ("venv\Lib\site-packages\nvidia\*") do (
    if exist "%%D\bin" xcopy /y /q "%%D\bin\*.dll" "dist\Males Ngetik\cuda_dlls\" >nul
)

echo [5/5] Mengembalikan llama_bin, models, dan config.json...
if exist "_backup_data\llama_bin" (
    xcopy /e /i /y "_backup_data\llama_bin" "dist\Males Ngetik\llama_bin\" >nul
) else (
    if not exist "dist\Males Ngetik\llama_bin" mkdir "dist\Males Ngetik\llama_bin"
)
if exist "_backup_data\models" xcopy /e /i /y "_backup_data\models" "dist\Males Ngetik\models\" >nul
if exist "_backup_data\config.json" copy /y "_backup_data\config.json" "dist\Males Ngetik\config.json" >nul
rmdir /s /q "_backup_data"
if exist "dist\PrivateDictation" rmdir /s /q "dist\PrivateDictation"

echo.
echo ========================================================
echo SELESAI! File .exe ada di: dist\Males Ngetik\Males Ngetik.exe
echo Kalau ada masalah, baca: dist\Males Ngetik\dictation.log
echo ========================================================
if not "%NO_PAUSE%"=="1" pause
endlocal
exit /b 0

:build_fail
echo.
echo [ERROR] Build gagal! Backup data tetap aman di folder "_backup_data".
if not "%NO_PAUSE%"=="1" pause
endlocal
exit /b 1
