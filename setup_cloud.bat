@echo off
chcp 65001 >nul
title Photobooth - Cloud Storage Setup
echo ========================================
echo    Photobooth - Cloud Storage Setup
echo ========================================
echo.

if exist .env (
    echo [WARNING] File .env đã tồn tại!
    echo.
    choice /C YN /M "Bạn có muốn ghi đè không (Y/N)"
    if errorlevel 2 goto end
    if errorlevel 1 goto continue
)

:continue
echo.
echo Chọn loại cloud storage:
echo.
echo [1] Cloudinary (Khuyến nghị - free tier tốt)
echo [2] Imgur (Đơn giản - không cần đăng ký phức tạp)
echo [3] Bỏ qua (dùng local URL)
echo.
set /p choice="Nhập lựa chọn (1/2/3): "

if "%choice%"=="1" goto cloudinary
if "%choice%"=="2" goto imgur
if "%choice%"=="3" goto skip
goto continue

:cloudinary
echo.
echo ========================================
echo    Cloudinary Setup
echo ========================================
echo.
echo Bước 1: Đăng ký tài khoản miễn phí tại: https://cloudinary.com
echo Bước 2: Vào Dashboard, copy các thông tin sau:
echo.
set /p cloud_name="Cloud Name: "
set /p api_key="API Key: "
set /p api_secret="API Secret: "

(
echo # Photobooth Configuration
echo.
echo # Base URL
echo PHOTOBOOTH_BASE_URL=http://127.0.0.1:5000
echo.
echo # Data directories
echo PHOTOBOOTH_DATA_DIR=data
echo PHOTOBOOTH_ASSETS_DIR=assets
echo.
echo # Camera settings
echo PHOTOBOOTH_CAMERA_INDEX=0
echo PHOTOBOOTH_CAMERA_WIDTH=1280
echo PHOTOBOOTH_CAMERA_HEIGHT=720
echo.
echo # Queue settings
echo PHOTOBOOTH_QUEUE_TICK_SECONDS=2.0
echo.
echo # Secret key
echo PHOTOBOOTH_SECRET_KEY=dev-secret-change-me
echo.
echo # Cloudinary Configuration
echo CLOUDINARY_CLOUD_NAME=%cloud_name%
echo CLOUDINARY_API_KEY=%api_key%
echo CLOUDINARY_API_SECRET=%api_secret%
echo.
echo # Enable cloud upload
echo PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
) > .env

echo.
echo [SUCCESS] Đã tạo file .env với Cloudinary config!
echo.
echo Tiếp theo: pip install cloudinary
echo.
goto end

:imgur
echo.
echo ========================================
echo    Imgur Setup
echo ========================================
echo.
echo Bước 1: Truy cập: https://api.imgur.com/oauth2/addclient
echo Bước 2: Chọn "Anonymous usage without user authorization"
echo Bước 3: Copy Client ID
echo.
set /p client_id="Client ID: "

(
echo # Photobooth Configuration
echo.
echo # Base URL
echo PHOTOBOOTH_BASE_URL=http://127.0.0.1:5000
echo.
echo # Data directories
echo PHOTOBOOTH_DATA_DIR=data
echo PHOTOBOOTH_ASSETS_DIR=assets
echo.
echo # Camera settings
echo PHOTOBOOTH_CAMERA_INDEX=0
echo PHOTOBOOTH_CAMERA_WIDTH=1280
echo PHOTOBOOTH_CAMERA_HEIGHT=720
echo.
echo # Queue settings
echo PHOTOBOOTH_QUEUE_TICK_SECONDS=2.0
echo.
echo # Secret key
echo PHOTOBOOTH_SECRET_KEY=dev-secret-change-me
echo.
echo # Imgur Configuration
echo IMGUR_CLIENT_ID=%client_id%
echo.
echo # Enable cloud upload
echo PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
) > .env

echo.
echo [SUCCESS] Đã tạo file .env với Imgur config!
goto end

:skip
echo.
echo [INFO] Bỏ qua cloud storage. QR code sẽ dùng local URL.
echo.
(
echo # Photobooth Configuration
echo.
echo # Base URL
echo PHOTOBOOTH_BASE_URL=http://127.0.0.1:5000
echo.
echo # Data directories
echo PHOTOBOOTH_DATA_DIR=data
echo PHOTOBOOTH_ASSETS_DIR=assets
echo.
echo # Camera settings
echo PHOTOBOOTH_CAMERA_INDEX=0
echo PHOTOBOOTH_CAMERA_WIDTH=1280
echo PHOTOBOOTH_CAMERA_HEIGHT=720
echo.
echo # Queue settings
echo PHOTOBOOTH_QUEUE_TICK_SECONDS=2.0
echo.
echo # Secret key
echo PHOTOBOOTH_SECRET_KEY=dev-secret-change-me
echo.
echo # Cloud upload disabled
echo PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=0
) > .env

:end
echo.
pause





