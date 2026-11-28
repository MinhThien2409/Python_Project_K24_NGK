from unittest.mock import MagicMock
import pytest
from back_end.BUS.DanhMucBus import DanhMucBus

@pytest.fixture
def bus():
    b = DanhMucBus.__new__(DanhMucBus)
    b.dao = MagicMock()
    b.dao.kiem_tra_ten_ton_tai.return_value = False
    b.dao.them.return_value = True
    return b

def test_them_danh_muc_hop_le(bus):
    kq = bus.them_category("Laptop", 5)
    assert kq["status"] is True
    bus.dao.them.assert_called_once()

@pytest.mark.parametrize("ten", ["", "   ", None], ids=["rong", "khoang_trang", "none"])
def test_them_danh_muc_ten_rong(bus, ten):
    kq = bus.them_category(ten)
    assert kq["status"] is False
    bus.dao.them.assert_not_called()

def test_them_danh_muc_ten_qua_dai(bus):
    assert bus.them_category("A" * 101)["status"] is False
    bus.dao.them.assert_not_called()
def test_them_danh_muc_ten_trung(bus):
    bus.dao.kiem_tra_ten_ton_tai.return_value = True
    assert bus.them_category("Laptop")["status"] is False
    bus.dao.them.assert_not_called()
@pytest.mark.parametrize("phi", [-1, 51, "abc", float("nan")],
                         ids=["am", "qua_50", "chu", "nan"])
def test_them_danh_muc_phi_san_sai(bus, phi):
    kq = bus.them_category("Laptop", phi)
    assert kq["status"] is False
    bus.dao.them.assert_not_called()


def test_them_danh_muc_dao_loi(bus):
    bus.dao.them.return_value = False
    assert bus.them_category("Laptop", 5)["status"] is False