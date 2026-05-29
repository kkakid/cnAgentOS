from app.models.db import get_connection


class ConversationRepository:
    @staticmethod
    def get_user_conversations(user_id, limit=50):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT c.*, am.name as model_name
                   FROM conversations c
                   LEFT JOIN ai_models am ON c.model_id = am.id
                   WHERE c.user_id = ?
                   ORDER BY c.updated_at DESC LIMIT ?""",
                (user_id, limit)
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def create_conversation(user_id, title="新对话", model_id=None):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO conversations (user_id, title, model_id) VALUES (?, ?, ?)",
                (user_id, title, model_id)
            )
            return conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    @staticmethod
    def update_title(conv_id, title):
        with get_connection() as conn:
            conn.execute(
                "UPDATE conversations SET title=?, updated_at=datetime('now','localtime') WHERE id=?",
                (title, conv_id)
            )

    @staticmethod
    def update_model(conv_id, model_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE conversations SET model_id=?, updated_at=datetime('now','localtime') WHERE id=?",
                (model_id, conv_id)
            )

    @staticmethod
    def touch(conv_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE conversations SET updated_at=datetime('now','localtime') WHERE id=?",
                (conv_id,)
            )

    @staticmethod
    def delete_conversation(conv_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM messages WHERE conversation_id=?", (conv_id,))
            conn.execute("DELETE FROM conversations WHERE id=?", (conv_id,))

    @staticmethod
    def get_messages(conv_id, limit=100):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM messages WHERE conversation_id=? ORDER BY id ASC LIMIT ?",
                (conv_id, limit)
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def add_message(conv_id, role, content):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
                (conv_id, role, content)
            )
            conn.execute(
                "UPDATE conversations SET updated_at=datetime('now','localtime') WHERE id=?",
                (conv_id,)
            )
            return conn.execute("SELECT last_insert_rowid()").fetchone()[0]
