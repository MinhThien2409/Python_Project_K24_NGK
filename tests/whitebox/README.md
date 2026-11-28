# Kiểm thử hộp trắng – Pobby (Chương 5)

Bộ test `test_whitebox.py` gọi trực tiếp 3 hàm nghiệp vụ đang có trong dự án. Không khởi động Flask, không kết nối MySQL, không thay đổi BUS/DAO. Các DAO và hàm phụ có tương tác cơ sở dữ liệu được giả lập bằng unittest.mock.

## Chạy trên PowerShell / VS Code

Mở Terminal tại thư mục gốc dự án và dùng Python trong môi trường ảo sẵn có:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s
```

`-o addopts=` vô hiệu hóa tùy chọn trình duyệt mặc định trong pytest.ini chỉ cho lần chạy này. `-s` hiện trace từng test và tổng hợp cuối lần chạy.

### Chạy riêng từng kỹ thuật

```powershell
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_execution_path
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_statement_coverage
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_decision_coverage
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_branch_coverage
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_path_coverage
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k test_data_flow
```

### Demo một test case tiêu biểu

```powershell
.\.venv\Scripts\python.exe -m pytest tests/whitebox -o addopts= -v -s -k "TC-HD-09 or TCSC01 or TCDC02 or TCBC16 or TCPC02 or TCGH10"
```

| Kỹ thuật | Test case | Kết quả cần quan sát |
|---|---|---|
| Execution Path | TC-HD-09 | Đơn Pending -> Cancelled, mock DAO ghi và gửi thông báo |
| Statement | TCSC01 | L1 -> L2, thiếu tên người nhận |
| Decision | TCDC02 | D1=F, D2=T |
| Branch | TCBC16 | D14=F, cạnh 27->33, phí ship âm bị từ chối |
| Path | TCPC02 | P2: L1 -> L3 -> L4 |
| Data Flow | TCGH10 | tn: d-d-u-u-u-k, phát hiện dd; status=True |

## Kết quả chạy thực tế

97 passed. SC 45/45; DC 38/38; BC 65/65; PC 23/23.

- Bộ Statement riêng có DC 37/38, BC 64/65; bộ Decision/Branch thay ca 16 bằng đường P21 để phủ cạnh 27->33.
- Path chỉ xét một dòng hàng theo mô hình CFG của báo cáo.
- Trace dùng sys.settrace và AST để ánh xạ dòng vật lý sang nút logic L1–L45. Mỗi test so sánh đường chạy thực tế với đường tham chiếu, không giả lập hàm đang được kiểm thử.
- Execution Path kiểm tra trace vật lý và thao tác DAO; bảng P1–P10 được diễn giải theo CFG của báo cáo (hai vế short-circuit của điều kiện chi_tiet được phân biệt bằng dữ liệu và lời gọi get).
- Data Flow tập trung vào biến tn; biểu thức điều kiện ghép được ghi nhận là một lần dùng, không tách riêng hai vế OR. Chuỗi dd là cảnh báo khởi tạo dư thừa, không phải kết quả chức năng Fail. Mã BUS hiện tại chưa được sửa.
- Cấu hình số điện thoại/phương thức thanh toán hiện tại của dự án được giữ nguyên (không monkeypatch thành quy tắc cũ trong báo cáo).
- Có thể có cảnh báo pytest về base_url khi plugin pytest-base-url chưa được cài trong môi trường ảo. Điều này không ảnh hưởng kết quả unit test; không thay đổi pytest.ini.
