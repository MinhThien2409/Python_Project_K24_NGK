"""Kiểm thử hộp trắng Pobby – Chương 5: 97 test case, 6 kỹ thuật.

Chạy: python -m pytest tests/whitebox -o addopts= -v -s
Các nhãn L là nút logic của CFG trong báo cáo, không phải số dòng vật lý.
Gọi trực tiếp hàm BUS thật; giả lập DAO và các hàm phụ để không chạm MySQL.
"""
import ast
import inspect
import sys
import textwrap
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from back_end.BUS.DonHangBus import DonHangBus
from back_end.BUS.GianHangBus import GianHangBus
from back_end.Model.DonHang import DonHang
from back_end.Model.OrderItem import OrderItem


def logical_lines(fn, expected_count, skip_targets=()):
    """Ánh xạ dòng bắt đầu câu lệnh Python sang số nút logic trong báo cáo.

    ``skip_targets`` dùng để bỏ qua các phép gán chỉ là chi tiết cài đặt mới,
    không làm thay đổi CFG 23 nút của báo cáo (ví dụ biến trung gian ma_nguoi_dung).
    """
    # AST giúp tìm câu lệnh theo cấu trúc mã nguồn, không phụ thuộc dòng trống.
    source, start = inspect.getsourcelines(fn)
    tree = ast.parse(textwrap.dedent("".join(source)))
    types = (ast.If, ast.For, ast.Return, ast.Assign, ast.Expr)
    nodes = sorted(
        (n for n in ast.walk(tree) if isinstance(n, types)
         and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))
         and not (isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id in skip_targets
                          for t in n.targets))),
        key=lambda n: n.lineno,
    )
    # Nếu số nút thay đổi thì phải rà soát CFG, không tự báo độ phủ sai.
    assert len(nodes) == expected_count, "CFG changed; review the node mapping"
    return {start + n.lineno - 1: i for i, n in enumerate(nodes, 1)}


def trace_call(fn, mapping, *args, **kwargs):
    """Ghi nhận các nút thực sự được chạy và trạng thái biến cục bộ."""
    # Chỉ theo dõi hàm mục tiêu; không tính dòng bên trong Mock hay hàm phụ.
    nodes, snapshots = [], []
    target = fn.__func__.__code__
    previous = sys.gettrace()

    def tracer(frame, event, arg):
        if frame.f_code is not target:
            return None
        # Sự kiện line xuất hiện TRƯỚC khi dòng lệnh được thực thi.
        if event == "line":
            node = mapping.get(frame.f_lineno)
            if node is not None and (not nodes or nodes[-1] != node):
                nodes.append(node)
                snapshots.append((node, frame.f_locals.copy()))
        return tracer

    try:
        sys.settrace(tracer)
        result = fn(*args, **kwargs)
    finally:
        # Khôi phục bộ theo dõi cũ, kể cả khi hàm kiểm thử phát sinh ngoại lệ.
        sys.settrace(previous)
    return result, tuple(nodes), snapshots


def make_order_bus():
    # Bỏ qua __init__ để không tạo DAO thật hay kết nối cơ sở dữ liệu.
    # Cấu hình mặc định: các thao tác phụ đều thành công; mỗi ca sẽ đổi riêng điều kiện cần kiểm tra.
    bus = DonHangBus.__new__(DonHangBus)
    bus.dao = Mock(spec=["lay_chi_tiet_don_hang", "cap_nhat_trang_thai",
                         "lay_trang_thai", "lay_store_ids_cua_san_pham"])
    bus.tinh_cac_shop = Mock(return_value={"status": True})
    bus.dao.lay_store_ids_cua_san_pham.return_value = {1: 10}
    bus._tinh_phi_ship_theo_store = Mock(return_value=({10: 0}, None))
    bus._doi_chieu_gia_va_kho = Mock(return_value=None)
    bus._nhom_items_theo_shop = Mock(return_value=(["don"], {10: 100000}))
    bus._tao_toan_bo_don = Mock(return_value={"status": True, "message": "Tao don thanh cong"})
    return bus


def valid_order():
    """Dữ liệu nền hợp lệ: khách 7, COD, một sản phẩm, số lượng 2, đơn giá 50.000."""
    # Tạo mới dữ liệu cho mỗi ca, tránh ảnh hưởng lẫn nhau do sửa đối tượng.
    dh = DonHang(UserId=7, ReceiverName="Nguyễn Văn A",
                 ReceiverPhone="0912345678", ShippingAddress="12 Lê Lợi, Quận 1, TP.HCM",
                 PaymentMethod="COD", TotalAmount=100000, ShippingFee=0)
    dh.Items = [OrderItem(ProductId=1, Quantity=2, UnitPrice=50000)]
    return dh


def edges(path):
    """Tạo tập cạnh liên tiếp từ trace, kể cả cạnh bắt đầu và kết thúc."""
    points = ("BD", *path, "KT")
    return set(zip(points, points[1:]))


# =====================================================================
# 5.1 KIỂM THỬ ĐƯỜNG THỰC THI (EXECUTION PATH) – 10 ca
# Đối tượng: huy_don_hang_cua_customer; độ phức tạp chu trình M = 25 - 17 + 2 = 10.
# Ràng buộc: có user_id, order_id chuyển được sang int, đơn tồn tại và đúng chủ,
# trạng thái Pending/Paid, cập nhật Cancelled thành công. Paid cần thông báo hoàn tiền.
# Báo cáo tách hai vế OR của chi_tiet thành hai nút; trace dòng Python không
# phân biệt được short-circuit, vì vậy theo dõi lời gọi get("don") riêng.
# =====================================================================
class TrackedDetail(dict):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.don_checked = False

    def get(self, key, default=None):
        if key == "don":
            self.don_checked = True
        return super().get(key, default)


# Cấu trúc: số ca, user_id, order_id, chủ đơn/kịch bản DAO, trạng thái,
# kết quả ghi DAO, status mong đợi, thông báo mong đợi, trace câu lệnh thực tế mong đợi.
HD_CASES = [
    # TC 1: Thiếu user_id → trả lỗi xác thực, không gọi DAO.
    (1, None, 1, "normal", "Pending", True, False, "Lỗi xác thực người dùng", (1, 2)),
    # TC 2: order_id không chuyển được sang int.
    (2, 7, "abc", "normal", "Pending", True, False, "Không tìm thấy đơn hàng!", (1, 3, 4)),
    # TC 3: DAO trả None → đơn không tồn tại.
    (3, 7, 1, "missing", "Pending", True, False, "Không tìm thấy đơn hàng!", (1, 3, 5, 6, 7)),
    # TC 4: Có chi tiết nhưng don=None → vế OR thứ hai.
    (4, 7, 1, "no_don", "Pending", True, False, "Không tìm thấy đơn hàng!", (1, 3, 5, 6, 7)),
    # TC 5: Đơn thuộc khách khác (8).
    (5, 7, 1, 8, "Pending", True, False, "Bạn không có quyền hủy đơn hàng này!", (1, 3, 5, 6, 8, 9, 11, 12)),
    # TC 6: UserId của đơn không chuyển được sang int.
    (6, 7, 1, None, "Pending", True, False, "Bạn không có quyền hủy đơn hàng này!", (1, 3, 5, 6, 8, 9, 10, 11, 12)),
    # TC 7: Đơn đang Shipping → không cho hủy.
    (7, 7, 1, "normal", "Shipping", True, False, "Đơn hàng đang được giao, không thể hủy!", (1, 3, 5, 6, 8, 9, 11, 13, 14, 15)),
    # TC 8: Ghi trạng thái thất bại, không gửi thông báo.
    (8, 7, 1, "normal", "Pending", False, False, "Không thể hủy đơn hàng, vui lòng thử lại sau!", (1, 3, 5, 6, 8, 9, 11, 13, 14, 16, 17, 18)),
    # TC 9: Đơn Pending → Cancelled, thông báo hủy.
    (9, 7, 1, "normal", "Pending", True, True, "Đã hủy đơn hàng #1 thành công!", (1, 3, 5, 6, 8, 9, 11, 13, 14, 16, 17, 19, 20, 21, 23)),
    # TC 10: Đơn Paid → Cancelled, thông báo hoàn tiền.
    (10, 7, 1, "normal", "Paid", True, True, "Đã huỷ thành công đơn hàng và hoàn tiền vào tài khoản", (1, 3, 5, 6, 8, 9, 11, 13, 14, 16, 17, 19, 20, 21, 22)),
]
# Các đường P1–P10 theo CFG báo cáo, dùng để diễn giải trace đã được kiểm chứng.
HD_REPORT = [
    (1,2,15,16), (1,2,3,15,16), (1,2,3,4,5,15,16),
    (1,2,3,4,5,6,15,16), (1,2,3,4,5,6,7,9,15,16),
    (1,2,3,4,5,6,7,8,9,15,16), (1,2,3,4,5,6,7,9,10,15,16),
    (1,2,3,4,5,6,7,9,10,11,15,16),
    (1,2,3,4,5,6,7,9,10,11,12,14,16),
    (1,2,3,4,5,6,7,9,10,11,12,13,16),
]


@pytest.mark.parametrize("n,user,order,owner,state,write_ok,success,message,expected",
                         HD_CASES, ids=[f"TC-HD-{i:02d}" for i in range(1,11)])
def test_execution_path(n,user,order,owner,state,write_ok,success,message,expected):
    """Kiểm tra đường chạy, phản hồi, thao tác cập nhật và thông báo hủy đơn."""
    # Arrange: thiết lập đơn hàng và kết quả DAO phù hợp với đường cần kiểm tra.
    bus = make_order_bus()
    detail = None if owner == "missing" else TrackedDetail(
        don=None if owner == "no_don" else {"UserId": 7 if owner == "normal" else owner,
                                               "Status": state})
    bus.dao.lay_chi_tiet_don_hang.return_value = detail
    bus.dao.cap_nhat_trang_thai.return_value = write_ok
    bus.dao.lay_trang_thai.return_value = state
    bus._bao_huy_don = Mock()
    # Act: thực thi hàm hủy đơn thật và ghi lại trace.
    result, path, _ = trace_call(bus.huy_don_hang_cua_customer,
                                 logical_lines(DonHangBus.huy_don_hang_cua_customer, 23,
                                               skip_targets={"ma_nguoi_dung"}),
                                 user, order)
    # Assert: đúng đường chạy và đúng kết quả nghiệp vụ, không chỉ kiểm tra status.
    assert path == expected
    assert result == {"status": success, "message": message}
    if n <= 2:
        bus.dao.lay_chi_tiet_don_hang.assert_not_called()
    else:
        bus.dao.lay_chi_tiet_don_hang.assert_called_once_with(1)
    if n == 4:
        assert detail.don_checked
    # Chỉ ca 8–10 mới được phép thử ghi trạng thái; ca 8 ghi thất bại.
    if n >= 8:
        bus.dao.cap_nhat_trang_thai.assert_called_once_with(1, "Cancelled", expected_status=state)
    else:
        bus.dao.cap_nhat_trang_thai.assert_not_called()
    # Chỉ gửi thông báo khi hủy thành công; cờ Paid quyết định nội dung hoàn tiền.
    if success:
        bus._bao_huy_don.assert_called_once_with(user, 1, state == "Paid")
    else:
        bus._bao_huy_don.assert_not_called()
    print(f"TC-HD-{n:02d} | P{n}: " + " -> ".join(map(str, HD_REPORT[n-1])) + f" | status={success}")


# =====================================================================
# 5.2–5.5: BỐN KỸ THUẬT COVERAGE – hàm tao_don_hang
# Mô hình CFG: 45 câu lệnh, 19 quyết định (38 kết quả), 65 cạnh, 23 đường.
# Các đường tham chiếu lấy từ Bảng 5.5.1; mỗi đường chỉ có một lần lặp.
# BASE: 6 kiểm tra đầu vào đều hợp lệ; LOOP: một dòng hàng hợp lệ;
# SHIP: tính phí theo shop thành công; TAILS: 5 kết thúc sau đối chiếu giá/kho.
# =====================================================================
BASE = (1,3,5,7,9,11)
LOOP = BASE + (13,14,16,18,20,22,24,13,26,27)
SHIP = LOOP + (28,29,30,32)
TAILS = [(33,34,35), (33,34,36,37), (33,34,36,38,39),
         (33,34,36,38,40,41,42), (33,34,36,38,40,41,43,44,45)]
# P1–P6: lỗi đầu vào; P7–P12: lỗi dòng hàng; P13: lỗi phí vận chuyển.
# P14–P18: có hook tính phí; P19–P23: không có hook tính phí.
PATHS = {
    1:(1,2), 2:(1,3,4), 3:(1,3,5,6), 4:(1,3,5,7,8),
    5:(1,3,5,7,9,10), 6:BASE+(12,), 7:BASE+(13,14,15),
    8:BASE+(13,14,16,17), 9:BASE+(13,14,16,18,19),
    10:BASE+(13,14,16,18,20,21), 11:BASE+(13,14,16,18,20,22,23),
    12:BASE+(13,14,16,18,20,22,24,25),
    13:LOOP+(28,29,30,31),
}
PATHS.update({14+i:SHIP+t for i,t in enumerate(TAILS)})
PATHS.update({19+i:LOOP+t for i,t in enumerate(TAILS)})
# Mỗi nút quyết định ánh xạ đến hai đích (True, False).
# Với try/except, True tương ứng ném lỗi; False tương ứng chuyển đổi thành công.
# D7 (for): True còn phần tử, False hết vòng lặp. D14: callable(tinh_cac_shop).
DECISIONS = {1:(2,3),3:(4,5),5:(6,7),7:(8,9),9:(10,11),11:(12,13),
             13:(14,26),14:(15,16),16:(17,18),18:(19,20),20:(21,22),
             22:(23,24),24:(25,13),27:(28,33),30:(31,32),34:(35,36),
             36:(37,38),38:(39,40),41:(42,43)}
DEC_NUM = {node:i for i,node in enumerate(DECISIONS,1)}
DEC_EDGES = {(n,dest):(DEC_NUM[n], flag) for n, pair in DECISIONS.items()
             for flag,dest in zip(("T","F"), pair)}
# Tập cạnh tham chiếu được xây từ toàn bộ 23 đường; xác nhận mẫu số trong báo cáo.
ALL_EDGES = set().union(*(edges(p) for p in PATHS.values()))
assert len(ALL_EDGES)==65 and len(DEC_EDGES)==38
assert set().union(*(set(p) for p in PATHS.values())) == set(range(1,46))

def decision_hits(path):
    """Suy ra các kết quả Dn=T/F từ những cạnh thực tế đã đi qua."""
    return {DEC_EDGES[e] for e in edges(path) if e in DEC_EDGES}

def configure_order(n):
    """Tạo dữ liệu cho đường Pn và kết quả mong đợi độc lập với trace."""
    # Dùng dữ liệu chuẩn, chỉ làm sai điều kiện cần kiểm tra.
    bus, dh = make_order_bus(), valid_order()
    msg = {
        1:"Vui lòng điền đầy đủ thông tin người nhận hàng!",
        2:"Số điện thoại người nhận không hợp lệ!",
        3:"Tên người nhận quá dài, tối đa 100 ký tự!",
        4:"Địa chỉ giao hàng quá dài, tối đa 500 ký tự!",
        5:"Phương thức thanh toán không hợp lệ!",
        6:"Giỏ hàng trống, vui lòng thêm sản phẩm!",
        7:"Số lượng sản phẩm không hợp lệ!",
        8:"Số lượng sản phẩm không hợp lệ!",
        9:"Thông tin sản phẩm không hợp lệ!",
        10:"Thông tin sản phẩm không hợp lệ!",
        11:"Đơn giá sản phẩm không hợp lệ!",
        12:"Đơn giá sản phẩm không hợp lệ!",
        13:"Mock: loi phi ship",14:"Mock: loi gia/kho",
        15:"Tổng tiền đơn hàng không hợp lệ!",
        16:"Phí vận chuyển không hợp lệ!",
        17:"Mock: loi nhom shop",18:"Tao don thanh cong",
    }
    original = n
    # P19–P23 bỏ qua tính phí theo shop; nhánh D14=False, cạnh 27→33.
    if n >= 19:
        bus.tinh_cac_shop = None
        n -= 5
    # D1–D6: thiếu thông tin, sai SĐT, tên/địa chỉ quá dài, phương thức sai, giỏ rỗng.
    if n == 1: dh.ReceiverName = ""
    elif n == 2: dh.ReceiverPhone = "12345"
    elif n == 3: dh.ReceiverName = "A"*101
    elif n == 4: dh.ShippingAddress = "A"*501
    elif n == 5: dh.PaymentMethod = "INVALID"
    elif n == 6: dh.Items = []
    # D8–D13: lỗi chuyển đổi số lượng, số lượng phân số, thiếu/sai mã SP, giá sai/âm.
    elif n == 7: dh.Items[0].Quantity = "abc"
    elif n == 8: dh.Items[0].Quantity = 1.5
    elif n == 9: dh.Items[0].ProductId = None
    elif n == 10: dh.Items[0].ProductId = "abc"
    elif n == 11: dh.Items[0].UnitPrice = "abc"
    elif n == 12: dh.Items[0].UnitPrice = -1
    # Các lỗi từ hàm phụ được Mock để ép chương trình đi đúng nhánh cần kiểm tra.
    elif n == 13:
        bus._tinh_phi_ship_theo_store.return_value = (None, {"status":False,"message":msg[n]})
    elif n == 14:
        bus._doi_chieu_gia_va_kho.return_value = {"status":False,"message":msg[n]}
    elif n == 15: dh.TotalAmount = 0
    # Phí âm: P16 giả lập kết quả tính phí; P21 dùng phí client khi hook bị tắt.
    elif n == 16:
        if original == 16:
            bus._tinh_phi_ship_theo_store.return_value = ({10:-5000}, None)
        else:
            dh.ShippingFee = -5000
    elif n == 17:
        bus._nhom_items_theo_shop.return_value = {"status":False,"message":msg[n]}
    return bus, dh, {"status":n==18,"message":msg[n]}


@pytest.fixture(scope="module")
def coverage_results():
    """Tổng hợp độ phủ riêng của từng bộ test sau khi pytest chạy xong."""
    # Mỗi nhóm lưu các trace thực tế, không cộng trùng câu lệnh/cạnh/đường.
    groups = {g:[] for g in ("SC","DC","BC","PC")}
    yield groups
    targets = {"SC":18,"DC":18,"BC":18,"PC":23}
    for group, paths in groups.items():
        if not paths:
            continue
        # SC = nút đã chạy/45; DC = kết quả đã phủ/38; BC = cạnh đã phủ/65;
        # PC = số đường duy nhất đã chạy/23 (giới hạn một lần lặp).
        statements=set().union(*(set(p) for p in paths))
        decisions=set().union(*(decision_hits(p) for p in paths))
        branch=set().union(*(edges(p) for p in paths))
        print(f"\n{group}: cases={len(paths)} | Statement={len(statements)}/45 | "
              f"Decision={len(decisions)}/38 | Branch={len(branch)}/65 | Paths={len(set(paths))}/23")
        # Chỉ bắt buộc độ phủ toàn bộ khi chạy đủ bộ; demo -k một ca vẫn chạy được.
        if len(paths)==targets[group]:
            if group=="SC": assert len(statements)==45 and len(decisions)==37 and len(branch)==64
            if group=="DC": assert len(decisions)==38
            if group=="BC": assert branch==ALL_EDGES
            if group=="PC": assert set(paths)==set(PATHS.values())


def check_order_case(group, case, path_id, coverage_results):
    """Thực thi ca kiểm thử dùng chung: Arrange → Act → Assert → ghi độ phủ."""
    bus, dh, expected = configure_order(path_id)
    result, path, _ = trace_call(bus.tao_don_hang,
                                 logical_lines(DonHangBus.tao_don_hang,45), dh)
    assert result == expected
    assert path == PATHS[path_id], f"Expected P{path_id}: {PATHS[path_id]}, got {path}"
    if expected["status"]:
        bus._tao_toan_bo_don.assert_called_once()
    else:
        bus._tao_toan_bo_don.assert_not_called()
    # Chỉ ghi vào kết quả độ phủ sau khi các assert đã thành công.
    coverage_results[group].append(path)
    print(f"TC{group}{case:02d} | P{path_id} | L" + " -> L".join(map(str,path)) +
          f" | status={result['status']} | SC={len(set(path))}/45 | DC={len(decision_hits(path))}/38 | BC={len(edges(path))}/65")
    if group == "DC":
        print("  Decisions: " + ", ".join(f"D{n}={outcome}" for n,outcome in sorted(decision_hits(path))))
    elif group == "BC":
        points = ("BD", *path, "KT")
        print("  Edges: " + ", ".join(f"{a}->{b}" for a,b in zip(points, points[1:])))
    print("  Expected = Actual:", result["message"])


@pytest.mark.parametrize("case",range(1,19),ids=[f"TCSC{i:02d}" for i in range(1,19)])
def test_statement_coverage(case,coverage_results):
    """5.2 – Bao phủ câu lệnh: 18 ca, mục tiêu 45/45 nút được thực thi."""
    # TCSC01 thiếu tên → L1,L2; TCSC02 sai SĐT → L1,L3,L4.
    # Bộ này chưa phủ nhánh D14=False nên DC=37/38 và BC=64/65.
    check_order_case("SC",case,case,coverage_results)


@pytest.mark.parametrize("case",range(1,19),ids=[f"TCDC{i:02d}" for i in range(1,19)])
def test_decision_coverage(case,coverage_results):
    """5.3 – Bao phủ quyết định: 18 ca, mục tiêu 38/38 kết quả T/F."""
    # Thay ca 16 bằng P21: tinh_cac_shop=None, ShippingFee=-5000.
    # D14=False nhưng D18=True vẫn được kiểm tra; đạt 100% quyết định.
    check_order_case("DC",case,21 if case==16 else case,coverage_results)


@pytest.mark.parametrize("case",range(1,19),ids=[f"TCBC{i:02d}" for i in range(1,19)])
def test_branch_coverage(case,coverage_results):
    """5.4 – Bao phủ nhánh: 18 ca, mục tiêu đi qua đủ 65 cạnh CFG."""
    # Ca TCBC16 kiểm tra cạnh ngầm 27→33 (không có else tường minh).
    check_order_case("BC",case,21 if case==16 else case,coverage_results)


@pytest.mark.parametrize("case",range(1,24),ids=[f"TCPC{i:02d}" for i in range(1,24)])
def test_path_coverage(case,coverage_results):
    """5.5 – Bao phủ đường đi: thực thi đủ P1–P23 trong mô hình một lần lặp."""
    # Khác SC/DC/BC, phải so sánh cả chuỗi nút theo thứ tự, không chỉ tập hợp nút.
    check_order_case("PC",case,case,coverage_results)


# =====================================================================
# 5.6 KIỂM THỬ LUỒNG DỮ LIỆU (DATA FLOW TESTING) – 10 ca
# Đối tượng: cap_nhat_trang_shop; biến theo dõi: tn (thâm niên).
# d: định nghĩa/gán; u: sử dụng; k: hết vòng đời; dd: gán lại trước khi dùng;
# dk: gán rồi kết thúc mà chưa dùng. Bất thường không đồng nghĩa lỗi chức năng.
# Ràng buộc: tên sau trim 1–150 ký tự, giới thiệu <=500, thâm niên 0–100
# hoặc trống, tên không trùng; DAO cập nhật thành công mới trả status=True.
# Snapshot ghi TRƯỚC câu lệnh; xác nhận phép gán bằng snapshot kế tiếp.
# Nếu int() ném lỗi thì tn không được gán lần thứ hai trong thực tế.
# =====================================================================
# Cấu trúc: số ca, tên, giới thiệu, thâm niên, tên trùng, kết quả ghi DAO,
# status mong đợi, thông báo mong đợi, chuỗi d/u/k mong đợi.
GH_CASES=[
    # TC 1: Tên chỉ khoảng trắng, thoát trước khi tn được định nghĩa.
    (1,"   ","Mo ta",None,False,True,False,"Tên shop không được để trống!",""),
    # TC 2: Tên vượt 150 ký tự.
    (2,"A"*151,"Mo ta",None,False,True,False,"Thông tin quá dài, vui lòng rút gọn!",""),
    # TC 3: Giới thiệu vượt 500 ký tự.
    (3,"Shop A","B"*501,None,False,True,False,"Thông tin quá dài, vui lòng rút gọn!",""),
    # TC 4: Thâm niên trống, tên trùng: d-k.
    (4,"Shop A","Mo ta",None,True,True,False,"Tên shop đã có người sử dụng!","dk"),
    # TC 5: int('abc') lỗi, không có định nghĩa thứ hai: d-k.
    (5,"Shop A","Mo ta","abc",False,True,False,"Thâm niên phải từ 0 đến 100 năm!","dk"),
    # TC 6: Thâm niên âm: d-d-u-k.
    (6,"Shop A","Mo ta",-1,False,True,False,"Thâm niên phải từ 0 đến 100 năm!","dduk"),
    # TC 7: Thâm niên vượt 100: d-d-u-k.
    (7,"Shop A","Mo ta",101,False,True,False,"Thâm niên phải từ 0 đến 100 năm!","dduk"),
    # TC 8: Thâm niên hợp lệ nhưng tên trùng.
    (8,"Shop A","Mo ta",5,True,True,False,"Tên shop đã có người sử dụng!","dduk"),
    # TC 9: DAO ghi thất bại sau khi dùng tn.
    (9,"Shop A","Mo ta",5,False,False,False,"Lỗi khi cập nhật trang shop!","dduuk"),
    # TC 10: Thành công; tn=5 được trả về và truyền vào DAO.
    (10,"Shop A","Mô tả",5,False,True,True,"Đã cập nhật trang shop thành công!","dduuuk"),
]


@pytest.mark.parametrize("n,name,desc,seniority,duplicate,write_ok,success,message,flow",
                         GH_CASES, ids=[f"TCGH{i:02d}" for i in range(1,11)])
def test_data_flow(n,name,desc,seniority,duplicate,write_ok,success,message,flow):
    """Kiểm tra chuỗi định nghĩa/sử dụng biến tn và phản hồi cập nhật shop."""
    # Arrange: giả lập kiểm tra trùng tên và kết quả ghi dữ liệu của DAO.
    bus=GianHangBus.__new__(GianHangBus)
    bus.dao=Mock(spec=["kiem_tra_ten_shop_trung","cap_nhat_trang_shop"])
    bus.dao.kiem_tra_ten_shop_trung.return_value=duplicate
    bus.dao.cap_nhat_trang_shop.return_value=write_ok
    result,path,snaps=trace_call(bus.cap_nhat_trang_shop,
                                logical_lines(GianHangBus.cap_nhat_trang_shop,22),
                                3,1,name,desc,seniority)
    assert result["status"] is success and result["message"]==message
    # Phân tích từng snapshot thực tế, không gán sẵn kết quả luồng dữ liệu.
    events=[]
    for i,(node,local) in enumerate(snaps):
        # Nút 9: tn = None; nút 11: tn = int(tham_nien).
        if node==9:
            assert snaps[i+1][1]["tn"] is None
            events.append("d")
        elif node==11 and i+1<len(snaps) and snaps[i+1][0]==13:
            assert snaps[i+1][1]["tn"]==int(seniority)
            events.append("d")
        # Nút 13 kiểm tra miền; nút 19 truyền DAO; nút 21 trả dữ liệu.
        # Quy ước: biểu thức OR ghép là một lần sử dụng, không tách từng vế.
        elif node in (13,19,21):
            assert "tn" in local
            events.append("u")
    if events: events.append("k")  # Biến cục bộ hết vòng đời khi hàm trả về.
    observed="".join(events)
    assert observed==flow, (path, observed, flow)
    if n in (9,10):
        bus.dao.cap_nhat_trang_shop.assert_called_once_with(1,name,desc,5)
    else:
        bus.dao.cap_nhat_trang_shop.assert_not_called()
    if success: assert result["data"]["tham_nien"]==5
    # Báo bất thường để phân tích; test vẫn Pass nếu hành vi đúng mong đợi.
    anomaly = "dd" if "dd" in observed else "dk" if "dk" in observed else "none"
    print(f"TCGH{n:02d} | tn: {observed or 'not reached'} | anomaly={anomaly} | status={success}")
