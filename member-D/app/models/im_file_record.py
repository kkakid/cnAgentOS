import os

from app.models.db import get_connection


class ImFileRepo:
    @staticmethod
    def save_file(original_name, stored_path, file_size, mime_type, md5_hash, uploaded_by):
        with get_connection() as conn:
            # MD5 去重检查
            existing = conn.execute(
                "SELECT id, ref_count FROM im_files WHERE md5_hash = ? LIMIT 1",
                (md5_hash,)
            ).fetchone()
            if existing:
                conn.execute(
                    "UPDATE im_files SET ref_count = ref_count + 1 WHERE id = ?",
                    (existing["id"],)
                )
                return existing["id"]

            # 插入新记录
            conn.execute(
                """INSERT INTO im_files (original_name, stored_path, file_size, mime_type, md5_hash, uploaded_by)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (original_name, stored_path, file_size, mime_type, md5_hash, uploaded_by)
            )
            return conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    @staticmethod
    def get_file_by_id(file_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM im_files WHERE id = ?",
                (file_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_all_files(page=1, limit=20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT COUNT(*) as cnt FROM im_files").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM im_files ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            return total, [dict(r) for r in rows]

    @staticmethod
    def get_duplicate_files():
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT md5_hash, COUNT(*) as cnt, GROUP_CONCAT(id) as file_ids
                   FROM im_files
                   GROUP BY md5_hash
                   HAVING COUNT(*) > 1"""
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def delete_file(file_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id, stored_path, ref_count FROM im_files WHERE id = ?",
                (file_id,)
            ).fetchone()
            if not row:
                return

            if row["ref_count"] > 1:
                conn.execute(
                    "UPDATE im_files SET ref_count = ref_count - 1 WHERE id = ?",
                    (file_id,)
                )
            else:
                # 引用计数为1，删除记录并删除磁盘文件
                conn.execute("DELETE FROM im_files WHERE id = ?", (file_id,))
                disk_path = row["stored_path"]
                if os.path.exists(disk_path):
                    os.remove(disk_path)

    @staticmethod
    def cleanup_orphan_files():
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, stored_path FROM im_files WHERE ref_count <= 0"
            ).fetchall()
            for row in rows:
                disk_path = row["stored_path"]
                if disk_path and os.path.exists(disk_path):
                    os.remove(disk_path)
            conn.execute("DELETE FROM im_files WHERE ref_count <= 0")
