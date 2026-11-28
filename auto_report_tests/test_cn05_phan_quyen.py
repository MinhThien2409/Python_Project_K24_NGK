# -*- coding: utf-8 -*-
"""CN-05 — Phân quyền truy cập API (DT). 15 TC chưa có kết quả trong Excel."""
import uuid

import app as app_module

KHONG_CO_QUYEN = 'Bạn không có quyền thực hiện chức năng này!'
CHUA_DANG_NHAP = 'Bạn chưa đăng nhập!'
KHAC_TAI_KHOAN = 'Không thể thao tác trên tài khoản khác!'
BANNED = 'Tài khoản của bạn đã bị khóa!'


def _fresh_client():
    return app_module.app.test_client()


def _register(client, prefix='cn05_'):
    username = prefix + uuid.uuid4().hex[:10]
    r = client.post('/api/dang-ky', json={
        'ten_user': 'User CN05',
        'dia_chi': 'Hà Nội',
        'sdt': '0901234567',
        'tendangnhap': username,
        'mat_khau': 'abc123',
    })
    assert r.status_code == 200 and r.get_json().get('status') is True, \
        f'Không tạo được user phụ trợ: {r.get_data(as_text=True)[:300]}'
    return username


def _my_id(client):
    r = client.get('/api/phien')
    assert r.get_json() and r.get_json().get('status') is True
    return r.get_json()['data']['ma_user']


def test_tc151_khach_chua_dang_nhap_get_users(client, chk, actual):
    """Khách ẩn danh → GET /api/users bị 403."""
    client.post('/api/dang-xuat')
    r = client.get('/api/users')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, CHUA_DANG_NHAP)
    actual('DB khong thay doi (chi doc danh sach bi tu choi)')


def test_tc153_seller_get_users_bi_tu_choi(client, login, chk, actual):
    """Seller → GET /api/users bị 403."""
    d = login('seller1', '123456')
    chk.status(d, True)
    r = client.get('/api/users')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    actual(f'phan hoi: {r.get_json()}')


def test_tc154_quan_ly_get_users_duoc_phep(client, login, chk, actual):
    """Quản lý → GET /api/users trả 200 kèm danh sách."""
    d = login('quanly1', '123456')
    chk.status(d, True)
    r = client.get('/api/users')
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json() or {}).get('data')
    actual(f'so tai khoan tra ve={len(data) if isinstance(data, list) else type(data)}')
    assert isinstance(data, list) and len(data) > 0


def test_tc155_admin_get_users_duoc_phep(client, login, chk, actual):
    """Admin → GET /api/users trả 200 kèm danh sách."""
    d = login('admin', '123456')
    chk.status(d, True)
    r = client.get('/api/users')
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json() or {}).get('data')
    actual(f'so tai khoan tra ve={len(data) if isinstance(data, list) else type(data)}')
    assert isinstance(data, list) and len(data) > 0


def test_tc156_quan_ly_post_quan_ly_bi_tu_choi(client, login, chk, actual):
    """Quản lý → POST /api/quan-ly bị 403 (chỉ Admin)."""
    d = login('quanly1', '123456')
    chk.status(d, True)
    r = client.post('/api/quan-ly', json={
        'ten_user': 'Khong duoc tao',
        'tendangnhap': 'cn05_bi_' + uuid.uuid4().hex[:8],
        'mat_khau': 'abc123',
        'sdt': '0901234567',
    })
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    actual(f'khong co tai khoan Quan ly moi duoc tao: {r.get_json()}')


def test_tc157_admin_post_quan_ly_thanh_cong(client, login, chk, actual):
    """Admin → POST /api/quan-ly tạo tài khoản Quản lý (HTTP 200)."""
    d = login('admin', '123456')
    chk.status(d, True)
    username = 'cn05_ql_' + uuid.uuid4().hex[:8]
    r = client.post('/api/quan-ly', json={
        'ten_user': 'Quản lý CN05',
        'tendangnhap': username,
        'mat_khau': 'abc123',
        'sdt': '0901234567',
        'dia_chi': 'Hà Nội',
    })
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã tạo tài khoản Quản lý!')
    actual(f'tao Quan ly: {r.get_json()}')
    ds = client.get('/api/quan-ly')
    chk.http(ds, 200)
    items = (ds.get_json() or {}).get('data') or []
    found = [x for x in items if x.get('tendangnhap') == username]
    actual(f'tim thay tai khoan moi trong /api/quan-ly: {found}')
    assert found and found[0].get('ten_nhom_quyen') == 'Quản lý'
    new_client = _fresh_client()
    nd = new_client.post('/api/dang-nhap',
                         json={'tendangnhap': username, 'mat_khau': 'abc123'})
    chk.status(nd, True)
    assert (nd.get_json() or {}).get('data', {}).get('ten_vai_tro') == 'Quản lý'


def test_tc158_admin_post_categories_bi_tu_choi(client, login, chk, actual):
    """Admin → POST /api/categories bị 403 (chỉ Quản lý được ghi)."""
    d = login('admin', '123456')
    chk.status(d, True)
    name = 'cn05_admin_' + uuid.uuid4().hex[:6]
    r = client.post('/api/categories', json={'name': name})
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    cats = client.get('/api/categories').get_json()
    names = str(cats.get('data') or '')
    actual(f'khong co danh muc {name} duoc tao; so danh muc={len(cats.get("data") or [])}')
    assert name not in names


def test_tc159_quan_ly_post_categories_thanh_cong(client, login, chk, actual):
    """Quản lý → POST /api/categories trả 200."""
    d = login('quanly1', '123456')
    chk.status(d, True)
    name = 'cn05_ql_' + uuid.uuid4().hex[:6]
    r = client.post('/api/categories', json={'name': name, 'phi_san': 0})
    chk.http(r, 200)
    chk.status(r, True)
    chk.msg(r, 'Đã thêm danh mục')
    actual(f'tao danh muc: {r.get_json()}')
    cats = client.get('/api/categories').get_json()
    names = [x.get('category_name') for x in (cats.get('data') or [])]
    actual(f'danh muc trong DB co {name}: {name in names}')
    assert name in names


def test_tc160_customer_get_seller_san_pham_bi_tu_choi(client, login, chk, actual):
    """Customer → GET /api/seller/san-pham bị 403."""
    d = login('khach1', '123456')
    chk.status(d, True)
    r = client.get('/api/seller/san-pham')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    actual(f'khong tra du lieu san pham cua seller: {r.get_json()}')


def test_tc161_seller_get_seller_san_pham_chi_shop_minh(client, login, chk, actual):
    """Seller → GET /api/seller/san-pham trả 200, chỉ sản phẩm shop mình."""
    d = login('seller1', '123456')
    chk.status(d, True)
    store = client.get('/api/seller/trang-shop')
    chk.http(store, 200)
    store_id = ((store.get_json() or {}).get('data') or {}).get('store_id')
    r = client.get('/api/seller/san-pham')
    chk.http(r, 200)
    chk.status(r, True)
    items = (r.get_json() or {}).get('data') or []
    store_ids = sorted({x.get('store_id') for x in items})
    actual(f'store cua seller1={store_id}; so san pham={len(items)}; store_id tra ve={store_ids}')
    assert isinstance(items, list) and len(items) > 0
    assert store_ids == [store_id]


def test_tc162_customer_duyet_seller_bi_tu_choi(client, login, chk, actual):
    """Customer → POST /api/duyet-seller/1 bị 403."""
    d = login('khach1', '123456')
    chk.status(d, True)
    r = client.post('/api/duyet-seller/1')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    actual(f'khong duyet duoc yeu cau: {r.get_json()}')


def test_tc163_admin_duyet_seller_bi_tu_choi(client, login, chk, actual):
    """Admin → POST /api/duyet-seller/1 bị 403 (chỉ Quản lý được duyệt)."""
    d = login('admin', '123456')
    chk.status(d, True)
    r = client.post('/api/duyet-seller/1')
    chk.http(r, 403)
    chk.status(r, False)
    chk.msg(r, KHONG_CO_QUYEN)
    actual(f'khong duyet duoc yeu cau: {r.get_json()}')


def test_tc164_tai_khoan_banned_goi_api_nghiep_vu(client, chk, actual):
    """Cookie cũ của tài khoản bị khóa → 403 với thông báo khóa."""
    username = _register(client)
    d = client.post('/api/dang-nhap',
                    json={'tendangnhap': username, 'mat_khau': 'abc123'})
    chk.status(d, True)
    uid = _my_id(client)
    actual(f'uid={uid}; dang nhap thanh cong truoc khi khoa')
    admin = _fresh_client()
    admin.post('/api/dang-nhap', json={'tendangnhap': 'admin', 'mat_khau': '123456'})
    ban = admin.put(f'/api/users/{uid}/status', json={'status': 'banned'})
    actual(f'khoa tai khoan: HTTP={ban.status_code} {ban.get_json()}')
    assert ban.get_json().get('status') is True
    try:
        r = client.get('/api/thong-bao/cua-toi')
        chk.http(r, 403)
        chk.status(r, False)
        chk.msg(r, BANNED)
        actual('cookie cu van gui len nhung bi gate chan; khong doc duoc du lieu')
    finally:
        admin.put(f'/api/users/{uid}/status', json={'status': 'active'})


def test_tc165_seller_gui_body_nang_quyen(client, login, chk, actual):
    """Seller gửi Role=Admin/StoreId khác → vẫn xử lý theo phiên Seller."""
    d = login('seller1', '123456')
    chk.status(d, True)
    body_admin = {'Role': 'Admin', 'StoreId': 2, 'ten_user': 'Khong duoc tao',
                  'tendangnhap': 'cn05_elevate_' + uuid.uuid4().hex[:6],
                  'mat_khau': 'abc123'}
    r1 = client.post('/api/quan-ly', json=body_admin)
    chk.http(r1, 403, 'POST /api/quan-ly: ')
    chk.msg(r1, KHONG_CO_QUYEN, 'POST /api/quan-ly: ')
    r2 = client.post('/api/categories',
                     json={'Role': 'Admin', 'StoreId': 2,
                           'name': 'cn05_elevate_' + uuid.uuid4().hex[:6]})
    chk.http(r2, 403, 'POST /api/categories: ')
    r3 = client.get('/api/stores/by-user/6',
                    json={'Role': 'Admin', 'StoreId': 1})
    chk.http(r3, 403, 'GET /api/stores/by-user/6: ')
    chk.msg(r3, KHAC_TAI_KHOAN, 'GET /api/stores/by-user/6: ')
    p = client.get('/api/phien')
    info = (p.get_json() or {}).get('data') or {}
    actual(f'van la phiên {info.get("ten_vai_tro")} (ma_user={info.get("ma_user")}); '
           'body Role/StoreId bi bo qua')
    assert info.get('ten_vai_tro') == 'Seller'


def test_tc166_user_a_goi_api_cua_user_b(client, login, chk, actual):
    """Dùng cookie A, truyền id của B → 403, không lộ dữ liệu của B."""
    d = login('khach1', '123456')
    chk.status(d, True)
    a_id = _my_id(client)
    b_id = a_id + 1
    actual(f'User A id={a_id}; thu truy cap id cua User B={b_id}')
    assert b_id != a_id
    paths = [
        ('GET', f'/api/gio-hang/{b_id}'),
        ('GET', f'/api/don-hang/cua-toi/{b_id}'),
        ('GET', f'/api/stores/by-user/{b_id}'),
    ]
    for method, path in paths:
        r = getattr(client, method.lower())(path)
        chk.http(r, 403, path + ': ')
        chk.status(r, False, path + ': ')
        chk.msg(r, KHAC_TAI_KHOAN, path + ': ')
        raw = r.get_data(as_text=True)
        actual(f'{path}: khong chua du lieu cua B ({raw[:160]})')
        assert 'tendangnhap' not in raw
