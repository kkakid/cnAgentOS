import json
import sqlite3
from app.models.db import get_connection

class CollectedDataRepository:
    @staticmethod
    def get_data(page=1, limit=20, source_id=0):
        offset = (page - 1) * limit
        with get_connection() as conn:
            if source_id > 0:
                total = conn.execute("SELECT count(*) as cnt FROM collected_data WHERE source_id=?", (source_id,)).fetchone()["cnt"]
                rows = conn.execute(
                    """SELECT cd.*, os.name as source_name FROM collected_data cd
                       INNER JOIN observation_sources os ON cd.source_id = os.id
                       WHERE cd.source_id = ? ORDER BY cd.collected_at DESC LIMIT ? OFFSET ?""",
                    (source_id, limit, offset)
                ).fetchall()
            else:
                total = conn.execute("SELECT count(*) as cnt FROM collected_data").fetchone()["cnt"]
                rows = conn.execute(
                    """SELECT cd.*, os.name as source_name FROM collected_data cd
                       INNER JOIN observation_sources os ON cd.source_id = os.id
                       ORDER BY cd.collected_at DESC LIMIT ? OFFSET ?""",
                    (limit, offset)
                ).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def add_data(source_id, title="", content="", summary="", url="", author="", source="", publish_date="", extra_info=""):
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO collected_data (source_id, title, content, summary, url, author, source, publish_date, extra_info)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (source_id, title, content, summary, url, author, source, publish_date, extra_info)
            )
            return conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    @staticmethod
    def delete_data(data_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM collected_data WHERE id=?", (data_id,))
            return True

    @staticmethod
    def batch_delete_data(data_ids):
        if not data_ids:
            return True
        placeholders = ','.join(['?'] * len(data_ids))
        with get_connection() as conn:
            conn.execute(f"DELETE FROM collected_data WHERE id IN ({placeholders})", data_ids)
            return True

    @staticmethod
    def update_deep_status(data_id, status):
        with get_connection() as conn:
            conn.execute("UPDATE collected_data SET deep_status=? WHERE id=?", (status, data_id))
            return True

    @staticmethod
    def get_data_by_ids(data_ids):
        if not data_ids:
            return []
        placeholders = ','.join(['?'] * len(data_ids))
        with get_connection() as conn:
            rows = conn.execute(
                f"SELECT cd.*, os.name as source_name FROM collected_data cd"
                f" INNER JOIN observation_sources os ON cd.source_id = os.id"
                f" WHERE cd.id IN ({placeholders}) ORDER BY cd.id",
                data_ids
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_deep_status_counts(data_ids):
        if not data_ids:
            return {"total": 0, "completed": 0, "failed": 0, "pending": 0}
        placeholders = ','.join(['?'] * len(data_ids))
        with get_connection() as conn:
            total = len(data_ids)
            completed = conn.execute(
                f"SELECT count(*) as cnt FROM collected_data WHERE id IN ({placeholders}) AND deep_status=2",
                data_ids
            ).fetchone()["cnt"]
            failed = conn.execute(
                f"SELECT count(*) as cnt FROM collected_data WHERE id IN ({placeholders}) AND deep_status=3",
                data_ids
            ).fetchone()["cnt"]
            return {"total": total, "completed": completed, "failed": failed, "pending": total - completed - failed}

    @staticmethod
    def save_detail(data_id, full_content="", keywords="", summary_ai="",
                    entities_json="", images_json="", source_url="",
                    crawl_status="completed", crawl_log=""):
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM collected_data_detail WHERE data_id=?", (data_id,)
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE collected_data_detail SET full_content=?, keywords=?, summary_ai=?,
                       entities_json=?, images_json=?, source_url=?, crawl_status=?, crawl_log=?,
                       collected_at=datetime('now','localtime')
                       WHERE data_id=?""",
                    (full_content, keywords, summary_ai, entities_json, images_json,
                     source_url, crawl_status, crawl_log, data_id)
                )
            else:
                conn.execute(
                    """INSERT INTO collected_data_detail
                       (data_id, full_content, keywords, summary_ai, entities_json, images_json, source_url, crawl_status, crawl_log)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (data_id, full_content, keywords, summary_ai, entities_json, images_json,
                     source_url, crawl_status, crawl_log)
                )
            return True

    @staticmethod
    def get_detail(data_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM collected_data_detail WHERE data_id=?", (data_id,)
            ).fetchone()
            return dict(row) if row else None
