# -*- coding: utf-8 -*-
"""Băm mật khẩu còn lưu dạng thô trong bảng `Accounts` (chạy một lần).

Cách dùng (từ thư mục gốc dự án):

    .venv\\Scripts\\python.exe Database\\migrate_hash_passwords.py --dry-run
    .venv\\Scripts\\python.exe Database\\migrate_hash_passwords.py

Script an toàn khi chạy lại: chỉ cập nhật những dòng chưa phải chuỗi băm.
Sau khi chạy, mọi mật khẩu đều được lưu dưới dạng hash (werkzeug/scrypt).
"""

import argparse
import sys
from pathlib import Path

# Console Windows mặc định có thể là cp1252 -> ép UTF-8 để in tiếng Việt.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from back_end.DBconnection import DBconnection
from back_end.DAO.UserDao import _bam_mat_khau, _la_mat_khau_da_bam


def _doc_tat_ca_tai_khoan(cursor):
    cursor.execute("SELECT UserId, Username, Password FROM Accounts")
    return cursor.fetchall()


def main():
    parser = argparse.ArgumentParser(
        description="Băm mật khẩu thô trong bảng Accounts (idempotent)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ liệt kê tài khoản sẽ được băm, không ghi database.",
    )
    args = parser.parse_args()

    conn = DBconnection.get_connection()
    if conn is None:
        print("[LỖI] Không kết nối được database. Kiểm tra back_end/DBconfig.py.")
        return 1

    cursor = conn.cursor()
    so_bam = 0
    so_bo_qua = 0
    try:
        rows = _doc_tat_ca_tai_khoan(cursor)
        for row in rows:
            gia_tri = row.Password
            if _la_mat_khau_da_bam(gia_tri):
                so_bo_qua += 1
                continue
            so_bam += 1
            if args.dry_run:
                print(f"[DRY-RUN] Sẽ băm: UserId={row.UserId}, Username={row.Username}")
                continue
            cursor.execute(
                "UPDATE Accounts SET Password=? WHERE UserId=?",
                (_bam_mat_khau(gia_tri), row.UserId),
            )
            print(f"Đã băm: UserId={row.UserId}, Username={row.Username}")

        if args.dry_run:
            print(f"\n[DRY-RUN] {so_bam} tài khoản cần băm, {so_bo_qua} đã băm sẵn.")
        else:
            conn.commit()
            print(f"\nHoàn tất: đã băm {so_bam} tài khoản, bỏ qua {so_bo_qua} tài khoản.")
        return 0
    except Exception as exc:  # noqa: BLE001 - script CLI cần in lỗi rõ ràng
        try:
            conn.rollback()
        except Exception:
            pass
        print(f"[LỖI] {exc}")
        return 1
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
