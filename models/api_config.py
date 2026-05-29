import sqlite3
from app.models.db import get_connection


class ApiConfigRepository:
    @staticmethod
    def get_configs(page=1, limit=20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM api_configs").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM api_configs ORDER BY sort_order ASC, id ASC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def get_all_configs():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM api_configs WHERE is_enabled=1 ORDER BY sort_order ASC, id ASC").fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_config_by_id(config_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM api_configs WHERE id=?", (config_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_config(name, url, response_format="JSON", request_method="GET",
                      request_example="", qps_description="", remark="",
                      response_example="", sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO api_configs (name, url, response_format, request_method,
                       request_example, qps_description, remark, response_example, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (name, url, response_format, request_method,
                     request_example, qps_description, remark, response_example, sort_order)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_config(config_id, name, url, response_format="JSON", request_method="GET",
                      request_example="", qps_description="", remark="",
                      response_example="", sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """UPDATE api_configs SET name=?, url=?, response_format=?, request_method=?,
                       request_example=?, qps_description=?, remark=?, response_example=?, sort_order=?
                       WHERE id=?""",
                    (name, url, response_format, request_method,
                     request_example, qps_description, remark, response_example, sort_order, config_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def toggle_enabled(config_id):
        with get_connection() as conn:
            row = conn.execute("SELECT is_enabled FROM api_configs WHERE id=?", (config_id,)).fetchone()
            new_status = 0 if row["is_enabled"] == 1 else 1
            conn.execute("UPDATE api_configs SET is_enabled=? WHERE id=?", (new_status, config_id))
            return new_status

    @staticmethod
    def delete_config(config_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM api_configs WHERE id=?", (config_id,))
            return True
