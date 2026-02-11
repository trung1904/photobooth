@echo off
chcp 65001 >nul
title Push Code to GitHub
echo ========================================
echo    Push Code to GitHub
echo ========================================
echo.

cd /d "%~dp0"

echo [1/5] Checking Git...
git --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Git chua duoc cai dat!
    echo Vui long download tu: https://git-scm.com/download/win
    pause
    exit /b 1
)
echo [OK] Git da duoc cai dat
echo.

echo [2/5] Initializing Git repository...
if exist .git (
    echo [INFO] Git repository da duoc khoi tao
) else (
    git init
    echo [OK] Da khoi tao Git repository
)
echo.

echo [3/5] Adding files...
git add .
echo [OK] Da them tat ca files
echo.

echo [4/5] Committing...
git commit -m "Initial commit - Photobooth Pro" >nul 2>&1
if errorlevel 1 (
    echo [WARNING] Co the khong co thay doi nao de commit
) else (
    echo [OK] Da commit code
)
echo.

echo [5/5] Setting up remote...
echo.
echo Ban can:
echo 1. Tao repository tren GitHub (neu chua co)
echo 2. Copy URL repository (vi du: https://github.com/username/photobooth.git)
echo.
set /p repo_url="Nhap URL repository GitHub: "

if "%repo_url%"=="" (
    echo [ERROR] URL khong duoc de trong!
    pause
    exit /b 1
)

git remote remove origin >nul 2>&1
git remote add origin %repo_url%
git branch -M main

echo.
echo [INFO] Dang push code len GitHub...
echo [INFO] Ban se can nhap username va Personal Access Token
echo.

git push -u origin main

if errorlevel 1 (
    echo.
    echo [ERROR] Push that bai!
    echo.
    echo Kiem tra:
    echo - Username dung chua?
    echo - Personal Access Token dung chua? (KHONG phai password)
    echo - Repository URL dung chua?
    echo.
    echo Huong dan tao Personal Access Token:
    echo 1. Vao GitHub - Settings - Developer settings
    echo 2. Personal access tokens - Tokens (classic)
    echo 3. Generate new token (classic)
    echo 4. Chon quyen: repo (full control)
    echo 5. Copy token va dung lam password
    echo.
) else (
    echo.
    echo [SUCCESS] Da push code len GitHub thanh cong!
    echo.
    echo Tiep theo:
    echo 1. Vao railway.app
    echo 2. New Project - Deploy from GitHub repo
    echo 3. Chon repository vua tao
    echo.
)

pause

