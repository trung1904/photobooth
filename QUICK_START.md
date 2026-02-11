# Quick Start - Photobooth Pro

## Bước 1: Cài đặt

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Bước 2: Setup Cloud Storage (để QR code truy cập từ mọi nơi)

**Cách 1: Dùng script tự động (Dễ nhất)**
```bash
setup_cloud.bat
```
Script sẽ hướng dẫn bạn từng bước.

**Cách 2: Setup thủ công**

### Option A: Cloudinary (Khuyến nghị)
1. Đăng ký miễn phí: https://cloudinary.com
2. Vào Dashboard → copy Cloud Name, API Key, API Secret
3. Tạo file `.env`:
```env
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
```
4. Cài package: `pip install cloudinary`

### Option B: Imgur (Đơn giản)
1. Truy cập: https://api.imgur.com/oauth2/addclient
2. Chọn "Anonymous usage without user authorization"
3. Copy Client ID
4. Tạo file `.env`:
```env
IMGUR_CLIENT_ID=your_client_id
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
```

## Bước 3: Chạy chương trình

**Cách 1: Dùng file .bat (Dễ nhất)**
```bash
start_photobooth.bat
```

**Cách 2: Chạy thủ công**
```bash
.venv\Scripts\python -m photobooth.app
```

## Bước 4: Mở trình duyệt

- Kiosk: http://127.0.0.1:5000/kiosk
- Admin: http://127.0.0.1:5000/admin

## Lưu ý

- Nếu không setup cloud storage, QR code chỉ hoạt động trong mạng nội bộ
- Sau khi setup cloud, QR code sẽ tự động upload lên cloud và quét được từ mọi nơi
- Camera sẽ tự động bật khi vào màn chụp ảnh





