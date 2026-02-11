# Hướng dẫn Deploy Photobooth lên Web

## ⚠️ Lưu ý quan trọng

**Ứng dụng này cần camera hardware**, nên không thể chạy trên cloud server thông thường (Heroku, Railway, Render, etc.) vì:
- Cloud servers không có camera hardware
- OpenCV không thể truy cập camera từ xa

## Các giải pháp deploy

### Option 1: VPS với Camera USB (Khuyến nghị)

Deploy lên VPS có camera USB được kết nối qua USB/IP hoặc camera network:

**Platforms:**
- DigitalOcean Droplet
- AWS EC2 (với camera USB/IP)
- Linode
- Vultr

**Yêu cầu:**
- VPS có quyền truy cập USB
- Camera USB hoặc network camera
- Python 3.10+

**Các bước:**
1. Upload code lên VPS
2. Cài đặt dependencies: `pip install -r requirements.txt`
3. Cấu hình camera trong `.env`
4. Chạy với Gunicorn: `gunicorn wsgi:app --bind 0.0.0.0:8000`

### Option 2: Railway / Render (Không có camera)

Nếu chỉ cần web interface và không cần camera thật:

1. **Railway:**
   ```bash
   # Install Railway CLI
   npm i -g @railway/cli
   
   # Login và deploy
   railway login
   railway init
   railway up
   ```

2. **Render:**
   - Tạo account tại render.com
   - Connect GitHub repo
   - Chọn "Web Service"
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn wsgi:app --bind 0.0.0.0:$PORT`

**Lưu ý:** Cần sửa code để bỏ phần camera hoặc dùng mock camera.

### Option 3: Docker + VPS

Tạo Docker container để dễ deploy:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["gunicorn", "wsgi:app", "--bind", "0.0.0.0:8000", "--workers", "2"]
```

### Option 4: Ngrok (Cho testing local)

Nếu muốn test từ xa nhưng chạy trên máy local:

```bash
# Cài ngrok
# Chạy server local
python -m photobooth.app

# Trong terminal khác, chạy ngrok
ngrok http 5000
```

## Cấu hình Production

### 1. Environment Variables

Tạo file `.env` trên server với:
```env
PHOTOBOOTH_BASE_URL=https://your-domain.com
PHOTOBOOTH_SECRET_KEY=your-secret-key-here
PHOTOBOOTH_CAMERA_INDEX=0
PHOTOBOOTH_CAMERA_WIDTH=3840
PHOTOBOOTH_CAMERA_HEIGHT=2160
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
```

### 2. Chạy với Gunicorn

```bash
gunicorn wsgi:app \
  --bind 0.0.0.0:8000 \
  --workers 2 \
  --threads 2 \
  --timeout 120 \
  --access-logfile - \
  --error-logfile -
```

### 3. Nginx Reverse Proxy (Tùy chọn)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Troubleshooting

- **Camera không hoạt động:** Kiểm tra quyền USB và camera index
- **Port bị chặn:** Mở firewall cho port 8000
- **Memory issues:** Giảm số workers trong Gunicorn

