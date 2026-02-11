# Hướng dẫn Deploy Đơn Giản - Railway

## Bước 1: Chuẩn bị

1. Tạo tài khoản tại [railway.app](https://railway.app) (miễn phí)
2. Cài đặt Railway CLI (tùy chọn):
   ```bash
   npm i -g @railway/cli
   ```

## Bước 2: Deploy qua GitHub (Đơn giản nhất)

### 2.1. Push code lên GitHub

1. Tạo repository mới trên GitHub
2. Push code lên:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/yourusername/photobooth.git
   git push -u origin main
   ```

### 2.2. Deploy trên Railway

1. Vào [railway.app](https://railway.app)
2. Click **"New Project"**
3. Chọn **"Deploy from GitHub repo"**
4. Chọn repository vừa tạo
5. Railway sẽ tự động detect và deploy

## Bước 3: Cấu hình Environment Variables

Trong Railway dashboard, vào **Variables** và thêm:

```env
PHOTOBOOTH_BASE_URL=https://your-app.railway.app
PHOTOBOOTH_SECRET_KEY=your-secret-key-change-this
PHOTOBOOTH_CAMERA_INDEX=0
PHOTOBOOTH_CAMERA_WIDTH=1920
PHOTOBOOTH_CAMERA_HEIGHT=1080
PHOTOBOOTH_DATA_DIR=data
PHOTOBOOTH_ASSETS_DIR=assets
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
PORT=8000
```

## Bước 4: Xong!

Railway sẽ tự động:
- Build ứng dụng
- Chạy với Gunicorn
- Cung cấp URL công khai

## Lưu ý về Camera

⚠️ **Railway không có camera hardware**, nên:
- Ứng dụng sẽ chạy nhưng camera sẽ không hoạt động
- Cần sửa code để dùng mock camera hoặc upload ảnh thay vì chụp

## Alternative: Ngrok (Nếu muốn dùng camera thật)

Nếu bạn muốn dùng camera thật từ máy local:

1. Chạy server local:
   ```bash
   python -m photobooth.app
   ```

2. Cài và chạy Ngrok:
   ```bash
   # Download từ ngrok.com
   ngrok http 5000
   ```

3. Ngrok sẽ cung cấp URL công khai như: `https://abc123.ngrok.io`

## So sánh

| Phương pháp | Độ khó | Camera | Chi phí |
|------------|--------|--------|---------|
| Railway | ⭐ Dễ | ❌ Không | Miễn phí |
| Ngrok | ⭐⭐ Trung bình | ✅ Có | Miễn phí |
| VPS | ⭐⭐⭐ Khó | ✅ Có | ~$5/tháng |

