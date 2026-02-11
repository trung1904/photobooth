# Photobooth Pro (Kiosk + AI-ready + Marketing + Dashboard) — Prototype

Prototype chạy được trên Windows (web kiosk), bao gồm:

- Kiosk flow: Idle → chọn layout → countdown → chụp → preview → edit (sticker cơ bản) → xuất bản (QR/print stub)
- Lead capture (email/phone) + consent
- Microsite theo session (QR trỏ về trang tải ảnh/GIF)
- Offline Queue: upload/email/CRM sync sẽ được xếp hàng và retry khi có mạng
- Dashboard: trạng thái camera, hàng đợi, số lượt chụp, lỗi gần nhất

## Cài đặt

Yêu cầu: Python 3.10+

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Chạy

```bash
python -m photobooth.app
```

Mở kiosk: `http://127.0.0.1:5000/kiosk`

Dashboard: `http://127.0.0.1:5000/admin`

## Cấu hình Cloud Storage (để QR code truy cập từ mọi nơi)

Để QR code có thể quét được từ mọi mạng, bạn cần upload ảnh/GIF lên cloud storage.

### Option 1: Cloudinary (Khuyến nghị)

1. Đăng ký tài khoản miễn phí tại https://cloudinary.com
2. Lấy thông tin từ Dashboard: Cloud Name, API Key, API Secret
3. Tạo file `.env` trong thư mục gốc:

```env
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
```

### Option 2: Imgur (Đơn giản hơn)

1. Đăng ký tại https://api.imgur.com/oauth2/addclient (chọn "Anonymous usage without user authorization")
2. Copy Client ID
3. Tạo file `.env`:

```env
IMGUR_CLIENT_ID=your_client_id
PHOTOBOOTH_CLOUD_UPLOAD_ENABLED=1
```

Sau khi config, khi render xong ảnh/GIF sẽ tự động upload lên cloud và QR code sẽ trỏ đến URL công khai.

## Ghi chú

- Prototype dùng webcam qua OpenCV (`cv2.VideoCapture`). DSLR/SDK hãng có thể thay vào `photobooth/services/camera.py`.
- “AI” để sẵn hook (pipeline stage) trong `photobooth/pipeline/` — có thể gắn model segmentation/remove-bg sau.
- In (printer) hiện là stub — thay bằng driver cụ thể trong `photobooth/services/printer.py`.



