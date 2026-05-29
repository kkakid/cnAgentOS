import json
import sqlite3
from app.models.db import get_connection

class ObservationSourceRepository:
    @staticmethod
    def get_sources(page=1, limit=20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM observation_sources").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM observation_sources ORDER BY sort_order ASC, id ASC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def get_all_sources():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM observation_sources WHERE is_enabled=1 ORDER BY sort_order ASC, id ASC").fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_source_by_id(source_id):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM observation_sources WHERE id=?", (source_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_source(name, entry_url, entry_url_desc="", headers_json="{}", content_selector="", 
                      title_selector="", summary_selector="", link_selector="", date_selector="",
                      author_selector="", source_selector="", sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO observation_sources (name, entry_url, entry_url_desc, headers_json,
                       content_selector, title_selector, summary_selector, link_selector,
                       date_selector, author_selector, source_selector, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (name, entry_url, entry_url_desc, headers_json, content_selector,
                     title_selector, summary_selector, link_selector, date_selector,
                     author_selector, source_selector, sort_order)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_source(source_id, name, entry_url, entry_url_desc="", headers_json="{}", content_selector="",
                      title_selector="", summary_selector="", link_selector="", date_selector="",
                      author_selector="", source_selector="", sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """UPDATE observation_sources SET name=?, entry_url=?, entry_url_desc=?, headers_json=?,
                       content_selector=?, title_selector=?, summary_selector=?, link_selector=?,
                       date_selector=?, author_selector=?, source_selector=?, sort_order=? WHERE id=?""",
                    (name, entry_url, entry_url_desc, headers_json, content_selector,
                     title_selector, summary_selector, link_selector, date_selector,
                     author_selector, source_selector, sort_order, source_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def toggle_enabled(source_id):
        with get_connection() as conn:
            row = conn.execute("SELECT is_enabled FROM observation_sources WHERE id=?", (source_id,)).fetchone()
            new_status = 0 if row["is_enabled"] == 1 else 1
            conn.execute("UPDATE observation_sources SET is_enabled=? WHERE id=?", (new_status, source_id))
            return new_status

    @staticmethod
    def delete_source(source_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM observation_sources WHERE id=?", (source_id,))
            conn.execute("DELETE FROM collected_data WHERE source_id=?", (source_id,))
            return True
