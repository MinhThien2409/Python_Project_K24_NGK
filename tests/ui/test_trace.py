"""Kiểm chứng ĐỘNG cho mục 5 (Data Flow) – GianHangBus.cap_nhat_trang_shop.

Chạy:   pytest -v -s tests/test_trace_dataflow.py
Kết quả: in ra màn hình và ghi file trace_report.md (cạnh file này) để dán vào báo cáo.

Cách làm: chạy lại đúng 10 test TCGH01–TCGH10 (cùng dữ liệu với test_5_ky_thuat.py),
nhưng bọc hàm bằng sys.settrace để ghi lại (dòng nào chạy, giá trị tn ngay trước dòng đó).
Dòng nguồn được ánh xạ sang nút [1]–[15] của mục 5.2 theo NỘI DUNG dòng (không theo số dòng),
nên sửa file BUS thêm bớt dòng vẫn không lệch.
Lưu ý: sự kiện 'line' xảy ra TRƯỚC khi dòng đó thực thi, nên tn ghi được là giá trị tn
ngay trước nút đó (tức trạng thái sau nút liền trước).
"""
import inspect
import os
import sys
from unittest.mock import MagicMock

import pytest

from back_end.BUS import GianHangBus as _mod

GianHangBus = _mod.GianHangBus
FUNC = GianHangBus.cap_nhat_trang_shop
CODE = FUNC.__code__
UNSET = "~"          # tn chưa được định nghĩa (trước nút 6)
REPORT = []          # gom dòng báo cáo


# --------------------------- ánh xạ dòng -> nút ---------------------------
def _build_line2node():
    src, first = inspect.getsourcelines(FUNC)
    rules = [  # (tiền tố của dòng đã strip, nút)
        ("ten = ", 1), ("if not ten", 2), ("if len(ten)", 3), ("gt = ", 4),
        ("if len(gt)", 5), ("tn = None", 6), ("if tham_nien not in", 7),
        ("tn = int(", 8), ("except", 8), ("if tn < 0", 9),
        ("if self.dao.kiem_tra_ten_shop_trung", 11),
        ("gt_sach = ", 12), ("ten_sach = ", 12), ("ok = ", 12), ("if ok", 13),
    ]
    m = {}
    for i, line in enumerate(src):
        s = line.strip()
        if s.startswith("return"):
            m[first + i] = 14 if '"status": True' in s else 15
            continue
        for prefix, node in rules:
            if s.startswith(prefix):
                m[first + i] = node
                break
    return m


LINE2NODE = _build_line2node()


def chay_co_trace(bus, *args):
    """Gọi hàm và trả về (kết quả, danh sách (nút, tn_trước_nút), tn cuối cùng)."""
    ev = []
    cuoi = [UNSET]

    def tracer(frame, event, arg):
        if frame.f_code is not CODE:
            return None

        def local(frame, event, arg):
            tn = frame.f_locals.get("tn", UNSET)
            if event == "line":
                node = LINE2NODE.get(frame.f_lineno)
                if node is not None:
                    ev.append((node, tn))
            elif event == "return":
                cuoi[0] = tn
            return local

        return local

    sys.settrace(tracer)
    try:
        r = bus.cap_nhat_trang_shop(*args)
    finally:
        sys.settrace(None)

    # nút 9 và 10 chung một dòng `if tn < 0 or tn > 100`: tách theo giá trị tn
    nodes = []
    for node, tn in ev:
        nodes.append((node, tn))
        if node == 9 and isinstance(tn, int) and tn >= 0:
            nodes.append((10, tn))          # `or tn > 100` được đánh giá khi tn >= 0
    # gộp nút liên tiếp trùng nhau (nút 8 vừa try vừa except)
    gon = []
    for node, tn in nodes:
        if gon and gon[-1][0] == node:
            gon[-1] = (node, tn)            # giữ tn ở lần gặp sau cùng
        else:
            gon.append((node, tn))
    return r, gon, cuoi[0]


def _bus(dao):
    b = GianHangBus.__new__(GianHangBus)    # bỏ __init__ để khỏi kết nối DB
    b.dao = dao
    return b


def _dao(trung=False, ghi_ok=True):
    d = MagicMock()
    d.kiem_tra_ten_shop_trung.return_value = trung
    d.cap_nhat_trang_shop.return_value = ghi_ok
    return d


def _fmt(v):
    return v if v == UNSET else repr(v)


# --------------------------- 10 trường hợp (khớp TCGH01–10) ---------------------------
P = {  # đường mong đợi theo bảng 5.3 (bỏ BĐ và nút 16)
    "P1": [1, 2, 15],
    "P2": [1, 2, 3, 15],
    "P3": [1, 2, 3, 4, 5, 15],
    "P4": [1, 2, 3, 4, 5, 6, 7, 11, 15],
    "P5": [1, 2, 3, 4, 5, 6, 7, 8, 15],
    "P6": [1, 2, 3, 4, 5, 6, 7, 8, 9, 15],
    "P7": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15],
    "P8": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15],
    "P9": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15],
    "P10": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14],
}
CASES = [
    # id,       đường, ten_shop, gioi_thieu, tham_nien, DAO
    ("TCGH01", "P1", "   ", "", None, dict()),
    ("TCGH02", "P2", "A" * 151, "", None, dict()),
    ("TCGH03", "P3", "Shop A", "B" * 501, None, dict()),
    ("TCGH04", "P4", "Shop A", "", None, dict(trung=True)),
    ("TCGH05", "P5", "Shop A", "", "abc", dict()),
    ("TCGH06", "P6", "Shop A", "", -1, dict()),
    ("TCGH07", "P7", "Shop A", "", 101, dict()),
    ("TCGH08", "P8", "Shop A", "", 5, dict(trung=True)),
    ("TCGH09", "P9", "Shop A", "", 5, dict(ghi_ok=False)),
    ("TCGH10", "P10", "Shop A", "Mô tả", 5, dict()),
]


@pytest.mark.parametrize("tc,duong,ten,gt,tn_in,cfg", CASES, ids=[c[0] for c in CASES])
def test_trace(tc, duong, ten, gt, tn_in, cfg):
    dao = _dao(**cfg)
    r, nodes, tn_cuoi = chay_co_trace(_bus(dao), 1, 10, ten, gt, tn_in)
    path = [n for n, _ in nodes]
    tn_tai = {n: t for n, t in nodes}        # tn ngay trước mỗi nút

    # (1) đúng đường đã gán
    assert path == P[duong], f"{tc}: đi {path}, mong đợi {P[duong]}"

    # (2) các khẳng định về dòng dữ liệu của tn, chỉ kiểm tra trên đường có nút liên quan
    ket_luan = []
    if 8 in tn_tai:
        # tn vẫn là None ngay trước nút 8 -> d(6) chưa được dùng đã bị ghi đè / hoặc bị bỏ
        assert tn_tai[8] is None
    if duong in ("P6", "P7", "P8", "P9", "P10"):
        assert tn_tai[9] == tn_in            # nút 8 đã ghi đè tn = None
        ket_luan.append("dd thật: d(6) None bị d(8) ghi đè, không có u(tn) ở giữa")
    if duong == "P5":
        assert tn_cuoi is None               # int() lỗi -> tn KHÔNG bị gán lại
        ket_luan.append("tn giữ None khi int() lỗi -> chuỗi thật ~ d k; dd chỉ theo quy ước tĩnh")
    if duong == "P4":
        assert tn_tai[11] is None and tn_cuoi is None
        dao.cap_nhat_trang_shop.assert_not_called()
        ket_luan.append("d(6) None không bao giờ được dùng -> dk thật")
    if duong in ("P9", "P10"):
        assert tn_tai[12] == 5
        dao.cap_nhat_trang_shop.assert_called_once()
        assert dao.cap_nhat_trang_shop.call_args.args[3] == 5   # u(tn) tại nút 12
        ket_luan.append("u(12): DAO nhận tn = 5")
    if duong == "P10":
        assert r["data"]["tham_nien"] == 5   # u(tn) tại nút 14
        ket_luan.append("u(14): data.tham_nien = 5")

    REPORT.append((tc, duong, nodes, tn_cuoi, ket_luan))


def teardown_module(module):
    """In và lưu báo cáo sau khi cả 10 test chạy xong."""
    L = ["# Kết quả trace động – cap_nhat_trang_shop", "",
         "| TC | Đường | Đường thực tế | tn trước mỗi nút (nút:giá trị) | tn lúc return | Kết luận |",
         "|---|---|---|---|---|---|"]
    for tc, duong, nodes, tn_cuoi, kl in REPORT:
        path = "–".join(str(n) for n, _ in nodes)
        tns = ", ".join(f"{n}:{_fmt(t)}" for n, t in nodes if n in (6, 7, 8, 9, 10, 11, 12, 13, 14, 15))
        L.append(f"| {tc} | {duong} | {path} | {tns} | {_fmt(tn_cuoi)} | {'; '.join(kl) or '–'} |")
    out = "\n".join(L)
    print("\n" + out)
    with open(os.path.join(os.path.dirname(__file__), "trace_report.md"), "w", encoding="utf8") as f:
        f.write(out + "\n")