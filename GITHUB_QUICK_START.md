# Hướng dẫn Nhanh - Push lên GitHub

## Cách 1: Dùng Script (Đơn giản nhất) ⭐

1. **Chạy file**: `push_to_github.bat`
2. Làm theo hướng dẫn trên màn hình
3. Nhập URL repository khi được hỏi

## Cách 2: Làm thủ công

### Bước 1: Tạo Repository trên GitHub

1. Vào https://github.com → Đăng nhập
2. Click **"+"** → **"New repository"**
3. Đặt tên: `photobooth`
4. Click **"Create repository"**
5. **Copy URL** (ví dụ: `https://github.com/yourusername/photobooth.git`)

### Bước 2: Chạy lệnh trong PowerShell

Mở PowerShell trong thư mục project và chạy:

```powershell
# Khởi tạo Git
git init

# Thêm files
git add .

# Commit
git commit -m "Initial commit"

# Thêm remote (thay URL bằng URL repository của bạn)
git remote add origin https://github.com/yourusername/photobooth.git

# Đổi tên branch
git branch -M main

# Push lên GitHub
git push -u origin main
```

### Bước 3: Nhập thông tin đăng nhập

- **Username**: Tên GitHub của bạn
- **Password**: Dùng **Personal Access Token** (không phải password)

#### Tạo Personal Access Token:

1. GitHub → **Settings** → **Developer settings**
2. **Personal access tokens** → **Tokens (classic)**
3. **Generate new token (classic)**
4. Đặt tên: `photobooth`
5. Chọn quyền: ✅ **repo** (full control)
6. **Generate token**
7. **Copy token** (chỉ hiện 1 lần!)
8. Dùng token này làm password khi push

## Xong!

Sau khi push thành công:
- Code sẽ có trên GitHub
- Có thể deploy lên Railway ngay

