# -*- coding: utf-8 -*-
"""Tiện ích thanh toán VNPay Sandbox (không lưu số thẻ).

Cấu hình đọc từ biến môi trường; nếu chưa set thì dùng giá trị Sandbox đang có
trong dự án BrewLite để chạy ngay. Chỉ dùng Sandbox — KHÔNG dùng cho merchant
production. return/IPN đều phải kiểm tra chữ ký HMAC-SHA512 trước khi đổi đơn.
"""

import hashlib
import hmac
import os
import re
import secrets
import time
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.parse import quote, urlencode

# Mặc định Sandbox của BrewLite (chỉ để development).
TMN_CODE = os.environ.get("VNPAY_TMN_CODE", "AZZEO1FA")
HASH_SECRET = os.environ.get(
    "VNPAY_HASH_SECRET", "PIZISDMPWUKLDNYFEFKILLGGYFVMTNOQ"
)
GATEWAY_URL = os.environ.get(
    "VNPAY_GATEWAY_URL",
    "https://sandbox.vnpayment.vn/paymentv2/vpcpay.html",
)
RETURN_URL = os.environ.get(
    "VNPAY_RETURN_URL", "http://localhost:5000/api/thanh-toan/vnpay/return"
)
IPN_URL = os.environ.get(
    "VNPAY_IPN_URL", "http://localhost:5000/api/thanh-toan/vnpay/ipn"
)
ENVIRONMENT = os.environ.get("VNPAY_ENVIRONMENT", "sandbox")

# Chỉ giữ luồng thẻ ngân hàng hosted; không dùng VNPay QR.
CHANNELS = ("VNBANK", "INTCARD")
PAYMENT_METHODS = ("Card",)


def cau_hinh():
    """Thông tin cấu hình công khai cho frontend (không trả hash secret)."""
    return {
        "provider": "vnpay",
        "environment": ENVIRONMENT,
        "configured": bool(TMN_CODE and HASH_SECRET and GATEWAY_URL),
        "channels": list(CHANNELS),
        "payment_methods": list(PAYMENT_METHODS),
        "return_url": RETURN_URL,
        "ipn_url": IPN_URL,
    }


def _ma_hoa(value):
    """URL-encode theo cách VNPay yêu cầu (encodeURIComponent tương đương)."""
    return quote(str(value), safe="")


def _xay_chuoi_ky(params):
    """Chuỗi canonical: lọc vnp_*, bỏ hash, sort key, rồi URL-encode."""
    parts = []
    for key in sorted(params):
        if not key.startswith("vnp_"):
            continue
        if key in ("vnp_SecureHash", "vnp_SecureHashType"):
            continue
        parts.append(f"{_ma_hoa(key)}={_ma_hoa(params[key])}")
    return "&".join(parts)


def _ky(data):
    return hmac.new(
        HASH_SECRET.encode("utf-8"), data.encode("utf-8"), hashlib.sha512
    ).hexdigest()


def _ngay_vn(thoi_diem=None):
    """Định dạng yyyyMMddHHmmss theo giờ GMT+7 (UTC+7)."""
    moment = thoi_diem or (datetime.utcnow() + timedelta(hours=7))
    if not isinstance(moment, datetime):
        moment = datetime.utcnow() + timedelta(hours=7)
    return moment.strftime("%Y%m%d%H%M%S")


def _ip_hop_le(ip):
    if not ip or not isinstance(ip, str):
        return "127.0.0.1"
    return ip.strip()[:100] or "127.0.0.1"


def tao_url_thanh_toan(ma_giao_dich, so_tien, ip, bank_code=None, order_info=None):
    """Tạo URL VNPay đã ký. `so_tien` là VND (Decimal/float/int)."""
    now = datetime.utcnow() + timedelta(hours=7)
    amount = int((Decimal(str(so_tien)) * 100).quantize(Decimal("1")))
    if amount <= 0:
        raise ValueError("Số tiền thanh toán không hợp lệ!")

    params = {
        "vnp_Version": "2.1.0",
        "vnp_Command": "pay",
        "vnp_TmnCode": TMN_CODE,
        "vnp_Amount": str(amount),
        "vnp_CurrCode": "VND",
        "vnp_TxnRef": str(ma_giao_dich),
        "vnp_OrderInfo": str(order_info or f"Thanh toan don hang {ma_giao_dich}"),
        "vnp_OrderType": "other",
        "vnp_Locale": "vn",
        "vnp_ReturnUrl": RETURN_URL,
        "vnp_IpAddr": _ip_hop_le(ip),
        "vnp_CreateDate": _ngay_vn(now),
        "vnp_ExpireDate": _ngay_vn(now + timedelta(minutes=15)),
    }
    if bank_code in CHANNELS:
        params["vnp_BankCode"] = bank_code

    canonical = _xay_chuoi_ky(params)
    return f"{GATEWAY_URL}?{canonical}&vnp_SecureHash={_ky(canonical)}"


def ma_giao_dich_moi(order_ids):
    """Mã đối soát duy nhất; order_ids được giữ trong vnp_OrderInfo."""
    return "POBBY%d%s" % (int(time.time()), secrets.token_hex(3))


def thong_tin_don_tu_params(params):
    """Trích danh sách OrderId từ vnp_OrderInfo do chính mình tạo."""
    raw = str(params.get("vnp_OrderInfo") or "")
    match = re.search(r"POBBY\|([\d,]+)", raw)
    if not match:
        return []
    ids = []
    for part in match.group(1).split(","):
        try:
            value = int(part.strip())
        except (TypeError, ValueError):
            continue
        if value > 0 and value not in ids:
            ids.append(value)
    return ids


def xac_thuc_chu_ky(params):
    """Kiểm tra TMN code + HMAC; trả False nếu sai lệch dù chỉ 1 ký tự."""
    if not params:
        return False
    if str(params.get("vnp_TmnCode") or "") != TMN_CODE:
        return False
    provided = str(params.get("vnp_SecureHash") or "")
    expected = _ky(_xay_chuoi_ky(params))
    return bool(provided) and hmac.compare_digest(provided, expected)


def thanh_cong(params):
    """VNPay báo thanh toán thành công khi cả 2 mã đều '00'."""
    return (
        str(params.get("vnp_ResponseCode") or "") == "00"
        and str(params.get("vnp_TransactionStatus") or "") == "00"
    )


def so_tien_tu_params(params):
    """Đổi vnp_Amount (đã nhân 100) về số VND so sánh với DB."""
    try:
        return Decimal(str(params.get("vnp_Amount") or 0)) / 100
    except Exception:
        return Decimal("0")


def url_ket_qua(order_ids, ket_qua, ma_loi=None, gateway_code=None):
    """Đường dẫn về trang chủ sau khi VNPay redirect trình duyệt về."""
    query = {
        "payment_result": ket_qua,
        "order_ids": ",".join(str(i) for i in order_ids),
    }
    if ma_loi:
        query["error"] = ma_loi
    if gateway_code:
        query["gateway_code"] = str(gateway_code)
    return "/?" + urlencode(query)
