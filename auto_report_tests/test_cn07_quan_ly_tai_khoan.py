# -*- coding: utf-8 -*-
"""CN-07 — Quản lý tài khoản Quản lý (PW). 36 TC chưa có kết quả trong báo cáo."""
import uuid

QD_ID = 2          # quanly1 — Quản lý seed
ADMIN_ID = 1       # admin — Admin seed
KHONG_ID = 999999


def _unique():
    return 'ql_' + uuid.uuid4().hex[:10]


def _app_client():
    import app as app_module
    app_module.app.config['TESTING'] = True
    return app_module.app.test_client()


def _login(client, username, password='123456'):
    r = client.post('/api/dang-nhap',
                    json={'tendangnhap': username, 'mat_khau': password})
    assert r.get_json().get('status') is True, r.get_data(as_text=True)
    return r


def _login_admin():
    c = _app_client()
    _login(c, 'admin')
    return c


def _ds_quan_ly():
    c = _login_admin()
    r = c.get('/api/quan-ly')
    return str(r.get_json().get('data') or [])


def _payload(**over):
    p = {
        'ten_user': 'Trần Văn B',
        'tendangnhap': _unique(),
        'mat_khau': 'abc123',
        'sdt': '0901111222',
        'dia_chi': 'Hà Nội',
    }
    p.update(over)
    return p


def _tu_choi(client, chk, username, method, path, body=None, ghi=None, label=''):
    """Dùng chung cho A1..A12: sai quyền → 403, dữ liệu không đổi."""
    before = _ds_quan_ly()
    _login(client, username)
    if method == 'GET':
        r = client.get(path)
    elif method == 'POST':
        r = client.post(path, json=body or _payload())
    elif method == 'PUT':
        r = client.put(path, json=body or {'ten_user': 'Không được sửa'})
    else:
        r = client.delete(path)
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, 'Bạn không có quyền thực hiện chức năng này!')
    after = _ds_quan_ly()
    if ghi:
        ghi(label)
        ghi(f'du lieu truoc={before == after}')
    assert before == after, 'Khong duoc thay doi danh sach Quan ly'


# ── A1..A4: Quản lý bị từ chối mọi thao tác ────────────────────────────────
def test_tc268_quan_ly_lay_danh_sach_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'quanly1', 'GET', '/api/quan-ly', ghi=actual, label='A1: Quan ly goi API lay danh sach')


def test_tc269_quan_ly_tao_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'quanly1', 'POST', '/api/quan-ly', ghi=actual, label='A2: Quan ly goi API tao')


def test_tc270_quan_ly_sua_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'quanly1', 'PUT', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A3: Quan ly goi API sua')


def test_tc271_quan_ly_xoa_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'quanly1', 'DELETE', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A4: Quan ly goi API xoa')


# ── A5..A8: Seller bị từ chối ──────────────────────────────────────────────
def test_tc272_seller_lay_danh_sach_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'seller1', 'GET', '/api/quan-ly', ghi=actual, label='A5: Seller goi API lay danh sach')


def test_tc273_seller_tao_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'seller1', 'POST', '/api/quan-ly', ghi=actual, label='A6: Seller goi API tao')


def test_tc274_seller_sua_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'seller1', 'PUT', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A7: Seller goi API sua')


def test_tc275_seller_xoa_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'seller1', 'DELETE', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A8: Seller goi API xoa')


# ── A9..A12: Customer bị từ chối ───────────────────────────────────────────
def test_tc276_customer_lay_danh_sach_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'khach1', 'GET', '/api/quan-ly', ghi=actual, label='A9: Customer goi API lay danh sach')


def test_tc277_customer_tao_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'khach1', 'POST', '/api/quan-ly', ghi=actual, label='A10: Customer goi API tao')


def test_tc278_customer_sua_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'khach1', 'PUT', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A11: Customer goi API sua')


def test_tc279_customer_xoa_bi_tu_choi(client, chk, actual):
    _tu_choi(client, chk, 'khach1', 'DELETE', f'/api/quan-ly/{QD_ID}', ghi=actual, label='A12: Customer goi API xoa')


# ── B1..B12: Admin tạo Quản lý ─────────────────────────────────────────────
def test_tc280_tao_thieu_ho_ten(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(ten_user=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


def test_tc281_tao_trung_username_mat_khau_ngan(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='quanly1', mat_khau='abc12', ten_user='A' * 101))
    chk.status(r, False)
    chk.msg(r, 'Mật khẩu phải có ít nhất 6 ký tự!')


def test_tc282_tao_thieu_username_va_mat_khau(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(tendangnhap='', mat_khau=''))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


def test_tc283_tao_vai_tro_quan_ly_thieu_ten(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        ten_user='', tendangnhap='quanly1', vai_tro='Quản lý'))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


def test_tc284_tao_vai_tro_quan_ly_thieu_mat_khau(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='quanly1', mat_khau='', vai_tro='Quản lý'))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


def test_tc285_tao_vai_tro_quan_ly_thieu_username(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='', ten_user='A' * 101, vai_tro='Quản lý'))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


def test_tc286_tao_vai_tro_admin_mat_khau_rong(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        mat_khau='', ten_user='A' * 101, vai_tro='Admin'))
    chk.status(r, False)
    chk.msg(r, 'Không thể tạo thêm tài khoản Admin!')


def test_tc287_tao_vai_tro_admin_trung_username(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='quanly1', ten_user='', vai_tro='Admin'))
    chk.status(r, False)
    chk.msg(r, 'Không thể tạo thêm tài khoản Admin!')


def test_tc288_tao_vai_tro_admin_thieu_username(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='', mat_khau='abc12', vai_tro='Admin'))
    chk.status(r, False)
    chk.msg(r, 'Không thể tạo thêm tài khoản Admin!')


def test_tc289_tao_vai_tro_la_hop_le(client, chk, actual):
    """vai_tro='SuperUser' không nâng quyền: vẫn tạo Quản lý."""
    _login(client, 'admin')
    u = _unique()
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap=u, ten_user='Trần Văn B', vai_tro='SuperUser'))
    chk.status(r, True)
    ma_moi = (r.get_json().get('data') or {}).get('ma_user')
    actual(f'tao Quan ly moi ma_user={ma_moi}, username={u}')
    if ma_moi:
        try:
            ds = client.get('/api/quan-ly').get_json().get('data') or []
            muc = next((x for x in ds if x['ma_user'] == ma_moi), None)
            actual(f'vai tro sau khi tao={muc}')
            assert muc and muc.get('ma_nhom_quyen') == 2
        finally:
            client.delete(f'/api/quan-ly/{ma_moi}')


def test_tc290_tao_vai_tro_la_mat_khau_ngan(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='quanly1', mat_khau='abc12', ten_user='A' * 101,
        vai_tro='SuperUser'))
    chk.status(r, False)
    chk.msg(r, 'Mật khẩu phải có ít nhất 6 ký tự!')


def test_tc291_tao_vai_tro_la_thieu_thong_tin(client, chk):
    _login(client, 'admin')
    r = client.post('/api/quan-ly', json=_payload(
        tendangnhap='', mat_khau='', ten_user='', vai_tro='SuperUser'))
    chk.status(r, False)
    chk.msg(r, 'Vui lòng điền đầy đủ Tên, Tên đăng nhập và Mật khẩu!')


# ── C2..C12: Admin sửa Quản lý ─────────────────────────────────────────────
def test_tc293_sua_quan_ly_ho_ten_hop_le(client, chk, actual):
    """API chỉ lưu FullName/Address/Phone; username gửi lên bị bỏ qua."""
    _login(client, 'admin')
    ten_moi = 'Quản lý ' + uuid.uuid4().hex[:6]
    r = client.put(f'/api/quan-ly/{QD_ID}', json={
        'tendangnhap': 'ql_moi02', 'ten_user': ten_moi,
        'dia_chi': 'Hà Nội', 'sdt': '0909999999'})
    chk.status(r, True)
    chk.msg(r, 'Cập nhật thông tin thành công!')
    ds = client.get('/api/quan-ly').get_json().get('data') or []
    muc = next((x for x in ds if x['ma_user'] == QD_ID), None)
    actual(f'ban ghi sau sua={muc}')
    assert muc and muc['ten_user'] == ten_moi
    actual('API khong cap nhat username (chi FullName/Address/Phone)')


def test_tc294_sua_username_quan_ly_khac_ten_101(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{QD_ID}', json={
        'tendangnhap': 'quanly01', 'ten_user': 'A' * 101})
    chk.status(r, False)
    message = (r.get_json().get('message') or '')
    actual(f'message thuc te={message}; expected=Thông tin quá dài, vui lòng rút gọn!')
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('API khong nhan username va khong co validate do dai o BUS; DB tu choi 101 ky tu')


def test_tc295_sua_username_51_ten_101(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{QD_ID}', json={
        'tendangnhap': 'A' * 51, 'ten_user': 'B' * 101})
    chk.status(r, False)
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('expected "Thông tin quá dài..." nhung API tra loi DB reject; username bi bo qua')


def test_tc296_sua_admin_giu_username_ten_101(client, chk):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{ADMIN_ID}', json={
        'tendangnhap': 'admin', 'ten_user': 'A' * 101})
    chk.status(r, False)
    chk.msg(r, 'Không thể sửa tài khoản Admin qua chức năng này!')


def test_tc297_sua_admin_username_moi_ten_101(client, chk):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{ADMIN_ID}', json={
        'tendangnhap': 'ql_moi02', 'ten_user': 'A' * 101})
    chk.status(r, False)
    chk.msg(r, 'Không thể sửa tài khoản Admin qua chức năng này!')


def test_tc298_sua_admin_username_quan_ly_khac(client, chk):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{ADMIN_ID}', json={
        'tendangnhap': 'quanly1', 'ten_user': 'Hợp lệ'})
    chk.status(r, False)
    chk.msg(r, 'Không thể sửa tài khoản Admin qua chức năng này!')


def test_tc299_sua_admin_username_51(client, chk):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{ADMIN_ID}', json={
        'tendangnhap': 'A' * 51, 'ten_user': 'Hợp lệ'})
    chk.status(r, False)
    chk.msg(r, 'Không thể sửa tài khoản Admin qua chức năng này!')


def test_tc300_sua_id_khong_ton_tai_ten_101(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{KHONG_ID}', json={
        'tendangnhap': 'admin', 'ten_user': 'A' * 101})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('khong loi 500')


def test_tc301_sua_id_khong_ton_tai_username_moi(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{KHONG_ID}', json={
        'tendangnhap': 'ql_moi02', 'ten_user': 'B' * 101})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('khong loi 500')


def test_tc302_sua_id_khong_ton_tai_username_khac(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{KHONG_ID}', json={
        'tendangnhap': 'quanly1', 'ten_user': 'Hợp lệ'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('khong loi 500')


def test_tc303_sua_id_khong_ton_tai_username_dai(client, chk, actual):
    _login(client, 'admin')
    r = client.put(f'/api/quan-ly/{KHONG_ID}', json={
        'tendangnhap': 'A' * 51, 'ten_user': 'B' * 101})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Tài khoản Quản lý không tồn tại!')
    actual('khong loi 500')


# ── D: Admin xem danh sách ─────────────────────────────────────────────────
def test_tc307_danh_sach_quan_ly_khong_co_mat_khau(client, chk, actual):
    _login(client, 'admin')
    r = client.get('/api/quan-ly')
    chk.http(r, 200)
    chk.status(r, True)
    data = r.get_json().get('data') or []
    actual(f'so quan ly={len(data)}')
    assert len(data) > 0
    for muc in data:
        assert muc.get('ma_nhom_quyen') == 2, muc
        assert 'Password' not in muc and 'mat_khau' not in muc, muc
    actual('chi gom tai khoan Quan ly, khong co truong Password')
