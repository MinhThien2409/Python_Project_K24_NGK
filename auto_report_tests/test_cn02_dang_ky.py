# -*- coding: utf-8 -*-
"""CN-02 — Đăng ký tài khoản (EP). 11 TC chưa có kết quả trong v8."""
import uuid

BASE = {
    'ten_user': 'Nguyễn Văn A',
    'dia_chi': 'Hà Nội',
    'sdt': '0123456789',
    'tendangnhap': 'tc_tmp',
    'mat_khau': 'abc123',
}


def _payload(**over):
    p = dict(BASE)
    p.update(over)
    return p


def _unique():
    return 'tc_' + uuid.uuid4().hex[:10]


def test_tc001_dang_ky_day_du_hop_le(client, chk):
    """Đủ 4 trường → status=True, đăng nhập được."""
    user = _unique()
    r = client.post('/api/dang-ky', json=_payload(tendangnhap=user))
    chk.status(r, True)
    chk.msg(r, 'Đăng ký tài khoản thành công!')
    d = client.post('/api/dang-nhap',
                    json={'tendangnhap': user, 'mat_khau': 'abc123'})
    chk.status(d, True)
    chk.has(d, 'Chào mừng')


def test_tc002_thieu_ten_user(client, chk):
    r = client.post('/api/dang-ky', json=_payload(ten_user=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, SĐT, Tên đăng nhập và Mật khẩu!')


def test_tc003_ten_user_khoang_trang(client, chk):
    """Trim thành rỗng → cùng thông báo thiếu thông tin."""
    r = client.post('/api/dang-ky', json=_payload(ten_user='   '))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, SĐT, Tên đăng nhập và Mật khẩu!')


def test_tc004_thieu_sdt(client, chk):
    r = client.post('/api/dang-ky', json=_payload(sdt=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, SĐT, Tên đăng nhập và Mật khẩu!')


def test_tc005_thieu_tendangnhap(client, chk):
    r = client.post('/api/dang-ky', json=_payload(tendangnhap=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, SĐT, Tên đăng nhập và Mật khẩu!')


def test_tc006_thieu_mat_khau(client, chk):
    r = client.post('/api/dang-ky', json=_payload(mat_khau=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, SĐT, Tên đăng nhập và Mật khẩu!')


def test_tc008_sdt_9_so(client, chk):
    r = client.post('/api/dang-ky', json=_payload(sdt='012345678'))
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại không hợp lệ!')


def test_tc009_sdt_11_so(client, chk):
    r = client.post('/api/dang-ky', json=_payload(sdt='01234567890'))
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại không hợp lệ!')


def test_tc010_sdt_co_chu(client, chk):
    r = client.post('/api/dang-ky', json=_payload(sdt='090abc1234'))
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại không hợp lệ!')


def test_tc012_dia_chi_trong(client, chk):
    """Địa chỉ để trống vẫn đăng ký được."""
    r = client.post('/api/dang-ky',
                    json=_payload(tendangnhap=_unique(), dia_chi=''))
    chk.status(r, True)
    chk.msg(r, 'Đăng ký tài khoản thành công!')


def test_tc013_sql_injection_username(client, chk):
    """Lưu nguyên payload, không lỗi SQL, không đăng nhập được."""
    inj = "abc' OR 1=1 -- " + uuid.uuid4().hex[:6]
    r = client.post('/api/dang-ky', json=_payload(tendangnhap=inj))
    chk.status(r, True)  # luu nguyen chuoi literal, khong loi SQL
    # Payload injection khong the bypass xac thuc
    bypass = client.post('/api/dang-nhap',
                         json={'tendangnhap': inj, 'mat_khau': 'wrong'})
    chk.status(bypass, False)
    chk.msg(bypass, 'Tên đăng nhập hoặc mật khẩu không chính xác!')
