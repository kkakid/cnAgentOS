import sqlite3
from app.models.db import get_connection

class AIModelRepository:
    @staticmethod
    def get_models(page: int = 1, limit: int = 6):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM ai_models").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM ai_models ORDER BY sort_order ASC, id ASC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def get_all_models():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM ai_models ORDER BY sort_order ASC, id ASC").fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_model_by_id(model_id: int):
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM ai_models WHERE id = ?", (model_id,)).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_system_model():
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM ai_models WHERE is_system = 1 LIMIT 1").fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_model(name: str, provider: str, base_url: str, api_key: str, model_name: str, description: str = "", sort_order: int = 0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO ai_models (name, provider, base_url, api_key, model_name, description, sort_order) 
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name, provider, base_url, api_key, model_name, description, sort_order)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_model(model_id: int, name: str, provider: str, base_url: str, api_key: str, model_name: str, description: str = "", sort_order: int = 0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """UPDATE ai_models SET name=?, provider=?, base_url=?, api_key=?, model_name=?, description=?, sort_order=? WHERE id=?""",
                    (name, provider, base_url, api_key, model_name, description, sort_order, model_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def set_system_model(model_id: int):
        with get_connection() as conn:
            conn.execute("UPDATE ai_models SET is_system = 0")
            conn.execute("UPDATE ai_models SET is_system = 1 WHERE id = ?", (model_id,))
            return True

    @staticmethod
    def toggle_enabled(model_id: int):
        with get_connection() as conn:
            row = conn.execute("SELECT is_enabled FROM ai_models WHERE id = ?", (model_id,)).fetchone()
            new_status = 0 if row["is_enabled"] == 1 else 1
            conn.execute("UPDATE ai_models SET is_enabled = ? WHERE id = ?", (new_status, model_id))
            return new_status

    @staticmethod
    def delete_model(model_id: int):
        with get_connection() as conn:
            model = conn.execute("SELECT is_system FROM ai_models WHERE id = ?", (model_id,)).fetchone()
            if model and model["is_system"] == 1:
                return False
            conn.execute("DELETE FROM ai_models WHERE id = ?", (model_id,))
            conn.execute("DELETE FROM model_tokens WHERE model_id = ?", (model_id,))
            return True

    @staticmethod
    def record_tokens(model_id: int, prompt_tokens: int, completion_tokens: int):
        import datetime
        today = datetime.date.today().isoformat()
        with get_connection() as conn:
            existing = conn.execute(
                "SELECT id FROM model_tokens WHERE model_id = ? AND request_date = ?",
                (model_id, today)
            ).fetchone()
            if existing:
                conn.execute(
                    """UPDATE model_tokens SET prompt_tokens = prompt_tokens + ?, 
                       completion_tokens = completion_tokens + ?, total_tokens = total_tokens + ? 
                       WHERE model_id = ? AND request_date = ?""",
                    (prompt_tokens, completion_tokens, prompt_tokens + completion_tokens, model_id, today)
                )
            else:
                conn.execute(
                    """INSERT INTO model_tokens (model_id, prompt_tokens, completion_tokens, total_tokens, request_date)
                       VALUES (?, ?, ?, ?, ?)""",
                    (model_id, prompt_tokens, completion_tokens, prompt_tokens + completion_tokens, today)
                )

    @staticmethod
    def get_token_stats(model_id: int, days: int = 30):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT request_date, prompt_tokens, completion_tokens, total_tokens 
                   FROM model_tokens WHERE model_id = ? 
                   ORDER BY request_date DESC LIMIT ?""",
                (model_id, days)
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_all_token_stats(days: int = 30):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT m.name as model_name, t.request_date, t.prompt_tokens, t.completion_tokens, t.total_tokens
                   FROM model_tokens t
                   INNER JOIN ai_models m ON t.model_id = m.id
                   ORDER BY t.request_date DESC LIMIT ?""",
                (days,)
            ).fetchall()
            return [dict(row) for row in rows]
