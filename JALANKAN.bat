@echo off
chcp 65001 >nul
title Redeem Console - Peluncur Lokal
cd /d "%~dp0"

echo ============================================
echo  REDEEM CONSOLE - PELUNCUR LOKAL
echo ============================================
echo  Tanpa daemon, tanpa autostart.
echo  Gunakan hanya pada perangkat sendiri.
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python belum terpasang atau belum masuk PATH.
    echo Install Python 3.11, lalu centang "Add Python to PATH".
    pause
    exit /b 1
)

python -c "import requests, cryptography" >nul 2>nul
if errorlevel 1 (
    echo [*] Install dependency pertama kali...
    python -m pip install -q -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Gagal install dependency.
        pause
        exit /b 1
    )
    echo [*] Dependency siap.
)

:menu
cls
echo ============================================
echo  REDEEM CONSOLE - PELUNCUR LOKAL
echo ============================================
echo  1. Jalankan injeksi  (pilih durasi)
echo  2. Buka dashboard konsol
echo  3. Keluar
echo.
set "PILIH="
set /p "PILIH=Pilih [1/2/3]: "
if "%PILIH%"=="1" goto injeksi
if "%PILIH%"=="2" goto dashboard
if "%PILIH%"=="3" exit /b 0
goto menu

:injeksi
cls
echo --- JALANKAN INJEKSI ---
echo.
echo Cara cari SN perangkat:
echo   - Buka PowerShell, jalankan:
echo     Get-CimInstance Win32_BIOS
echo     lalu lihat kolom SerialNumber
echo   - atau lihat stiker/box perangkat / menu MyASUS
echo.
set "SN="
set /p "SN=Masukkan SN: "
if not defined SN (
    echo [ERROR] SN tidak boleh kosong.
    pause
    goto menu
)

set "MENIT="
set /p "MENIT=Durasi menit (default 10, 0 = sampai dihentikan manual): "
if not defined MENIT set "MENIT=10"
for /f "delims=0123456789" %%A in ("%MENIT%") do (
    echo [ERROR] Durasi harus berupa angka.
    pause
    goto menu
)
set /a DETIK=%MENIT%*60

echo.
echo Model bisa dikosongkan karena terdeteksi otomatis dari WMI.
set "MODEL="
set /p "MODEL=Model (kosongkan untuk auto): "

echo.
echo [*] Menjalankan injeksi selama %MENIT% menit...
echo [*] Tekan Ctrl+C untuk menghentikan lebih awal.
echo.
if defined MODEL (
    python auto_inject.py --sn "%SN%" --duration %DETIK% --launch --model-override "%MODEL%"
) else (
    python auto_inject.py --sn "%SN%" --duration %DETIK% --launch
)
echo.
echo [*] Injeksi selesai / dihentikan.
pause
goto menu

:dashboard
cls
echo [*] Menyalakan dashboard di jendela baru...
start "Redeem Console Dashboard" cmd /k "python myasus_dashboard.py --port 8765"
timeout /t 2 >nul
start "" http://127.0.0.1:8765
echo [*] Dashboard: http://127.0.0.1:8765
echo [*] CN diisi lewat halaman dashboard saat menebus.
pause
goto menu
