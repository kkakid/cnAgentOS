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
