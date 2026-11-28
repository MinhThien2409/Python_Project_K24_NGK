# -*- coding: utf-8 -*-
"""UserDao — truy cập Users (hồ sơ) + Accounts (đăng nhập), 008-split-user-table.

Sau khi tách bảng:
  * Users   : UserId, FullName, Address, Phone, NationalId  (hồ sơ)
  * Accounts: AccountId, UserId(UNIQUE 1-1), Username(UNIQUE),
              Password, Role_Id, trang_thai                  (đăng nhập)
Mọi truy vấn đọc lấy thông tin đăng nhập đều JOIN `Accounts`; mọi truy vấn ghi
vào 1 hồ sơ mới đều chèn CẢ HAI bảng trong một giao dịch (cursor.lastrowid để
liên kết 1-1, thay `SELECT @@IDENTITY` cũ — xem data-model.md mục 9).
"""

import logging

from werkzeug.security import check_password_hash, generate_password_hash

from back_end.DBconnection import DBconnection
from back_end.Model.User import User  # Hồ sơ
from back_end.Model.TaiKhoan import TaiKhoan  # Tài khoản đăng nhập

logger = logging.getLogger(__name__)

# ─── Hằng số dùng chung (T048) ───────────────────────────────────────────────
ROLE_ADMIN = 1
ROLE_QUAN_LY = 2
ROLE_SELLER = 3
ROLE_CUSTOMER = 4
TRANG_THAI_BI_KHOA = "banned"

TEN_VAI_TRO_THEO_ID = {
    ROLE_ADMIN: "Admin",
    ROLE_QUAN_LY: "Quản lý",
    ROLE_SELLER: "Seller",
    ROLE_CUSTOMER: "Customer",
}

# ─── Băm mật khẩu (werkzeug, mặc định scrypt) ────────────────────────────────
# Chuỗi do werkzeug sinh ra luôn có dạng "<phương thức>:<tham số>$<salt>$<digest>"
# nên nhận biết bằng sự xuất hiện của cả ':' lẫn '$'. Dữ liệu cũ có thể còn mật
# khẩu thô; phần đọc vẫn chấp nhận và tự nâng cấp sau lần đăng nhập đầu tiên.


def _la_mat_khau_da_bam(gia_tri):
    """True nếu giá trị đã là chuỗi băm (không phải mật khẩu thô)."""
    if not isinstance(gia_tri, str):
        return False
    return (":" in gia_tri and "$" in gia_tri) or gia_tri.startswith("$2")


def _bam_mat_khau(mat_khau):
    """Trả chuỗi băm cho mật khẩu (độ dài ~162 ký tự, vừa VARCHAR(255))."""
    return generate_password_hash(str(mat_khau or ""))


def _kiem_tra_mat_khau(mat_khau, gia_tri_luu):
    """So khớp mật khẩu với chuỗi đã lưu (hỗ trợ cả dữ liệu thô cũ)."""
    if not gia_tri_luu:
        return False
    if _la_mat_khau_da_bam(gia_tri_luu):
        try:
            return check_password_hash(gia_tri_luu, str(mat_khau or ""))
        except (TypeError, ValueError):
            return False
    return str(mat_khau or "") == str(gia_tri_luu)


class UserDao:

    # ─── ĐỌC ───

    def _doc_user_theo_username(self, cursor, username):
        """Đọc 1 dòng user kèm tên vai trò theo username.

        T016: JOIN Accounts (Username/Password/Role_Id/trang_thai) + Users
        (hồ sơ) + Roles (tên vai trò) trong cùng 1 query (FR-008); giữ nguyên
        alias cột (UserId, FullName, Role_id, trang_thai, RoleName) để không
        đổi khóa JSON ở tầng BUS (accounts-contract.md mục 3).

        Mật khẩu KHÔNG còn so trong SQL (hash có salt ngẫu nhiên); cột
        `a.Password` được trả về để tầng gọi xác thực bằng hàm băm.
        """
        sql = """
            SELECT u.UserId, u.FullName, a.Role_Id, u.Address, u.Phone, u.NationalId,
                   a.Password,
                   COALESCE(a.trang_thai, 'active') AS trang_thai,
                   r.RoleName
            FROM Users u
            JOIN Accounts a ON a.UserId = u.UserId
            LEFT JOIN Roles r ON a.Role_Id = r.RoleId
            WHERE a.Username = ?
        """
        cursor.execute(sql, (username,))
        return cursor.fetchone()

    def _nap_thong_tin_dang_nhap(self, row):
        """Nạp dòng DB thành User, hoặc cờ banned/role_none khi đặc biệt.

        T017: đọc `Role_Id`/`trang_thai` từ kết quả JOIN (bảng Accounts);
        giữ nguyên thứ tự kiểm tra cờ `banned` → `role_none` → `None`.
        """
        if not row:
            return None
        # ✅ Tài khoản đã bị khóa → không cho đăng nhập
        if row.trang_thai == TRANG_THAI_BI_KHOA:
            return {"banned": True}
        # Role_Id NULL hoặc trỏ tới vai trò không tồn tại → trả cờ role_none để BUS từ chối rõ ràng
        if row.Role_id is None or row.RoleName is None:
            return {"role_none": True}
        return User(
            ma_user=row.UserId,
            ten_user=row.FullName,
            ma_nhom_quyen=row.Role_id,
            dia_chi=row.Address,
            sdt=row.Phone,
            cmnd=row.NationalId
        )

    def dang_nhap(self, username, password):
        """Xác thực đăng nhập theo username/password (JOIN Users+Accounts+Roles).

        Mật khẩu được kiểm tra bằng hàm băm trong Python. Nếu dữ liệu cũ còn
        lưu dạng thô và khớp mật khẩu, tài khoản được tự nâng cấp sang chuỗi
        băm ngay sau lần đăng nhập thành công đầu tiên.
        """
        conn = DBconnection.get_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            row = self._doc_user_theo_username(cursor, username)
            if not row:
                return None
            gia_tri_luu = getattr(row, "Password", None)
            if not _kiem_tra_mat_khau(password, gia_tri_luu):
                return None
            if not _la_mat_khau_da_bam(gia_tri_luu):
                try:
                    cursor.execute(
                        "UPDATE Accounts SET Password=? WHERE UserId=?",
                        (_bam_mat_khau(password), row.UserId)
                    )
                    conn.commit()
                except Exception:
                    logger.exception("Không nâng cấp được mật khẩu cũ cho UserId=%s", row.UserId)
                    try:
                        conn.rollback()
                    except Exception:
                        pass
            return self._nap_thong_tin_dang_nhap(row)
        except Exception as e:
            logger.exception("Lỗi đăng nhập: %s", e)
            return None
        finally:
            cursor.close()
            conn.close()

    def lay_ten_vai_tro_theo_id(self, role_id):
        """Trả tên vai trò chuẩn theo Role_Id (1=Admin, 2=Quản lý, 3=Seller,
        4=Customer); không phải vai trò chuẩn thì trả None."""
        return TEN_VAI_TRO_THEO_ID.get(role_id)

    def kiem_tra_tendangnhap_ton_tai(self, tendangnhap):
        """T025: kiểm tra tên đăng nhập đã tồn tại trong bảng `Accounts` chưa
        (Username duy nhất toàn hệ thống theo Accounts.Username UNIQUE)."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT AccountId FROM Accounts WHERE Username = ?", (tendangnhap,))
            row = cursor.fetchone()
            return row is not None
        except Exception as e:
            logger.exception("Lỗi kiểm tra tên đăng nhập: %s", e)
            return False
        finally:
            cursor.close()
            conn.close()

    def lay_danh_sach_user(self):
        """T033: lấy toàn bộ user kèm tên vai trò và trạng thái — JOIN Accounts
        để lấy Username, Role_Id, trang_thai (không trả Password)."""
        conn = DBconnection.get_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT u.UserId, u.FullName, a.Username, u.Phone, u.Address,
                       a.Role_Id, r.RoleName,
                       COALESCE(a.trang_thai, 'active') AS trang_thai
                FROM Users u
                JOIN Accounts a ON a.UserId = u.UserId
                LEFT JOIN Roles r ON a.Role_Id = r.RoleId
                ORDER BY u.UserId
            """)
            rows = cursor.fetchall()
            return [
                {
                    "ma_user": r[0],
                    "ten_user": r[1],
                    "tendangnhap": r[2],
                    "sdt": r[3],
                    "dia_chi": r[4],
                    "ma_nhom_quyen": r[5],
                    "ten_nhom_quyen": r[6],
                    "trang_thai": r[7]
                }
                for r in rows
            ]
        except Exception as e:
            logger.exception("Lỗi lay_danh_sach_user: %s", e)
            return []
        finally:
            cursor.close()
            conn.close()

    def lay_thong_tin_user(self, ma_user):
        """T018: lấy chi tiết user theo UserId dạng dict.

        Đổi `SELECT * FROM Users` thành JOIN tường minh `Users` + `Accounts`
        (accounts-contract.md mục 3): trả đủ hồ sơ (`u.*`) lẫn thông tin đăng
        nhập (`Username`, `Password`, `Role_Id`, `trang_thai`) để tầng BUS
        (đổi mật khẩu, kiểm tra quyền...) không cần sửa.
        """
        conn = DBconnection.get_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT u.*, a.Username, a.Password, a.Role_Id, a.trang_thai "
                "FROM Users u "
                "LEFT JOIN Accounts a ON a.UserId = u.UserId "
                "WHERE u.UserId = ?", (ma_user,)
            )
            row = cursor.fetchone()
            if not row: return None
            columns = [col[0] for col in cursor.description]
            return dict(zip(columns, row))
        except Exception as e:
            logger.exception("Lỗi lay_thong_tin_user: %s", e)
            return None
        finally:
            cursor.close()
            conn.close()

    def dem_admin(self):
        """T032: đếm số tài khoản Admin (Role_Id=1) — đếm trên bảng `Accounts`."""
        conn = DBconnection.get_connection()
        if conn is None: return 0
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM Accounts WHERE Role_Id = 1")
            row = cursor.fetchone()
            return int(row[0]) if row else 0
        except Exception as e:
            logger.exception("Lỗi dem_admin: %s", e)
            return 0
        finally:
            cursor.close()
            conn.close()

    def lay_danh_sach_quan_ly(self):
        """T034: danh sách chỉ Quản lý (Role_Id=2) — JOIN Accounts, lọc trên
        bảng `Accounts`, không trả Password."""
        conn = DBconnection.get_connection()
        if conn is None: return []
        cursor = conn.cursor()
        try:
            cursor.execute("""
                SELECT u.UserId, u.FullName, a.Username, u.Phone, u.Address,
                       a.Role_Id, r.RoleName,
                       COALESCE(a.trang_thai, 'active') AS trang_thai
                FROM Users u
                JOIN Accounts a ON a.UserId = u.UserId
                LEFT JOIN Roles r ON a.Role_Id = r.RoleId
                WHERE a.Role_Id = 2 ORDER BY u.UserId
            """)
            rows = cursor.fetchall()
            return [
                {
                    "ma_user": r[0],
                    "ten_user": r[1],
                    "tendangnhap": r[2],
                    "sdt": r[3],
                    "dia_chi": r[4],
                    "ma_nhom_quyen": r[5],
                    "ten_nhom_quyen": r[6],
                    "trang_thai": r[7]
                }
                for r in rows
            ]
        except Exception as e:
            logger.exception("Lỗi lay_danh_sach_quan_ly: %s", e)
            return []
        finally:
            cursor.close()
            conn.close()

    # ─── GHI ───

    def them_user(self, user: User):
        """T024: thêm người dùng — chèn Users (hồ sơ) → `cursor.lastrowid` → chèn
        Accounts (đăng nhập) trong MỘT giao dịch; không để lại hồ sơ mồ côi.

        Riêng tài khoản **Khách hàng (Role_Id=4)** được chèn thêm một dòng `Carts`
        rỗng ngay trong cùng giao dịch: giỏ có sẵn từ lúc đăng ký, không đợi lần
        đầu thêm sản phẩm. Quản lý/Seller/Admin không nhận giỏ ở đây.
        """
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            # 1. Hồ sơ (Users) — bảng KHÔNG còn cột đăng nhập.
            cursor.execute(
                "INSERT INTO Users (FullName, Address, Phone, NationalId) "
                "VALUES (?, ?, ?, ?)",
                (user.ten_user, user.dia_chi, user.sdt, user.cmnd)
            )
            ma_user = cursor.lastrowid
            # 2. Tài khoản (Accounts) — liên kết 1-1 qua UserId.
            role_id = user.ma_nhom_quyen if user.ma_nhom_quyen else ROLE_CUSTOMER
            tai_khoan = TaiKhoan(
                ma_user=ma_user, tendangnhap=user.tendangnhap,
                mat_khau=_bam_mat_khau(user.mat_khau),
                ma_nhom_quyen=role_id, trang_thai="active",
            )
            cursor.execute(
                "INSERT INTO Accounts (UserId, Username, Password, Role_Id, trang_thai) "
                "VALUES (?, ?, ?, ?, ?)",
                (tai_khoan.ma_user, tai_khoan.tendangnhap, tai_khoan.mat_khau,
                 tai_khoan.ma_nhom_quyen, tai_khoan.trang_thai)
            )
            # 3. Chỉ khách hàng mới có giỏ sẵn (TotalAmount = 0).
            try:
                la_khach = int(role_id) == ROLE_CUSTOMER
            except (TypeError, ValueError):
                la_khach = False
            if la_khach:
                cursor.execute(
                    "INSERT INTO Carts (UserId, TotalAmount) VALUES (?, 0)",
                    (ma_user,)
                )
            conn.commit()
            return True
        except Exception as e:
            logger.exception("Lỗi khi thêm người dùng: %s", e)
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()

    def cap_nhat_user(self, ma_user, ten_user, dia_chi, sdt, cmnd):
        """T028: cập nhật thông tin cơ bản (hồ sơ) của user theo UserId.

        KHÔNG cần sửa cho spec 008: truy vấn chỉ chạm bảng `Users`
        (FullName/Address/Phone/NationalId) — các cột ấy vẫn ở `Users` sau khi
        tách (data-model.md mục 2). Thông tin đăng nhập không bị đụng tới.
        """
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            sql = "UPDATE Users SET FullName=?, Address=?, Phone=?, NationalId=? WHERE UserId=?"
            cursor.execute(sql, (ten_user, dia_chi, sdt, cmnd, ma_user))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.exception("Lỗi khi cập nhật User: %s", e)
            return False
        finally:
            cursor.close()
            conn.close()

    def xoa_user(self, ma_user):
        """T027: xóa cứng user theo UserId — xoá `Accounts` TRƯỚC rồi `Users`,
        trong một giao dịch (FK_Accounts_Users không ON DELETE CASCADE), không
        để lại dòng mồ côi ở hai bảng."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM Accounts WHERE UserId=?", (ma_user,))
            cursor.execute("DELETE FROM Users WHERE UserId=?", (ma_user,))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.exception("Lỗi khi xoá User: %s", e)
            conn.rollback()
            return False
        finally:
            cursor.close()
            conn.close()

    def cap_nhat_mat_khau(self, ma_user, mat_khau_moi):
        """T026: cấp lại mật khẩu — `UPDATE` trên bảng `Accounts` theo `UserId`
        (cột Password đã chuyển sang Accounts; FR-010)."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            password = _bam_mat_khau(mat_khau_moi)
            cursor.execute(
                "UPDATE Accounts SET Password=? WHERE UserId=?",
                (password, ma_user)
            )
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.exception("Lỗi cap_nhat_mat_khau: %s", e)
            return False
        finally:
            cursor.close()
            conn.close()

    def kiem_tra_mat_khau(self, ma_user, mat_khau):
        """Kiểm tra mật khẩu hiện tại của user (dùng cho luồng đổi mật khẩu).

        Trả True/False; hỗ trợ cả chuỗi băm lẫn dữ liệu thô cũ.
        """
        thong_tin = self.lay_thong_tin_user(ma_user)
        if not thong_tin:
            return False
        return _kiem_tra_mat_khau(mat_khau, thong_tin.get("Password"))

    def cap_nhat_trang_thai(self, ma_user, trang_thai):
        """Cập nhật trạng thái tài khoản đơn lẻ (luồng tương thích cũ)."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE Accounts SET trang_thai = ? WHERE UserId = ?", (trang_thai, ma_user))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.exception("Lỗi cap_nhat_trang_thai: %s", e)
            return False
        finally:
            cursor.close()
            conn.close()

    def cap_nhat_trang_thai_admin(self, ma_user, trang_thai, role_id):
        """Admin account policy trong transaction; lock Manager bảo toàn >=1 active Manager,
        Seller đồng bộ Store.IsActive."""
        conn = DBconnection.get_connection()
        if conn is None:
            return False, "Không thể kết nối cơ sở dữ liệu!", None
        cursor = conn.cursor()
        try:
            # Với thao tác khóa Manager, lock toàn bộ active Manager trước khi lock target.
            # Thứ tự lock cố định này tránh deadlock khi hai Admin khóa hai Manager đồng thời.
            if int(role_id) == 2 and trang_thai == "banned":
                cursor.execute("SELECT UserId FROM Accounts WHERE Role_Id=2 AND trang_thai='active' ORDER BY UserId FOR UPDATE")
                active_managers = cursor.fetchall()
                if len(active_managers) <= 1:
                    return False, "Không thể khóa Quản lý cuối cùng. Hệ thống phải luôn có ít nhất 1 Quản lý đang hoạt động!", None
            cursor.execute("SELECT Role_Id, trang_thai FROM Accounts WHERE UserId=? FOR UPDATE", (ma_user,))
            target = cursor.fetchone()
            if not target:
                return False, "Tài khoản không tồn tại!", None
            real_role = int(target[0]) if target[0] is not None else None
            if real_role != int(role_id):
                return False, "Vai trò tài khoản đã thay đổi, vui lòng tải lại trang!", None
            if real_role == 1:
                return False, "Admin không được khóa/mở khóa tài khoản Admin!", None
            store_id = None
            if real_role == 3:
                cursor.execute("SELECT StoreId FROM Stores WHERE UserId=? FOR UPDATE", (ma_user,))
                store = cursor.fetchone()
                if store:
                    store_id = int(store[0])
            cursor.execute("UPDATE Accounts SET trang_thai=? WHERE UserId=?", (trang_thai, ma_user))
            if cursor.rowcount != 1:
                conn.rollback()
                return False, "Lỗi cập nhật trạng thái.", None
            if real_role == 3 and store_id:
                cursor.execute("UPDATE Stores SET IsActive=? WHERE StoreId=?", (1 if trang_thai == 'active' else 0, store_id))
            conn.commit()
            return True, "", store_id
        except Exception as e:
            conn.rollback()
            logger.exception("Lỗi cap_nhat_trang_thai_admin: %s", e)
            return False, "Lỗi cập nhật trạng thái.", None
        finally:
            cursor.close()
            conn.close()

    def dem_quan_ly_dang_hoat_dong(self):
        conn = DBconnection.get_connection()
        if conn is None: return 0
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM Accounts WHERE Role_Id=2 AND trang_thai='active'")
            row = cursor.fetchone()
            return int(row[0] or 0) if row else 0
        finally:
            cursor.close(); conn.close()

    def them_quan_ly(self, ten_user, dia_chi, sdt, tendangnhap, mat_khau):
        """T036: thêm tài khoản Quản lý — chèn `Users` (hồ sơ) → `cursor.lastrowid`
        → chèn `Accounts` (Role_Id=2, trang_thai='active'), trong một giao dịch;
        trả `UserId` mới (thay `SELECT @@IDENTITY` — cú pháp SQL Server cũ).
        Không tạo giỏ hàng cho tài khoản Quản lý."""
        conn = DBconnection.get_connection()
        if conn is None: return None
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Users (FullName, Address, Phone) VALUES (?, ?, ?)",
                (ten_user, dia_chi, sdt)
            )
            ma_user = cursor.lastrowid
            cursor.execute(
                "INSERT INTO Accounts (UserId, Username, Password, Role_Id, trang_thai) "
                "VALUES (?, ?, ?, 2, 'active')",
                (ma_user, tendangnhap, _bam_mat_khau(mat_khau))
            )
            conn.commit()
            return int(ma_user)
        except Exception as e:
            logger.exception("Lỗi khi thêm quản lý: %s", e)
            try:
                conn.rollback()
            except Exception:
                pass
            return None
        finally:
            cursor.close()
            conn.close()

    def cap_nhat_quan_ly(self, ma_user, ten_user, dia_chi, sdt):
        """Cập nhật Quản lý — chỉ FullName/Address/Phone; chỉ áp dụng cho Role_Id=2."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            # 1. Kiểm tra tồn tại + đúng vai trò Quản lý (không phụ thuộc rowcount)
            cursor.execute(
                "SELECT 1 FROM Accounts WHERE UserId = ? AND Role_Id = 2",
                (ma_user,)
            )
            if not cursor.fetchone():
                return False

            # 2. Cập nhật; giá trị không đổi vẫn tính là thành công
            cursor.execute(
                "UPDATE Users SET FullName=?, Address=?, Phone=? WHERE UserId=?",
                (ten_user, dia_chi, sdt, ma_user)
            )
            conn.commit()
            return True
        except Exception as e:
            logger.exception("Lỗi khi cập nhật quản lý: %s", e)
            try:
                conn.rollback()
            except Exception:
                pass
            return False
        finally:
            cursor.close()
            conn.close()

    def xoa_quan_ly(self, ma_user):
        """T038: xóa cứng Quản lý — kiểm tra vai trò qua bảng `Accounts`
        (Role_Id=2), xoá `Accounts` + `Users` trong một giao dịch."""
        conn = DBconnection.get_connection()
        if conn is None: return False
        cursor = conn.cursor()
        try:
            cursor.execute(
                "SELECT AccountId FROM Accounts WHERE UserId=? AND Role_Id=2",
                (ma_user,)
            )
            if not cursor.fetchone():
                return False
            cursor.execute("DELETE FROM Accounts WHERE UserId=?", (ma_user,))
            cursor.execute("DELETE FROM Users WHERE UserId=?", (ma_user,))
            conn.commit()
            return True
        except Exception as e:
            logger.exception("Lỗi khi xoá quản lý: %s", e)
            try:
                conn.rollback()
            except Exception:
                pass
            return False
        finally:
            cursor.close()
            conn.close()