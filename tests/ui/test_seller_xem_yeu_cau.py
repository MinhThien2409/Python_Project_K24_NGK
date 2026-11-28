import pytest
from playwright.sync_api import expect

MAT_KHAU = "123456"


class TC082SellerXemYeuCau:
    """Page Object riêng cho TC082: Seller cố xem danh sách yêu cầu seller."""

    URL_API = "/api/seller-requests"

    def __init__(self, page):
        self.page = page
        self.status = None
        self.body = {}

    def dang_nhap(self, username, password):
        self.page.goto("/")
        self.page.locator("#hdrAuthBtn").click()
        self.page.locator("#loginUsername").wait_for(state="visible", timeout=10000)
        self.page.fill("#loginUsername", username)
        self.page.fill("#loginPass", password)
        self.page.click("#formLogin button[type='submit']")
        expect(self.page.locator("#hdrUserBtn")).to_be_visible(timeout=15000)
        return self

    def cho_trang_tai_xong(self):
        self.page.wait_for_load_state("networkidle")
        return self

    def kiem_tra_giao_dien_admin_bi_an(self):
        expect(self.page.locator("#adminInterface")).to_be_hidden()
        expect(self.page.locator("#menu-sellers")).to_be_hidden()
        return self

    def goi_api_danh_sach_yeu_cau(self):
        resp = self.page.request.get(self.URL_API)
        self.status = resp.status
        self.body = resp.json() if resp.status < 500 else {}
        return self

    def lay_message(self):
        return (self.body.get("message") if isinstance(self.body, dict) else "") or ""

    def mo_ta_ket_qua(self):
        return (f"HTTP {self.status}, status={self.body.get('status')}, "
                f"message='{self.lay_message()}'")

    def kiem_tra_bi_tu_choi(self):
        assert self.status in (401, 403), f"Kỳ vọng 401/403, thực tế {self.status}"
        assert not self.body.get("data"), "API vẫn trả dữ liệu danh sách yêu cầu"
        return self


def test_tc082_seller_xem_yeu_cau(page, actual):
    tc = TC082SellerXemYeuCau(page)
    tc.dang_nhap("seller1", MAT_KHAU) \
      .cho_trang_tai_xong() \
      .kiem_tra_giao_dien_admin_bi_an() \
      .goi_api_danh_sach_yeu_cau()
    actual(tc.mo_ta_ket_qua())
    tc.kiem_tra_bi_tu_choi()