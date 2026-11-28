# -*- coding: utf-8 -*-
r"""Tạo DB riêng pobbydb_auto = snapshot của pobbydb để chạy test.

Chạy 1 lần trước khi chạy test (hoặc chạy lại để reset db test):
    .venv\Scripts\python.exe auto_report_tests\setup_test_db.py

Script CHỈ đụng tới database `pobbydb_auto`; pobbydb (DB thật) chỉ bị đọc.
Mọi thao tác thêm/sửa/xóa của test vì thế không ảnh hưởng dữ liệu của bạn.
"""
import sys
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from back_end.DBconfig import DB_CONFIG  # noqa: E402

SRC_DB = DB_CONFIG['database']      # pobbydb
TEST_DB = 'pobbydb_auto'


def main():
    cfg = dict(DB_CONFIG)
    cfg.pop('database', None)
    conn = pymysql.connect(**cfg, autocommit=True)
    cur = conn.cursor()

    cur.execute('SET SESSION FOREIGN_KEY_CHECKS = 0')
    cur.execute(f'DROP DATABASE IF EXISTS `{TEST_DB}`')
    cur.execute(f'CREATE DATABASE `{TEST_DB}` CHARACTER SET utf8mb4 '
                f'COLLATE utf8mb4_unicode_ci')

    cur.execute(f'SHOW FULL TABLES IN `{SRC_DB}`')
    tables = [r[0] for r in cur.fetchall() if len(r) > 1 and r[1] == 'BASE TABLE']
    n = 0
    for table in tables:
        cur.execute(f'SHOW CREATE TABLE `{SRC_DB}`.`{table}`')
        ddl = cur.fetchone()[1]
        ddl = ddl.replace(f'`{SRC_DB}`.', f'`{TEST_DB}`.', 1)
        if f'`{TEST_DB}`' not in ddl.split('(')[0]:
            ddl = ddl.replace('CREATE TABLE', f'CREATE TABLE `{TEST_DB}`.', 1) \
                     .replace(f'`{TEST_DB}`.`{TEST_DB}`.', f'`{TEST_DB}`.', 1)
        cur.execute(ddl)
        cur.execute(f'INSERT INTO `{TEST_DB}`.`{table}` '
                    f'SELECT * FROM `{SRC_DB}`.`{table}`')
        n += 1
    cur.execute('SET SESSION FOREIGN_KEY_CHECKS = 1')

    cur.execute(f'SELECT COUNT(*) FROM `{TEST_DB}`.Users')
    nu = cur.fetchone()[0]
    cur.execute(f'SELECT COUNT(*) FROM `{TEST_DB}`.Products')
    np_ = cur.fetchone()[0]
    conn.close()
    print(f'[OK] Da tao {TEST_DB}: {n} bang, {nu} users, {np_} products '
          f'(snapshot tu {SRC_DB})')


if __name__ == '__main__':
    main()
