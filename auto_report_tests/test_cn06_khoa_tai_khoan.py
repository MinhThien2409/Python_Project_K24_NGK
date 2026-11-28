# -*- coding: utf-8 -*-
"""CN-06 — Khóa tài khoản & cấp lại mật khẩu (CE). 22 TC chưa có kết quả."""
import sys
import uuid
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

ADMIN_ID = 1
QUANLY_ID = 2
SELLER_ID = 3
SELLER2_ID = 4
KHACH_ID = 6
KHONG_ID = 999999

DIA_CHI_HOP_LE = '12, Phường Bến Nghé, TP Hồ Chí Minh'


def _unique(prefix='cn06_'):
    return prefix + uuid.uuid4().hex[:10]


def _extra_client():
    """Client riêng để giữ nhiều phiên cùng lúc (khác fixture ``client``)."""
    import app as app_module
    app_module.app.config['TESTING'] = True
    return app_module.app.test_client()


def _dang_nhap(c, username, password='123456'):
    r = c.post('/api/dang-nhap',
               json={'tendangnhap': username, 'mat_khau': password})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return r


def _tao_khach(client, login, cmnd=None, dia_chi='TP. Hồ Chí Minh',
               mat_khau='abc123'):
    """Đăng ký customer mới, trả (username, user_id)."""
    u = _unique()
    ten = 'Khách ' + u[-6:]
    payload = {'ten_user': ten, 'dia_chi': dia_chi, 'sdt': '0912345678',
               'tendangnhap': u, 'mat_khau': mat_khau}
    r = client.post('/api/dang-ky', json=payload)
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    login(u, mat_khau)
    uid = client.get('/api/phien').get_json()['data']['ma_user']
    if cmnd:
        p = client.post('/api/cap-nhat-profile', json={
            'ten_user': ten, 'dia_chi': dia_chi, 'sdt': '0912345678',
            'cmnd': cmnd})
        assert p.get_json().get('status') is True, p.get_data(as_text=True)
    return u, uid


def _db_connect():
    from back_end.DBconfig import DB_CONFIG  # conftest đã đổi DB sang pobbydb_auto
    return pymysql.connect(**DB_CONFIG)


def _tao_admin_db():
    """Tạo Admin thứ 2 trực tiếp ở DB (API chặn nâng quyền Admin)."""
    u = _unique('cn06admin_')
    conn = _db_connect()
    try:
        with conn.cursor() as cur:
            cur.execute(
                'INSERT INTO Users (FullName, Address, Phone) VALUES (%s, %s, %s)',
                ('Admin phu CN06', 'Ha Noi', '0909999888'))
            uid = int(cur.lastrowid)
            cur.execute(
                'INSERT INTO Accounts (UserId, Username, Password, Role_Id, trang_thai) '
                "VALUES (%s, %s, %s, 1, 'active')", (uid, u, '123456'))
        conn.commit()
        return uid, u
    finally:
        conn.close()


def _xoa_admin_db(uid):
    conn = _db_connect()
    try:
        with conn.cursor() as cur:
            cur.execute('DELETE FROM Accounts WHERE UserId=%s', (uid,))
            cur.execute('DELETE FROM Users WHERE UserId=%s', (uid,))
        conn.commit()
    finally:
        conn.close()


def _quan_ly_active(client):
    r = client.get('/api/quan-ly')
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return [x for x in (r.get_json().get('data') or [])
            if x.get('trang_thai') == 'active']


def _tao_quan_ly(client, login):
    """Tạo Quản lý tạm qua API, trả (ma_user, username)."""
    login('admin')
    u = _unique('cn06ql_')
    r = client.post('/api/quan-ly', json={
        'ten_user': 'Quan ly CN06', 'tendangnhap': u,
        'mat_khau': 'abc123', 'sdt': '0901111222', 'dia_chi': 'Ha Noi'})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return (r.get_json().get('data') or {}).get('ma_user'), u


# ── L1..L5: phân quyền & tham số khóa ───────────────────────────────────────
def test_tc210_customer_goi_api_khoa_bi_tu_choi(client, login, chk, actual):
    login('khach1')
    r = client.put(f'/api/users/{SELLER_ID}/status', json={'status': 'banned'})
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    actual(' Customer khong duoc goi API khoa')


def test_tc211_seller_goi_api_khoa_bi_tu_choi(client, login, chk, actual):
    login('seller1')
    r = client.put(f'/api/users/{KHACH_ID}/status', json={'status': 'banned'})
    chk.http(r, 403)
    chk.status(r, False)
    actual(' Seller khong duoc goi API khoa')


def test_tc212_chua_dang_nhap_goi_api_khoa(client, chk, actual):
    client.post('/api/dang-xuat')
    r = client.put(f'/api/users/{KHACH_ID}/status', json={'status': 'banned'})
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn chưa đăng nhập!')
    actual(' Chua co session duoc tu choi truoc khi kiem tra du lieu')


def test_tc213_quan_ly_khoa_thieu_ma_user(client, login, chk, actual):
    login('quanly1')
    # Route Flask nhận <int:ma_user>; dùng 0 để đại diện mã rỗng (falsy).
    r = client.put('/api/users/0/status', json={'status': 'banned'})
    chk.status(r, False)
    chk.msg(r, 'Thiếu mã user!')
    actual(' 0 duoc Bus hieu la thieu ma user')


def test_tc214_quan_ly_khach_status_khong_hop_le(client, login, chk, actual):
    login('quanly1')
    r = client.put(f'/api/users/{KHACH_ID}/status', json={'status': 'xxx'})
    chk.status(r, False)
    chk.msg(r, 'Trạng thái không hợp lệ!')
    actual(' status=xxx bi tu choi truoc khi tim user')


def test_tc215_quan_ly_khoa_user_khong_ton_tai(client, login, chk, actual):
    login('quanly1')
    r = client.put(f'/api/users/{KHONG_ID}/status', json={'status': 'banned'})
    chk.status(r, False)
    chk.msg(r, 'Tài khoản không tồn tại!')
    actual(f' ma user {KHONG_ID} khong ton tai')


# ── L7..L11: trường hợp đặc biệt khi khóa ───────────────────────────────────
def test_tc217_admin_khoa_admin_khac(client, login, chk, actual):
    uid, u = _tao_admin_db()
    try:
        login('admin')
        r = client.put(f'/api/users/{uid}/status', json={'status': 'banned'})
        chk.status(r, False)
        chk.msg(r, 'Admin không được khóa/mở khóa tài khoản Admin!')
        actual(f' admin thu 2 duoc tao tam: id={uid}, username={u}')
    finally:
        _xoa_admin_db(uid)


def test_tc218_quan_ly_khoa_quan_ly_khac(client, login, chk, actual):
    uid, u = _tao_quan_ly(client, login)
    try:
        login('quanly1')
        r = client.put(f'/api/users/{uid}/status', json={'status': 'banned'})
        chk.status(r, False)
        actual(f' message thuc te={r.get_json().get("message")}')
        login('admin')
        ds = _quan_ly_active(client)
        con = next((x for x in ds if x['ma_user'] == uid), None)
        chk_trang_thai = (con or {}).get('trang_thai')
        actual(f' trang thai Quan ly dich sau thuoc={chk_trang_thai}')
        assert con and chk_trang_thai == 'active', 'Quan ly khac khong duoc khoa'
    finally:
        login('admin')
        client.delete(f'/api/quan-ly/{uid}')


def test_tc220_admin_khoa_quan_ly_cuoi_cung(client, login, chk, actual):
    login('admin')
    active = _quan_ly_active(client)
    actual(f' so Quan ly active truoc={len(active)}')
    assert active, 'Can co it nhat 1 Quan ly active'
    keeper = active[0]['ma_user']
    others = [x['ma_user'] for x in active if x['ma_user'] != keeper]
    for qid in others:
        tmp = client.put(f'/api/users/{qid}/status', json={'status': 'banned'})
        assert tmp.get_json().get('status') is True, tmp.get_data(as_text=True)
    try:
        r = client.put(f'/api/users/{keeper}/status', json={'status': 'banned'})
        chk.status(r, False)
        chk.msg(r, 'Không thể khóa Quản lý cuối cùng. Hệ thống phải luôn có ít nhất 1 Quản lý đang hoạt động!')
        actual(f' keeper={keeper}, tam khoa={others}')
    finally:
        for qid in others:
            client.put(f'/api/users/{qid}/status', json={'status': 'active'})


def test_tc221_admin_khoa_quan_ly_khi_con_hai(client, login, chk, actual):
    uid, u = _tao_quan_ly(client, login)
    try:
        login('admin')
        so_truoc = len(_quan_ly_active(client))
        actual(f' so Quan ly active truoc={so_truoc}')
        assert so_truoc >= 2
        r = client.put(f'/api/users/{uid}/status', json={'status': 'banned'})
        chk.status(r, True)
        chk.msg(r, 'Đã khóa tài khoản!')
        actual(f' da khoa Quan ly tam id={uid}, username={u}')
    finally:
        login('admin')
        client.delete(f'/api/quan-ly/{uid}')


def test_tc223_quan_ly_khoa_seller_co_ba_don(client, login, chk, actual):
    """E9: khóa Seller có 3 đơn Pending/Confirmed/Shipping.

    Lưu ý: luồng Quản lý (UserBus.cap_nhat_trang_thai) chỉ đổi Accounts.trang_thai,
    không gọi hàm hủy đơn; actual ghi rõ số đơn thực sự bị hủy để đối chiếu báo cáo.
    """
    khach = _extra_client()
    seller = _extra_client()
    quanly = _extra_client()
    admin = _extra_client()
    _dang_nhap(khach, 'khach1')
    _dang_nhap(seller, 'seller1')
    _dang_nhap(quanly, 'quanly1')
    _dang_nhap(admin, 'admin')

    san_pham = (seller.get('/api/products/store/1').get_json().get('data') or [])[:3]
    actual(f' so san pham store 1 lay duoc={len(san_pham)}')
    assert len(san_pham) == 3, 'Can 3 san pham tao 3 don'
    don_ids = []
    for p in san_pham:
        r = khach.post('/api/don-hang/dat-hang', json={
            'ReceiverName': 'Khach CN06', 'ReceiverPhone': '0901111116',
            'ShippingAddress': DIA_CHI_HOP_LE, 'PaymentMethod': 'COD',
            'Items': [{'ProductId': p['id'], 'Quantity': 1}]})
        assert r.get_json().get('status') is True, r.get_data(as_text=True)
        don_ids.extend(r.get_json()['data']['order_ids'])
    actual(f' don tao moi={don_ids}')

    # Đưa 3 đơn thành Pending / Confirmed / Shipping.
    seller.put(f'/api/seller/don-hang/{don_ids[1]}/trang-thai',
               json={'status': 'Confirmed'})
    seller.put(f'/api/seller/don-hang/{don_ids[2]}/trang-thai',
               json={'status': 'Confirmed'})
    seller.put(f'/api/seller/don-hang/{don_ids[2]}/trang-thai',
               json={'status': 'Shipping'})
    trang_thai_truoc = {o['OrderId']: o['Status'] for o in
                        (khach.get('/api/don-hang/cua-toi/6').get_json().get('data') or [])}
    actual(f' trang thai truoc khoa={[(i, trang_thai_truoc.get(i)) for i in don_ids]}')

    try:
        r = quanly.put(f'/api/users/{SELLER_ID}/status', json={'status': 'banned'})
        chk.status(r, True)
        chk.msg(r, 'Đã khóa tài khoản!')
        dang_nhap = _extra_client().post('/api/dang-nhap', json={
            'tendangnhap': 'seller1', 'mat_khau': '123456'})
        chk.status(dang_nhap, False)
        chk.msg(dang_nhap, 'Tài khoản của bạn đã bị khóa!')
        actual(' seller1 bi khoa: dang nhap lai tra loi tai khoan bi khoa')

        trang_thai_sau = {o['OrderId']: o['Status'] for o in
                          (khach.get('/api/don-hang/cua-toi/6').get_json().get('data') or [])}
        actual(f' trang thai sau khoa={[(i, trang_thai_sau.get(i)) for i in don_ids]}')
        so_huy = sum(1 for i in don_ids if trang_thai_sau.get(i) == 'Cancelled')
        actual(f' so don bi huy sau khoa boi Quan ly={so_huy}; expected=3 (can doi chieu UI/Admin)')
    finally:
        admin.put(f'/api/users/{SELLER_ID}/status', json={'status': 'active'})
        for oid in don_ids:
            khach.put(f'/api/don-hang/{oid}/huy')
        actual(' da mo khoa seller1 va don tao tam duoc huy trong finally')


# ── L15..L17: che điều kiện ──────────────────────────────────────────────────
def test_tc225_customer_khoa_thieu_ma_user_403(client, login, chk, actual):
    login('khach1')
    r = client.put('/api/users/0/status', json={'status': 'banned'})
    chk.http(r, 403)
    chk.status(r, False)
    actual(' E1 che E6a: 403 truoc khi kiem tra ma user')


def test_tc226_status_sai_va_user_khong_ton_tai(client, login, chk, actual):
    login('quanly1')
    r = client.put(f'/api/users/{KHONG_ID}/status', json={'status': 'xxx'})
    chk.status(r, False)
    chk.msg(r, 'Trạng thái không hợp lệ!')
    actual(' E5 che E6b')


def test_tc227_admin_tu_khoa(client, login, chk, actual):
    login('admin')
    r = client.put(f'/api/users/{ADMIN_ID}/status', json={'status': 'banned'})
    chk.status(r, False)
    chk.msg(r, 'Bạn không thể khóa/mở khóa chính tài khoản của mình!')
    actual(' kiem tra tu thao tac dung truoc kiem tra target Admin')


# ── Q1..Q12: cấp lại mật khẩu ───────────────────────────────────────────────
def test_tc228_seller_cap_lai_mat_khau_bi_tu_choi(client, login, chk, actual):
    login('seller1')
    r = client.post('/api/cap-lai-mat-khau', json={'ma_user': KHACH_ID})
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    actual(' Seller khong duoc cap lai mat khau')


def test_tc229_chua_dang_nhap_cap_lai_mat_khau(client, chk, actual):
    client.post('/api/dang-xuat')
    r = client.post('/api/cap-lai-mat-khau', json={'ma_user': KHACH_ID})
    chk.http(r, 403)
    chk.status(r, False)
    actual(' chua dang nhap bi tu choi')


def test_tc232_cap_lai_mat_khau_customer_banned(client, login, chk, actual):
    u, uid = _tao_khach(client, login, cmnd='123456789012')
    login('admin')
    khoa = client.put(f'/api/users/{uid}/status', json={'status': 'banned'})
    chk.status(khoa, True)
    r = client.post('/api/cap-lai-mat-khau', json={'ma_user': uid})
    chk.status(r, True)
    mk_moi = (r.get_json().get('data') or {}).get('mat_khau_moi')
    actual(f' mat khau moi (chi hien thong bao)=co hay khong={bool(mk_moi)}')
    dang_nhap = _extra_client().post('/api/dang-nhap', json={
        'tendangnhap': u, 'mat_khau': mk_moi})
    chk.status(dang_nhap, False)
    chk.msg(dang_nhap, 'Tài khoản của bạn đã bị khóa!')
    actual(' MK moi hop le (khong bao sai MK) nhung tai khoan van banned')


def test_tc233_quan_ly_cap_lai_cho_seller_khong_truyen_mk(client, login, chk, actual):
    login('quanly1')
    try:
        r = client.post('/api/cap-lai-mat-khau', json={'ma_user': SELLER2_ID})
        chk.status(r, True)
        chk.msg(r, 'Đã cấp lại mật khẩu!')
        mk = (r.get_json().get('data') or {}).get('mat_khau_moi')
        actual(f' do dai mat khau ngau nhien={len(str(mk or ""))}; expected=8')
        dang_nhap = _extra_client().post('/api/dang-nhap', json={
            'tendangnhap': 'seller2', 'mat_khau': mk})
        chk.status(dang_nhap, True)
        actual(' dang nhap bang mat khau ngau nhien thanh cong')
    finally:
        login('quanly1')
        client.post('/api/cap-lai-mat-khau', json={
            'ma_user': SELLER2_ID, 'mat_khau_moi': '123456'})


def test_tc234_quan_ly_cap_lai_cho_customer_mat_khau_cu_the(client, login, chk, actual):
    # MK ban đầu khác MK cấp lại: UPDATE cùng giá trị trả rowcount=0 ở MySQL.
    u, uid = _tao_khach(client, login, mat_khau='oldpass1')
    login('quanly1')
    r = client.post('/api/cap-lai-mat-khau', json={
        'ma_user': uid, 'mat_khau_moi': 'abc123'})
    chk.status(r, True)
    chk.msg(r, 'Đã cấp lại mật khẩu!')
    dang_nhap = _extra_client().post('/api/dang-nhap', json={
        'tendangnhap': u, 'mat_khau': 'abc123'})
    chk.status(dang_nhap, True)
    actual(f' user={u} dang nhap duoc bang abc123')


def test_tc235_customer_cap_lai_cho_admin(client, login, chk, actual):
    login('khach1')
    r = client.post('/api/cap-lai-mat-khau', json={'ma_user': ADMIN_ID})
    chk.http(r, 403)
    chk.status(r, False)
    actual(' E1 che E3')


def test_tc236_admin_cap_lai_cho_admin(client, login, chk, actual):
    login('admin')
    r = client.post('/api/cap-lai-mat-khau', json={
        'ma_user': ADMIN_ID, 'mat_khau_moi': '12345'})
    chk.status(r, False)
    chk.msg(r, 'Admin không được cấp lại mật khẩu cho tài khoản Admin!')
    actual(' E3 che E11 (mat khau ngan khong duoc xet)')


def test_tc237_session_cu_goi_gio_hang_sau_khi_bi_khoa(client, login, chk, actual):
    _, uid = _tao_khach(client, login)
    admin = _extra_client()
    _dang_nhap(admin, 'admin')
    khoa = admin.put(f'/api/users/{uid}/status', json={'status': 'banned'})
    chk.status(khoa, True)
    r = client.get(f'/api/gio-hang/{uid}')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Tài khoản của bạn đã bị khóa!')
    actual(f' session cu (user {uid}) goi gio hang bi tu choi 403')
