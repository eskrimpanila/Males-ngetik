@echo off
setlocal
cd /d "%~dp0"

echo [1/2] Memeriksa hasil build di dist\PrivateDictation...
if not exist "dist\PrivateDictation\PrivateDictation.exe" (
    echo Folder dist\PrivateDictation belum ada, menjalankan build_exe.bat dulu...
    set "NO_PAUSE=1"
    call build_exe.bat
    if errorlevel 1 exit /b 1
)

echo [2/2] Mencari Inno Setup 6 (ISCC.exe) dan membuat PrivateDictation-Setup.exe...
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    where iscc >nul 2>&1
    if not errorlevel 1 set "ISCC=iscc"
)

if not defined ISCC (
    echo [ERROR] Inno Setup 6 tidak ditemukan!
    echo Install dulu lewat PowerShell: winget install JRSoftware.InnoSetup
    exit /b 1
)

"%ISCC%" "installer.iss"
if errorlevel 1 (
    echo [ERROR] Gagal membuat installer!
    exit /b 1
)

echo.
echo ========================================================
echo SELESAI! Installer siap di: installer_output\PrivateDictation-Setup.exe
echo ========================================================
endlocal
