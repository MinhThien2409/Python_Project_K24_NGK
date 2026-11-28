@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo ============================================================
echo  CHAY 435 TEST CASE BAO CAO - ket qua ghi vao ket_qua_auto.xlsx
echo ============================================================
echo.
echo YeU cau: MySQL dang chay, pobbydb da seed. Khong can chay app rieng.
echo          (test dung Flask test_client; can Word de cap nhat muc luc v9).
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [LOI] Khong thay .venv\Scripts\python.exe
    pause
    exit /b 1
)

echo [0/3] Reset database test pobbydb_auto ...
".venv\Scripts\python.exe" auto_report_tests\setup_test_db.py
if errorlevel 1 (
    echo [LOI] Khong tao duoc DB test. Kiem tra MySQL.
    pause
    exit /b 1
)

echo.
echo [1/3] Chay test case bao cao ...
".venv\Scripts\python.exe" -m pytest auto_report_tests -o addopts="" -q -s
set RC=%ERRORLEVEL%

echo.
echo [2/3] Dong bo ket qua vao Word v9 ...
".venv\Scripts\python.exe" auto_report_tests\sync_to_docx.py

echo.
echo [3/3] Cap nhat field/muc luc va xuat PDF ...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_v9_toc.ps1"
if errorlevel 1 echo [WARN] Khong cap nhat duoc TOC/PDF. Kiem tra Word da cai chua.


echo.
echo ============================================================
echo  Ma ket thuc pytest: %RC%
echo  File ket qua: %~dp0ket_qua_auto.xlsx
echo ============================================================
pause
exit /b %RC%
