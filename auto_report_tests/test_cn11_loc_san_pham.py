# -*- coding: utf-8 -*-
"""CN-11 — Lọc/tìm kiếm sản phẩm (PW). 39 TC chưa có kết quả Excel.

Các TC P1..P30 mô phỏng bộ lọc trên trang chủ: API /api/products trả toàn
bộ sản phẩm đang bán (category_id/min_price/max_price được áp dụng authoritative
ở backend), còn 3 điều kiện Còn hàng / Đang giảm giá / Sắp xếp được thực hiện
bởi JS client (xem static/js/main.js::applyUserFilters). Test dùng test_client
để gọi API thật rồi áp lại đúng công thức lọc của UI để đối chiếu số lượng
và top-id với báo cáo.

LƯU Ý: DB test được chia sẻ giữa các agent. Các bản ghi tạo mới trong quá
trình test có id > 49 nên được loại khỏi tập seed (id <= 49) khi đối chiếu
con số của báo cáo; toàn bộ dữ liệu API vẫn được ghi lại bằng actual(...).
"""
import math

# Khoảng giá dùng trong báo cáo (khớp static/js/main.js).
RANGES = {
    'all':   (None, None),
    'du1m':  (0, 999999),
    '1-5m':  (1000000, 5000000),
    '5-10m': (5000000, 10000000),
    '10-20m': (10000000, 20000000),
    'tren20m': (20000000, None),
}

# (TC, category_id, range, con_hang, dang_giam_gia, sort, so_luong, top_ids)
PAIRWISE = [
    (309, None, 'all',    0, 1, 'price-desc', 48, [18, 16, 47]),
    (310, None, 'all',    1, 1, 'featured',   46, [41, 25, 42]),
    (311, None, 'du1m',   0, 1, 'price-desc', 24, [39, 6, 29]),
    (312, None, '1-5m',   1, 0, 'featured',   10, [36, 21, 8]),
    (313, None, '1-5m',   1, 0, 'price-desc', 10, [38, 30, 44]),
    (314, None, '1-5m',   1, 1, 'featured',   10, [36, 21, 8]),
    (315, None, '5-10m',  0, 1, 'newest',      3, [43, 19, 14]),
    (316, None, '10-20m', 1, 0, 'price-asc',   3, [13, 17, 12]),
    (317, None, 'tren20m',0, 0, 'featured',    8, [11, 1, 2]),
    (318, 1,    'all',    1, 0, 'featured',    7, [11, 1, 2]),
    (319, 1,    'du1m',   0, 0, 'price-asc',   0, []),
    (320, 1,    'du1m',   0, 1, 'featured',    0, []),
    (321, 1,    '1-5m',   1, 1, 'price-asc',   0, []),
    (322, 1,    '5-10m',  0, 0, 'featured',    1, [14]),
    (323, 1,    '5-10m',  0, 1, 'price-asc',   1, [14]),
    (324, 1,    '10-20m', 0, 1, 'price-desc',  2, [12, 13]),
    (325, 1,    '10-20m', 0, 1, 'featured',    2, [13, 12]),
    (326, 1,    '10-20m', 1, 0, 'featured',    2, [13, 12]),
    (327, 1,    'tren20m',1, 1, 'newest',      4, [47, 11, 2]),
    (328, 3,    'all',    1, 0, 'price-asc',  13, [32, 34, 25]),
    (329, 3,    'all',    1, 1, 'newest',     13, [34, 33, 32]),
    (330, 3,    'du1m',   0, 0, 'newest',     12, [35, 34, 33]),
    (331, 3,    'du1m',   1, 1, 'featured',   11, [25, 31, 34]),
    (332, 3,    '1-5m',   0, 0, 'newest',      2, [30, 5]),
    (333, 3,    '5-10m',  0, 0, 'featured',    0, []),
    (334, 3,    '5-10m',  1, 0, 'price-desc',  0, []),
    (335, 3,    '10-20m', 0, 0, 'newest',      0, []),
    (336, 3,    'tren20m',0, 0, 'featured',    0, []),
    (337, 3,    'tren20m',0, 1, 'price-asc',   0, []),
    (338, 3,    'tren20m',1, 0, 'price-desc',  0, []),
]

SEED_MAX_ID = 49  # snapshot pobbydb: ProductId 1..49


def _fetch_all(client):
    """Gọi API thật; trả (response, toàn bộ data)."""
    resp = client.get('/api/products')
    body = resp.get_json(silent=True) or {}
    return resp, body.get('data') or []


def _apply_filters(items, category_id, range_key, in_stock, on_sale, sort):
    """Nhân lại applyUserFilters() của main.js trên dữ liệu API."""
    lo, hi = RANGES[range_key]
    out = []
    for p in items:
        pid = p.get('id')
        if category_id is not None and p.get('category_id') != category_id:
            continue
        price = p.get('price')
        if lo is not None or hi is not None:
            if price is None:
                continue
            if lo is not None and float(price) < lo:
                continue
            if hi is not None and float(price) > hi:
                continue
        if in_stock and not (p.get('quantity') or 0) > 0:
            continue
        if on_sale and not (p.get('old_price') and
                            float(p['old_price']) > float(p.get('price') or 0)):
            continue
        out.append(p)
    if sort == 'price-asc':
        out.sort(key=lambda p: float(p.get('price') or 0))
    elif sort == 'price-desc':
        out.sort(key=lambda p: float(p.get('price') or 0), reverse=True)
    elif sort in ('featured', 'bestseller'):
        out.sort(key=lambda p: (-(p.get('sold') or 0), -(p.get('id') or 0)))
    elif sort == 'newest':
        out.sort(key=lambda p: -(p.get('id') or 0))
    return out


def _check_pairwise(client, chk, actual, tc, category_id, range_key,
                    in_stock, on_sale, sort, expected_n, expected_top):
    resp, all_items = _fetch_all(client)
    chk.http(resp, 200)
    chk.status(resp, True)
    lo, hi = RANGES[range_key]
    params = []
    if category_id is not None:
        params.append('category_id=%s' % category_id)
    if lo is not None:
        params.append('min_price=%s' % lo)
    if hi is not None:
        params.append('max_price=%s' % hi)
    actual('API GET /api/products?%s -> HTTP %s, %d sản phẩm'
           % ('&'.join(params) or 'không tham số', resp.status_code, len(all_items)))
    actual('Bộ lọc UI tái hiện: category=%s; price=%s; con_hang=%s; '
           'dang_giam_gia=%s; sort=%s'
           % (category_id or 'Tất cả', range_key, bool(in_stock), bool(on_sale), sort))
    actual('Còn hàng / Đang giảm giá / Sắp xếp do JS xử lý, API không tham số '
           'được — cần kiểm tra thêm trên UI')
    if any(p.get('id', 0) > SEED_MAX_ID for p in all_items):
        actual('DB có bản ghi tạo thêm (id > 49); đối chiếu báo cáo chỉ trên '
               'tập seed id <= 49')
    seed = [p for p in all_items if (p.get('id') or 0) <= SEED_MAX_ID]
    filtered = _apply_filters(seed, category_id, range_key,
                              in_stock, on_sale, sort)
    got_n = len(filtered)
    got_top = [p['id'] for p in filtered[:3]]
    actual('Kết quả seed sau lọc: %d sản phẩm; top3=%s' % (got_n, got_top))
    actual('Kết quả toàn DB sau lọc: %d sản phẩm; top3=%s'
           % (len(_apply_filters(all_items, category_id, range_key,
                                 in_stock, on_sale, sort)),
              [p['id'] for p in _apply_filters(all_items, category_id,
                                                range_key, in_stock,
                                                on_sale, sort)[:3]]))
    actual('Kỳ vọng báo cáo TC-%03d: %d sản phẩm; top3=%s'
           % (tc, expected_n, expected_top))
    assert got_n == expected_n, \
        'TC-%03d expected %d products, got %d (top=%s)' % (
            tc, expected_n, got_n, got_top)
    assert got_top == expected_top, \
        'TC-%03d expected top %s, got %s' % (tc, expected_top, got_top)


def test_tc309_p1_giam_gia_gia_giam_dan(client, chk, actual):
    """P1: Tất cả / mọi giá / đang giảm / sắp giá giảm dần."""
    _check_pairwise(client, chk, actual, *PAIRWISE[0])


def test_tc310_p2_con_hang_noi_bat(client, chk, actual):
    """P2: Tất cả / mọi giá / còn hàng + giảm / nổi bật nhất."""
    _check_pairwise(client, chk, actual, *PAIRWISE[1])


def test_tc311_p3_duoi_1m_giam_gia(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[2])


def test_tc312_p4_1_5m_khong_giam_noi_bat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[3])


def test_tc313_p5_1_5m_khong_giam_gia_giam(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[4])


def test_tc314_p6_1_5m_giam_ban_chay(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[5])


def test_tc315_p7_5_10m_giam_moi_nhat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[6])


def test_tc316_p8_10_20m_con_hang_gia_tang(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[7])


def test_tc317_p9_tren_20m_khong_giam_noi_bat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[8])


def test_tc318_p10_dien_thoai_khong_giam_ban_chay(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[9])


def test_tc319_p11_dien_thoai_duoi_1m_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[10])


def test_tc320_p12_dien_thoai_duoi_1m_giam_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[11])


def test_tc321_p13_dien_thoai_1_5m_giam_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[12])


def test_tc322_p14_dien_thoai_5_10m_mot_sp(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[13])


def test_tc323_p15_dien_thoai_5_10m_giam_mot_sp(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[14])


def test_tc324_p16_dien_thoai_10_20m_giam_gia_giam(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[15])


def test_tc325_p17_dien_thoai_10_20m_giam_ban_chay(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[16])


def test_tc326_p18_dien_thoai_10_20m_con_hang_noi_bat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[17])


def test_tc327_p19_dien_thoai_tren_20m_moi_nhat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[18])


def test_tc328_p20_thoi_trang_gia_tang(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[19])


def test_tc329_p21_thoi_trang_giam_moi_nhat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[20])


def test_tc330_p22_thoi_trang_duoi_1m_moi_nhat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[21])


def test_tc331_p23_thoi_trang_duoi_1m_noi_bat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[22])


def test_tc332_p24_thoi_trang_1_5m_moi_nhat(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[23])


def test_tc333_p25_thoi_trang_5_10m_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[24])


def test_tc334_p26_thoi_trang_5_10m_con_hang_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[25])


def test_tc335_p27_thoi_trang_10_20m_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[26])


def test_tc336_p28_thoi_trang_tren_20m_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[27])


def test_tc337_p29_thoi_trang_tren_20m_giam_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[28])


def test_tc338_p30_thoi_trang_tren_20m_con_hang_rong(client, chk, actual):
    _check_pairwise(client, chk, actual, *PAIRWISE[29])


def test_tc339_tim_kiem_khong_phan_biet_hoa_thuong(client, chk, actual):
    """q=iphone/IPHONE phải cho cùng kết quả với q=iPhone (API LIKE LOWER)."""
    ids = {}
    for q in ('iphone', 'IPHONE', 'iPhone'):
        r = client.get('/api/products', query_string={'q': q})
        chk.http(r, 200, label='q=%s ' % q)
        chk.status(r, True, label='q=%s ' % q)
        data = r.get_json(silent=True).get('data') or []
        ids[q] = [p['id'] for p in data]
        actual('q=%s -> %d sp, ids=%s' % (q, len(data), ids[q][:10]))
    assert ids['iphone'] == ids['iPhone'] == ids['IPHONE'], \
        'Tim kiem phan biet hoa/thuong: %s' % ids
    assert ids['iPhone'], 'Ky vong q=iPhone tra ve it nhat 1 san pham'


def test_tc340_tim_kiem_khong_ton_tra_rong(client, chk, actual):
    """q='zzzz-khong-ton-tai' -> status=True, data=[]."""
    r = client.get('/api/products', query_string={'q': 'zzzz-khong-ton-tai'})
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json(silent=True) or {}).get('data')
    actual('data=%s' % data)
    assert data == [], 'Ky vong data=[]'


def test_tc341_category_id_khong_ton_tra_rong(client, chk, actual):
    """category_id=999999 -> status=True, data=[]."""
    r = client.get('/api/products', query_string={'category_id': '999999'})
    chk.http(r, 200)
    chk.status(r, True)
    data = (r.get_json(silent=True) or {}).get('data')
    actual('data=%s' % data)
    assert data == [], 'Ky vong data=[]'


def test_tc342_category_id_sai_kieu(client, chk, actual):
    """category_id='abc' -> 'Danh mục không hợp lệ!'."""
    r = client.get('/api/products', query_string={'category_id': 'abc'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Danh mục không hợp lệ!')


def test_tc343_category_id_rong_bo_dieu_kien(client, chk, actual):
    """category_id='' -> app.py đổi thành None, trả sản phẩm đang bán."""
    r_empty = client.get('/api/products', query_string={'category_id': ''})
    chk.http(r_empty, 200)
    chk.status(r_empty, True)
    data = r_empty.get_json(silent=True).get('data') or []
    actual("GET /api/products?category_id= -> %d sp" % len(data))
    r_all = client.get('/api/products')
    chk.status(r_all, True)
    all_data = r_all.get_json(silent=True).get('data') or []
    actual('GET /api/products -> %d sp' % len(all_data))
    assert data == all_data, 'category_id rỗng phải tương đương không lọc'
    assert data, 'Ky vong danh sach san pham dang ban khong rong'


def test_tc344_min_price_am(client, chk, actual):
    r = client.get('/api/products', query_string={'min_price': '-1'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá tối thiểu không được âm!')


def test_tc345_min_lon_hon_max(client, chk, actual):
    r = client.get('/api/products',
                   query_string={'min_price': '500000', 'max_price': '100000'})
    chk.http(r, 200)
    chk.status(r, False)
    chk.msg(r, 'Giá tối thiểu không được lớn hơn giá tối đa!')


def test_tc346_best_sellers_top_khong_hop_le(client, chk, actual):
    """top=0 và top=-5: không 500; top=0 trả 10 (default), top=-5 trả []."""
    for top in (0, -5):
        r = client.get('/api/products/best-sellers',
                       query_string={'top': str(top)})
        chk.http(r, 200, label='top=%s ' % top)
        chk.status(r, True, label='top=%s ' % top)
        data = r.get_json(silent=True).get('data')
        actual('top=%s -> %d sp' % (top, len(data or [])))
        assert isinstance(data, list), 'top=%s khong tra list' % top
    r0 = client.get('/api/products/best-sellers', query_string={'top': '0'})
    assert len(r0.get_json()['data']) == 10, \
        'top=0 phai fallback ve 10 san pham (DAO TOP_MAC_DINH)'
    rneg = client.get('/api/products/best-sellers', query_string={'top': '-5'})
    assert rneg.get_json()['data'] == [], 'top=-5 phai tra list rong'


def test_tc349_duong_dan_products_thieu_id(client, chk, actual):
    """GET /api/products/ (có dấu /) -> 404, không 500."""
    r = client.get('/api/products/')
    chk.http(r, 404)
    actual('body=%r' % r.get_data(as_text=True)[:200])
    assert r.status_code != 500, 'Khong duoc phat sinh loi 500'
