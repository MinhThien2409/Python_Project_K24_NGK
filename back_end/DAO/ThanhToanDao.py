# -*- coding: utf-8 -*-
"""DAO hỗ trợ đối soát thanh toán VNPay cho đơn VNPay/Card."""

from decimal import Decimal

from back_end.DBconnection import DBconnection

# Chỉ các đơn thanh toán online mới được VNPay tự động chuyển sang Paid.
# Giữ "VNPay" chỉ để xử lý đơn cũ còn Pending; không còn tạo đơn VNPay QR mới.
PHUONG_THUC_ONLINE = ("VNPay", "Card")


class ThanhToanDao:

    @staticmethod
    def _lam_sach_danh_sach(order_ids):
        """Chuyển về danh sách int hợp lệ, bỏ trùng, giữ thứ tự."""
        result = []
        for value in order_ids or []:
            try:
                order_id = int(value)
            except (TypeError, ValueError):
                continue
            if order_id > 0 and order_id not in result:
                result.append(order_id)
        return result

    def lay_don_can_doi_soat(self, order_ids, user_id=None):
        """Lấy đơn VNPay/Card theo ids; nếu user_id được truyền thì phải thuộc user đó."""
        ids = self._lam_sach_danh_sach(order_ids)
        if not ids:
            return []
        conn = DBconnection.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor()
        try:
            placeholders = ",".join("?" for _ in ids)
            sql = (
                "SELECT OrderId, UserId, Status, PaymentMethod, TotalAmount "
                "FROM Orders WHERE OrderId IN (" + placeholders + ") "
                "AND PaymentMethod IN (?, ?)"
            )
            params = list(ids) + list(PHUONG_THUC_ONLINE)
            if user_id is not None:
                sql += " AND UserId=?"
                params.append(user_id)
            cursor.execute(sql, tuple(params))
            return [row.as_dict() for row in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def cap_nhat_da_thanh_toan(self, order_ids):
        """Chuyển Pending → Paid cho các đơn online; trả danh sách OrderId đã đổi."""
        ids = self._lam_sach_danh_sach(order_ids)
        if not ids:
            return []
        conn = DBconnection.get_connection()
        if conn is None:
            return []
        cursor = conn.cursor()
        try:
            placeholders = ",".join("?" for _ in ids)
            sql = (
                "UPDATE Orders SET Status='Paid', UpdatedAt=NOW() "
                "WHERE OrderId IN (" + placeholders + ") "
                "AND Status='Pending' AND PaymentMethod IN (?, ?)"
            )
            cursor.execute(sql, tuple(ids) + PHUONG_THUC_ONLINE)
            conn.commit()
            return list(ids)
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def tong_tien_don(rows):
        """Tổng tiền các đơn (Decimal) để so với vnp_Amount."""
        total = Decimal("0")
        for row in rows:
            try:
                total += Decimal(str(row.get("TotalAmount") or 0))
            except Exception:
                continue
        return total
