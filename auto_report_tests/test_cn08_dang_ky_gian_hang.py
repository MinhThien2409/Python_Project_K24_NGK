# -*- coding: utf-8 -*-
"""CN-08 — Đăng ký gian hàng & xét duyệt (CE). 25 TC chưa có kết quả."""
import sys
import uuid
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _unique(prefix='cn08_'):
    return prefix + uuid.uuid4().hex[:10]


def _extra_client():
    import app as app_module
    app_module.app.config['TESTING'] = True
    return app_module.app.test_client()


def _dang_nhap(c, username, password='123456'):
    r = c.post('/api/dang-nhap',
               json={'tendangnhap': username, 'mat_khau': password})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return r


def _db_connect():
    from back_end.DBconfig import DB_CONFIG  # conftest đã đổi DB sang pobbydb_auto
    return pymysql.connect(**DB_CONFIG)


def _sua_db(uid, **cot):
    """Sửa trực tiếp hồ sơ để tạo precondition mà API/profile không tạo được."""
    allowed = {'FullName', 'Address', 'Phone', 'NationalId'}
    parts, values = [], []
    for key, value in cot.items():
        assert key in allowed, key
        parts.append(f'{key}=%s')
        values.append(value)
    if not parts:
        return
    conn = _db_connect()
    try:
        with conn.cursor() as cur:
            cur.execute(f'UPDATE Users SET {", ".join(parts)} WHERE UserId=%s',
                        values + [uid])
        conn.commit()
    finally:
        conn.close()


def _tao_khach(client, login, cmnd=None, dia_chi='TP. Hồ Chí Minh'):
    """Trả (username, user_id, ho_ten); có thể set CMND qua profile API."""
    u = _unique()
    ten = 'Khach ' + u[-6:]
    r = client.post('/api/dang-ky', json={
        'ten_user': ten, 'dia_chi': dia_chi, 'sdt': '0912345678',
        'tendangnhap': u, 'mat_khau': 'abc123'})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    login(u, 'abc123')
    uid = client.get('/api/phien').get_json()['data']['ma_user']
    if cmnd is not None:
        p = client.post('/api/cap-nhat-profile', json={
            'ten_user': ten, 'dia_chi': dia_chi, 'sdt': '0912345678',
            'cmnd': cmnd})
        assert p.get_json().get('status') is True, p.get_data(as_text=True)
    return u, uid, ten


def _yeu_cau(**over):
    p = {
        'StoreName': _unique('ShopCN08_'),
        'Phone': '0901234567',
        'Category': 'Thời trang',
        'Description': 'Gian hàng bán thời trang CN08',
        'Address': 'TP. Hồ Chí Minh',
    }
    p.update(over)
    return p


def _gui_yeu_cau_hop_le(client, login, cmnd='123456789012'):
    """Tạo user có hồ sơ đầy đủ rồi gửi đơn; trả (uid, username, store_name)."""
    u, uid, _ = _tao_khach(client, login, cmnd=cmnd)
    yc = _yeu_cau()
    r = client.post('/api/dang-ky-gian-hang', json=yc)
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return uid, u, yc['StoreName']


def _tim_yeu_cau(client, shop_name):
    """Tìm request_id theo tên shop (đăng nhập Quản lý ở client này)."""
    r = client.get('/api/seller-requests')
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return next((x for x in (r.get_json().get('data') or [])
                 if x.get('shop_name') == shop_name), None)


# ── T1..T12: validate dữ liệu đăng ký ───────────────────────────────────────
def test_tc238_ten_shop_rong(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(StoreName=''))
    chk.status(r, False)
    chk.msg(r, 'Tên cửa hàng không được để trống!')
    actual(' StoreName rong bi tu choi dau tien')


def test_tc239_ten_shop_151_ky_tu(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(StoreName='S' * 151))
    chk.status(r, False)
    chk.msg(r, 'Tên cửa hàng không được vượt quá 150 ký tự!')
    actual(f' do dai ten={len("S" * 151)}')


def test_tc240_phone_rong(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Phone=''))
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại không hợp lệ!')
    actual(' Phone rong')


def test_tc241_phone_9_so(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Phone='090123456'))
    chk.status(r, False)
    chk.msg(r, 'Số điện thoại không hợp lệ!')
    actual(' Phone 9 so khong khop regex 0 + 9 so')


def test_tc242_category_rong(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Category=''))
    chk.status(r, False)
    chk.msg(r, 'Danh mục không được để trống!')
    actual(' Category rong')


def test_tc243_category_51_ky_tu(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Category='D' * 51))
    chk.status(r, False)
    chk.msg(r, 'Danh mục không được vượt quá 50 ký tự!')
    actual(f' do dai category={len("D" * 51)}')


def test_tc244_description_501_ky_tu(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang',
                    json=_yeu_cau(Description='M' * 501))
    chk.status(r, False)
    chk.msg(r, 'Mô tả không được vượt quá 500 ký tự!')
    actual(f' do dai mo ta={len("M" * 501)}')


def test_tc245_address_rong(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Address=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng chọn Tỉnh/Thành phố của gian hàng!')
    actual(' Address rong')


def test_tc246_address_256_ky_tu(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(Address='A' * 256))
    chk.status(r, False)
    chk.msg(r, 'Địa chỉ gian hàng quá dài!')
    actual(f' do dai dia chi={len("A" * 256)}')


def test_tc247_ho_so_thieu_ho_ten(client, login, chk, actual):
    _, uid, ten = _tao_khach(client, login, cmnd='123456789012')
    try:
        _sua_db(uid, FullName='   ')
        r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau())
        chk.status(r, False)
        chk.msg(r, 'Vui lòng cập nhật đầy đủ thông tin trước khi đăng ký! Còn thiếu: Họ tên')
        actual(' FullName trong DB bi xoa tam de tao precondition')
    finally:
        _sua_db(uid, FullName=ten)


def test_tc248_ho_so_thieu_dia_chi_va_cmnd(client, login, chk, actual):
    _, _, _ = _tao_khach(client, login, dia_chi='')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau())
    chk.status(r, False)
    chk.msg(r, 'Vui lòng cập nhật đầy đủ thông tin trước khi đăng ký!')
    message = str(r.get_json().get('message') or '')
    actual(f' message thuc te={message}')
    assert 'Địa chỉ' in message and 'CMND/CCCD' in message
    actual(' ca hai truong duoc liet ke trong phan "Con thieu"')


def test_tc249_cmnd_8_so(client, login, chk, actual):
    _tao_khach(client, login, cmnd='12345678')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau())
    chk.status(r, False)
    chk.msg(r, 'CMND/CCCD phải gồm đúng 9 hoặc 12 chữ số!')
    actual(' CMND 8 so bi validate_national_id tu choi')


def test_tc251_user_da_la_seller(client, login, chk, actual):
    login('seller1')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau())
    chk.status(r, False)
    chk.msg(r, 'Tài khoản này đã là Seller và có gian hàng!')
    actual(' seller1 da co store nen DAO tra da_la_seller')


def test_tc252_dang_ky_hop_le_cmnd_12_so(client, login, chk, actual):
    u, uid, _ = _tao_khach(client, login, cmnd='123456789012')
    yc = _yeu_cau()
    r = client.post('/api/dang-ky-gian-hang', json=yc)
    chk.status(r, True)
    chk.msg(r, 'Đã gửi yêu cầu! Quản lý sẽ xét duyệt trong 24h.')
    actual(f' shop={yc["StoreName"]}, user={u}, uid={uid}, CMND=12 so')


def test_tc253_dang_ky_hop_le_cmnd_9_so(client, login, chk, actual):
    u, uid, _ = _tao_khach(client, login, cmnd='123456789')
    yc = _yeu_cau()
    r = client.post('/api/dang-ky-gian-hang', json=yc)
    chk.status(r, True)
    chk.msg(r, 'Đã gửi yêu cầu! Quản lý sẽ xét duyệt trong 24h.')
    actual(f' shop={yc["StoreName"]}, user={u}, uid={uid}, CMND=9 so')


def test_tc254_dang_ky_hop_le_cmnd_12_so_khac(client, login, chk, actual):
    u, uid, _ = _tao_khach(client, login, cmnd='987654321098')
    yc = _yeu_cau()
    r = client.post('/api/dang-ky-gian-hang', json=yc)
    chk.status(r, True)
    chk.msg(r, 'Đã gửi yêu cầu! Quản lý sẽ xét duyệt trong 24h.')
    actual(f' shop={yc["StoreName"]}, user={u}, uid={uid}, CMND=987654321098')


def test_tc255_ten_rong_va_phone_sai_chi_bao_ten(client, login, chk, actual):
    _tao_khach(client, login, cmnd='123456789012')
    r = client.post('/api/dang-ky-gian-hang', json=_yeu_cau(
        StoreName='', Phone='090123456'))
    chk.status(r, False)
    chk.msg(r, 'Tên cửa hàng không được để trống!')
    actual(f' message={r.get_json().get("message")} (E1 che E3)')


def test_tc256_description_501_khi_dang_pending(client, login, chk, actual):
    _gui_yeu_cau_hop_le(client, login)
    r = client.post('/api/dang-ky-gian-hang',
                    json=_yeu_cau(Description='M' * 501))
    chk.status(r, False)
    chk.msg(r, 'Mô tả không được vượt quá 500 ký tự!')
    actual(' validate du lieu chay truoc kiem tra trang thai pending')


# ── G1..G10: xét duyệt / từ chối ────────────────────────────────────────────
def test_tc257_admin_duyet_bi_tu_choi(client, login, chk, actual):
    _, _, shop = _gui_yeu_cau_hop_le(client, login)
    mgr = _extra_client()
    _dang_nhap(mgr, 'quanly1')
    req = _tim_yeu_cau(mgr, shop)
    assert req, f'Khong tim thay request cua shop {shop}'
    login('admin')
    r = client.post(f'/api/duyet-seller/{req["request_id"]}')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    actual(f' request_id={req["request_id"]} van cho quan ly xu ly')


def test_tc258_duyet_thieu_ma_yeu_cau(client, login, chk, actual):
    login('quanly1')
    # Route nhận <int:request_id> → dùng 0 để đại diện mã rỗng.
    r = client.post('/api/duyet-seller/0')
    chk.status(r, False)
    chk.msg(r, 'Thiếu mã yêu cầu!')
    actual(' request_id=0 duoc Bus hieu la thieu ma')


def test_tc260_duyet_lai_yeu_cau_da_duyet(client, login, chk, actual):
    _, _, shop = _gui_yeu_cau_hop_le(client, login)
    mgr = _extra_client()
    _dang_nhap(mgr, 'quanly1')
    req = _tim_yeu_cau(mgr, shop)
    assert req, f'Khong tim thay request cua shop {shop}'
    rid = req['request_id']
    first = mgr.post(f'/api/duyet-seller/{rid}')
    chk.status(first, True)
    r = mgr.post(f'/api/duyet-seller/{rid}')
    chk.status(r, False)
    chk.msg(r, 'Yêu cầu đã được xử lý trước đó!')
    actual(f' request_id={rid} duyet lan 2 bi tu choi')


def test_tc263_tu_choi_ly_do_khoang_trang(client, login, chk, actual):
    _, _, shop = _gui_yeu_cau_hop_le(client, login)
    mgr = _extra_client()
    _dang_nhap(mgr, 'quanly1')
    req = _tim_yeu_cau(mgr, shop)
    assert req, f'Khong tim thay request cua shop {shop}'
    r = mgr.post(f'/api/tu-choi-seller/{req["request_id"]}',
                 json={'ly_do': '   '})
    chk.status(r, False)
    chk.msg(r, 'Vui lòng nhập lý do từ chối!')
    actual(' ly_do toan khoang trang bi trim thanh rong')


def test_tc264_quan_ly_duyet_hop_le(client, login, chk, actual):
    uid, u, shop = _gui_yeu_cau_hop_le(client, login)
    mgr = _extra_client()
    _dang_nhap(mgr, 'quanly1')
    req = _tim_yeu_cau(mgr, shop)
    assert req, f'Khong tim thay request cua shop {shop}'
    r = mgr.post(f'/api/duyet-seller/{req["request_id"]}')
    chk.status(r, True)
    chk.msg(r, 'Đã duyệt! Gian hàng đã được mở')
    dang_nhap = _extra_client().post('/api/dang-nhap', json={
        'tendangnhap': u, 'mat_khau': 'abc123'})
    chk.status(dang_nhap, True)
    vai_tro = (dang_nhap.get_json().get('data') or {}).get('ten_vai_tro')
    actual(f' ten_vai_tro sau duyet={vai_tro}')
    assert vai_tro == 'Seller'
    new_client = _extra_client()
    _dang_nhap(new_client, u, 'abc123')
    store = new_client.get(f'/api/stores/by-user/{uid}')
    chk.status(store, True)
    actual(f' store cua user {uid} ton tai: {bool((store.get_json() or {}).get("data"))}')
    assert (store.get_json() or {}).get('data'), 'Store phai duoc mo'


def test_tc265_quan_ly_tu_choi_co_ly_do(client, login, chk, actual):
    uid, u, shop = _gui_yeu_cau_hop_le(client, login)
    mgr = _extra_client()
    _dang_nhap(mgr, 'quanly1')
    req = _tim_yeu_cau(mgr, shop)
    assert req, f'Khong tim thay request cua shop {shop}'
    r = mgr.post(f'/api/tu-choi-seller/{req["request_id"]}',
                 json={'ly_do': 'Hồ sơ chưa rõ ràng'})
    chk.status(r, True)
    chk.msg(r, 'Đã từ chối yêu cầu của người bán.')
    cap_nhat = _tim_yeu_cau(mgr, shop)
    actual(f' status sau tu choi={(cap_nhat or {}).get("status")}; ly_do={(cap_nhat or {}).get("reject_reason")}')
    assert cap_nhat and cap_nhat['status'] == 'rejected'
    assert cap_nhat['reject_reason'] == 'Hồ sơ chưa rõ ràng'
    new_client = _extra_client()
    _dang_nhap(new_client, u, 'abc123')
    phien = new_client.get('/api/phien')
    chk.status(phien, True)
    ma_quyen = (phien.get_json().get('data') or {}).get('ma_nhom_quyen')
    actual(f' ma_nhom_quyen sau tu choi={ma_quyen}')
    assert ma_quyen == 4, 'User khong duoc nang quyen Seller'


def test_tc266_admin_duyet_thieu_ma_bi_tu_choi(client, login, chk, actual):
    login('admin')
    r = client.post('/api/duyet-seller/0')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    actual(' F7 che F1a (gate quyen chay truoc kiem tra ma yeu cau)')
