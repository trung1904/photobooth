# Hướng dẫn Push Code lên GitHub

## Bước 1: Tạo Repository trên GitHub

1. Vào [github.com](https://github.com) và đăng nhập (hoặc tạo tài khoản)
2. Click nút **"+"** ở góc trên bên phải → chọn **"New repository"**
3. Điền thông tin:
   - **Repository name**: `photobooth` (hoặc tên bạn muốn)
   - **Description**: (tùy chọn) "Photobooth Pro - Web Application"
   - **Visibility**: Chọn **Public** (miễn phí) hoặc **Private**
   - **KHÔNG** tích "Add a README file" (vì bạn đã có code rồi)
   - **KHÔNG** tích "Add .gitignore" (vì đã có file .gitignore)
4. Click **"Create repository"**

## Bước 2: Cài Git (nếu chưa có)

Kiểm tra xem đã cài Git chưa:
```bash
git --version
```

Nếu chưa có, download từ: https://git-scm.com/download/win

## Bước 3: Mở Terminal/PowerShell

Mở PowerShell hoặc Command Prompt trong thư mục project:
```bash
cd "C:\Users\hoang\Downloads\New folder (4)"
```

## Bước 4: Khởi tạo Git và Push Code

Chạy các lệnh sau **theo thứ tự**:

```bash
# 1. Khởi tạo Git repository
git init

# 2. Thêm tất cả files
git add .

# 3. Commit lần đầu
git commit -m "Initial commit - Photobooth Pro"

# 4. Đổi tên branch thành main (nếu cần)
git branch -M main

# 5. Thêm remote repository (thay YOUR_USERNAME bằng username GitHub của bạn)
git remote add origin https://github.com/YOUR_USERNAME/photobooth.git

# 6. Push code lên GitHub
git push -u origin main
```

## Bước 5: Nhập thông tin đăng nhập

Khi chạy `git push`, GitHub sẽ yêu cầu đăng nhập:
- **Username**: Tên GitHub của bạn
- **Password**: Dùng **Personal Access Token** (không phải password thường)

### Tạo Personal Access Token:

1. Vào GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click **"Generate new token (classic)"**
3. Đặt tên: `photobooth-deploy`
4. Chọn quyền: **repo** (full control)
5. Click **"Generate token"**
6. **Copy token ngay** (chỉ hiện 1 lần)
7. Dùng token này làm password khi push

## Lưu ý

- Nếu gặp lỗi "remote origin already exists", chạy:
  ```bash
  git remote remove origin
  git remote add origin https://github.com/YOUR_USERNAME/photobooth.git
  ```

- Nếu gặp lỗi authentication, kiểm tra lại Personal Access Token

- File `.env` sẽ **KHÔNG** được push lên (đã có trong .gitignore)

## Sau khi Push thành công

1. Vào repository trên GitHub, bạn sẽ thấy tất cả code
2. Bây giờ có thể deploy lên Railway bằng cách:
   - Vào railway.app
   - New Project → Deploy from GitHub repo
   - Chọn repository vừa tạo

