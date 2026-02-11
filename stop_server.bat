@echo off
chcp 65001 >nul
title Stop Photobooth Server
echo ========================================
echo    Dừng Photobooth Server
echo ========================================
echo.

echo Đang tìm và dừng server trên port 5000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5000 ^| findstr LISTENING') do (
    echo Tìm thấy process ID: %%a
    taskkill /PID %%a /F
    echo [SUCCESS] Đã dừng server!
)

echo.
pause

