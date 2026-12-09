# API Quản lí công việc

REST API quản lý công việc, xây dựng bằng FastAPI. API hỗ trợ tài khoản người dùng, xác thực Bearer JWT, CRUD công việc, lọc, sắp xếp và phân trang. Mỗi người dùng chỉ có thể xem và thay đổi công việc của chính mình.

<img width="1476" height="980" alt="image" src="https://github.com/user-attachments/assets/38a649ad-2572-407a-a5ec-0c541b98d4e7" />\
<img width="1467" height="828" alt="image" src="https://github.com/user-attachments/assets/99df9920-5538-4ce8-adac-f95649449c8e" />


## Tính năng

- Đăng ký tài khoản, đăng nhập và xem thông tin tài khoản hiện tại.
- Mật khẩu được băm; API sử dụng Bearer JWT cho các endpoint cần đăng nhập.
- Tạo, xem, cập nhật và xóa công việc; dữ liệu được giới hạn theo chủ sở hữu.
- Lọc danh sách theo trạng thái, mức ưu tiên, tiêu đề và hạn chót.
- Sắp xếp danh sách, phân trang; query không hợp lệ trả về HTTP 422.
- Bộ test dùng SQLite trong bộ nhớ riêng cho từng test.

## Công nghệ

- Python 3.10+
- FastAPI, Uvicorn
- SQLAlchemy 2 và SQLite
- Pydantic 2
- PyJWT và pwdlib (Argon2)
- pytest và FastAPI TestClient

## Cấu trúc thư mục

```text
.
├── app/
│   ├── routers/
│   │   ├── auth.py       # Đăng ký, đăng nhập, tài khoản hiện tại
│   │   └── tasks.py      # API công việc
│   ├── config.py         # Cấu hình từ biến môi trường
│   ├── database.py       # SQLAlchemy và kết nối cơ sở dữ liệu
│   ├── main.py           # Khởi tạo ứng dụng FastAPI
│   ├── models.py         # Các model User và Task
│   ├── schemas.py        # Schema request/response
│   └── security.py       # Băm mật khẩu và xác thực JWT
├── tests/
│   ├── conftest.py       # SQLite trong bộ nhớ và dependency override
│   ├── test_app.py
│   ├── test_auth.py
│   └── test_tasks.py
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Cài đặt và chạy

Các lệnh sau dành cho PowerShell trên Windows.

1. Tạo và kích hoạt môi trường ảo:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Cài dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Nếu chưa có `.env`, tạo từ file mẫu:

   ```powershell
   Copy-Item .env.example .env
   ```

   Đặt `SECRET_KEY` trong `.env` thành chuỗi ngẫu nhiên riêng. Có thể tạo chuỗi bằng:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Không dùng giá trị mẫu trong môi trường thật và không commit `.env`. Mặc định ứng dụng dùng SQLite tại `app.db`.

4. Khởi chạy API:

   ```powershell
   python -m uvicorn app.main:app --reload
   ```

   Mở tài liệu tương tác tại [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## API endpoints

Các endpoint `/tasks` yêu cầu header `Authorization: Bearer <access_token>`, trừ khi có ghi khác.

| Method | Endpoint | Auth | Mô tả | Thành công |
|---|---|---|---|---|
| `POST` | `/auth/register` | Không | Đăng ký tài khoản | `201` |
| `POST` | `/auth/login` | Không | Đăng nhập và nhận access token | `200` |
| `GET` | `/auth/me` | Bearer | Lấy thông tin tài khoản hiện tại | `200` |
| `POST` | `/tasks` | Bearer | Tạo công việc | `201` |
| `GET` | `/tasks` | Bearer | Lọc, sắp xếp và phân trang công việc của người dùng | `200` |
| `GET` | `/tasks/{id}` | Bearer | Xem công việc | `200` |
| `PATCH` | `/tasks/{id}` | Bearer | Cập nhật các trường được gửi lên | `200` |
| `DELETE` | `/tasks/{id}` | Bearer | Xóa công việc | `204` |

`GET /tasks` nhận các query:

| Query | Giá trị / mặc định |
|---|---|
| `status` | `todo`, `doing`, `done` |
| `priority` | `low`, `medium`, `high` |
| `search` | Tìm chuỗi trong tiêu đề |
| `due_before` | Ngày dạng `YYYY-MM-DD` |
| `sort_by` | `created_at`, `due_date`, `priority`; mặc định `created_at` |
| `order` | `asc` hoặc `desc`; mặc định `desc` |
| `page` | Số trang bắt đầu từ 1; mặc định `1` |
| `page_size` | Mặc định `10`, giới hạn tối đa `50` |

Kết quả danh sách có dạng `{ "items": [...], "total": 0, "page": 1, "page_size": 10 }`. Giá trị query không hợp lệ trả HTTP `422`.

## Ví dụ gọi API bằng curl

Ví dụ dùng `curl.exe` trong PowerShell. Trước tiên khởi chạy ứng dụng như hướng dẫn ở trên.

### Đăng ký

```powershell
curl.exe -X POST "http://127.0.0.1:8000/auth/register" `
  -H "Content-Type: application/json" `
  -d '{"email":"demo@example.com","password":"DemoPass123!"}'
```

### Đăng nhập

Lệnh sau lưu access token vào biến `$token` để dùng ở request tiếp theo:

```powershell
$token = (curl.exe -X POST "http://127.0.0.1:8000/auth/login" `
  -H "Content-Type: application/json" `
  -d '{"email":"demo@example.com","password":"DemoPass123!"}' |
  ConvertFrom-Json).access_token
```

### Tạo công việc

```powershell
curl.exe -X POST "http://127.0.0.1:8000/tasks" `
  -H "Content-Type: application/json" `
  -H "Authorization: Bearer $token" `
  -d '{"title":"Hoàn thành báo cáo","description":"Bản nháp đầu tiên","status":"todo","priority":"high","due_date":"2026-12-20"}'
```

## Chạy test

Sau khi kích hoạt môi trường ảo và cài dependencies:

```powershell
python -m pytest
```

Hoặc chạy trực tiếp bằng Python trong môi trường ảo:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Test bao gồm đăng ký/đăng nhập, xác thực, CRUD công việc, phân quyền giữa hai người dùng và validation query. Mỗi test dùng SQLite trong bộ nhớ riêng; test không cần đọc hoặc ghi `app.db`.
