# -*- coding: utf-8 -*-
"""CN-03 — Đăng nhập / phiên (DT). 5 TC chưa có kết quả trong Excel."""
import uuid

import app as app_module

BANNED = 'Tài khoản của bạn đã bị khóa!'


def _fresh_client():
    """Client riêng để chuẩn bị dữ liệu (không làm mất phiên của fixture client)."""
    return app_module.app.test_client()


def _register(client, prefix='cn03_'):
    username = prefix + uuid.uuid4().hex[:10]
    r = client.post('/api/dang-ky', json={
        'ten_user': 'User CN03',
        'dia_chi': 'Hà Nội',
        'sdt': '0901234567',
        'tendangnhap': username,
        'mat_khau': 'abc123',
    })
    assert r.status_code == 200 and r.get_json().get('status') is True, \
        f'Không tạo được user phụ trợ: {r.get_data(as_text=True)[:300]}'
    return username


def _ban_user(username):
    """Khóa một user vừa tạo bằng phiên Admin; trả HTTP + message."""
    admin = _fresh_client()
    admin.post('/api/dang-nhap', json={'tendangnhap': 'admin', 'mat_khau': '123456'})
    data = admin.get('/api/users').get_json().get('data') or []
    uid = next((x['ma_user'] for x in data if x.get('tendangnhap') == username), None)
    assert uid is not None, f'Không tìm thấy user {username} trong /api/users'
    r = admin.put(f'/api/users/{uid}/status', json={'status': 'banned'})
    return uid, r


def test_tc141_dang_nhap_dung_tra_dung_vai_tro(client, login, chk, actual):
    """R1: đúng tài khoản Quản lý → status=True, đúng ten_vai_tro, có phiên."""
    r = login('quanly1', '123456')
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Chào mừng')
    body = r.get_json() or {}
    info = (body.get('data') or {})
    actual(f'login data={info}')
    assert info.get('ten_vai_tro') == 'Quản lý', info
    p = client.get('/api/phien')
    chk.http(p, 200)
    chk.status(p, True)
    pinfo = (p.get_json() or {}).get('data') or {}
    actual(f'/api/phien data={pinfo}; cookie session duoc tao')
    assert pinfo.get('ten_vai_tro') == 'Quản lý'
    assert pinfo.get('ma_user') == info.get('ma_user')


def test_tc142_dung_username_sai_mat_khau(client, login, chk, actual):
    """R2: sai mật khẩu → status=False, thông báo lỗi, không tạo phiên."""
    r = login('quanly1', 'mat_khau_sai_' + uuid.uuid4().hex[:5])
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tên đăng nhập hoặc mật khẩu không chính xác!')
    p = client.get('/api/phien')
    chk.status(p, False)
    actual(f'/api/phien sau sai MK: {p.get_json()}')


def test_tc144_dung_thong_tin_nhung_tai_khoan_banned(client, chk, actual):
    """R4: tài khoản bị khóa → từ chối đăng nhập với thông báo khóa."""
    username = _register(client)
    uid, ban = _ban_user(username)
    actual(f'ban uid={uid}: HTTP={ban.status_code} body={ban.get_json()}')
    assert ban.get_json().get('status') is True
    client.post('/api/dang-xuat')
    r = client.post('/api/dang-nhap',
                    json={'tendangnhap': username, 'mat_khau': 'abc123'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, BANNED)
    p = client.get('/api/phien')
    chk.status(p, False)
    actual('banned user khong co phien; can kiem tra them thong bao tren UI')


def test_tc147_body_rong_hoac_sai_dinh_dang(client, chk, actual):
    """Body rỗng / sai JSON → HTTP 400, không 500."""
    cases = [
        ('body trong', {'data': '', 'content_type': 'application/json'}),
        ('JSON sai cu phap', {'data': '{"tendangnhap":', 'content_type': 'application/json'}),
        ('body khong phai JSON', {'data': 'tendangnhap=admin&mat_khau=123456',
                                  'content_type': 'text/plain'}),
    ]
    for label, kwargs in cases:
        r = client.post('/api/dang-nhap', **kwargs)
        chk.http(r, 400, label + ': ')
        chk.status(r, False, label + ': ')
        chk.msg(r, 'Dữ liệu gửi lên không hợp lệ!', label + ': ')
        actual(f'{label}: {r.get_data(as_text=True)[:200]}')
    actual('khong co HTTP 500 / traceback')


def test_tc149_dang_xuat_rui_goi_api_bao_ve(client, login, chk, actual):
    """Đăng xuất rồi gọi API bảo vệ → phiên mất, API trả 403."""
    d = login('khach1', '123456')
    chk.status(d, True)
    out = client.post('/api/dang-xuat')
    chk.http(out, 200)
    chk.status(out, True)
    actual(f'dang xuat: {out.get_json()}')
    p = client.get('/api/phien')
    chk.status(p, False)
    actual(f'/api/phien sau dang xuat: {p.get_json()}')
    protected = client.get('/api/gio-hang/6')
    chk.http(protected, 403)
    chk.status(protected, False)
    chk.msg(protected, 'Bạn chưa đăng nhập!')
