#!/usr/bin/env python3
"""按稳定的 X 用户 ID 跟踪已改名账号，保留站内原有页面路径。

python3 src/account_ids.py [--db PATH]
迁移本地库并安装触发器，使新旧入库脚本都按原账号保存资料。
被其他账号重新使用的旧用户名不会替换原账号。
"""
import argparse
import os
import sqlite3
from pathlib import Path

STABLE_IDS = {
    "cursor_ai": "1695890961094909952",    # 现为 @build（Grok Build）
    "minimax_ai": "1875078099538423808",  # 现为 @MiniMax__AI
}
DEFAULT_CURRENT = {
    "cursor_ai": "build",
    "minimax_ai": "MiniMax__AI",
}
ID_TO_HANDLE = {uid: handle for handle, uid in STABLE_IDS.items()}

TRIGGER = """
CREATE TRIGGER IF NOT EXISTS xhot_stable_account_insert
BEFORE INSERT ON followers
WHEN
 (NEW.user_id = '1695890961094909952' AND NEW.username IS NOT 'cursor_ai')
 OR (NEW.user_id = '1875078099538423808' AND NEW.username IS NOT 'minimax_ai')
 OR (lower(NEW.username) = 'cursor_ai' AND NEW.user_id IS NOT '1695890961094909952')
 OR (lower(NEW.username) = 'minimax_ai' AND NEW.user_id IS NOT '1875078099538423808')
BEGIN
 INSERT OR REPLACE INTO followers(ts, username, user_id, name, followers, following, tweets)
 SELECT NEW.ts,
   CASE NEW.user_id
     WHEN '1695890961094909952' THEN 'cursor_ai'
     WHEN '1875078099538423808' THEN 'minimax_ai'
   END,
   NEW.user_id, NEW.name, NEW.followers, NEW.following, NEW.tweets
 WHERE NEW.user_id IN ('1695890961094909952','1875078099538423808');
 SELECT RAISE(IGNORE);
END
"""


def migrate(db):
    with db:
        # 仅移除旧用户名被其他账号占用后误写入的资料；原始响应仍保留在 raw/。
        for handle, uid in STABLE_IDS.items():
            db.execute(
                "DELETE FROM followers WHERE lower(username)=? AND user_id IS NOT ?",
                (handle, uid),
            )
            rows = db.execute(
                "SELECT rowid,ts,username,user_id,name,followers,following,tweets "
                "FROM followers WHERE user_id=? AND username IS NOT ? ORDER BY ts",
                (uid, handle),
            ).fetchall()
            for r in rows:
                existing = db.execute(
                    "SELECT user_id FROM followers WHERE ts=? AND username=?",
                    (r[1], handle),
                ).fetchone()
                if existing:
                    db.execute(
                        "UPDATE followers SET user_id=?,name=?,followers=?,following=?,tweets=? "
                        "WHERE ts=? AND username=?",
                        (r[3], r[4], r[5], r[6], r[7], r[1], handle),
                    )
                    db.execute("DELETE FROM followers WHERE rowid=?", (r[0],))
                else:
                    db.execute("UPDATE followers SET username=? WHERE rowid=?", (handle, r[0]))
        db.execute(TRIGGER)


def main():
    ap = argparse.ArgumentParser()
    root = Path(__file__).resolve().parents[1]
    default = os.environ.get("XHOT_DB") or str(root / "src" / "xhot.db")
    ap.add_argument("--db", default=default)
    args = ap.parse_args()
    if not Path(args.db).is_file():
        raise SystemExit("ABORT: 找不到数据库")
    db = sqlite3.connect(args.db)
    try:
        migrate(db)
    finally:
        db.close()
    print("account ids OK")


if __name__ == "__main__":
    main()
