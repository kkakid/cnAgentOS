from app.models.db import get_connection


class ImMessageRepo:
    @staticmethod
    def send_message(conversation_id, sender_id, msg_type, content, file_id=None, reply_to_id=None):
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content, file_id, reply_to_id)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (conversation_id, sender_id, msg_type, content, file_id, reply_to_id)
            )
            message_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            # touch conversation
            conn.execute(
                "UPDATE im_conversations SET updated_at = datetime('now','localtime') WHERE id = ?",
                (conversation_id,)
            )
            return message_id

    @staticmethod
    def get_messages(conversation_id, limit=50, since_id=0):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT * FROM im_messages
                   WHERE conversation_id = ? AND id > ?
                   ORDER BY id ASC LIMIT ?""",
                (conversation_id, since_id, limit)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_since(conversation_id, since_id):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT * FROM im_messages
                   WHERE conversation_id = ? AND id > ?
                   ORDER BY id ASC""",
                (conversation_id, since_id)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_last_message(conversation_id):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT * FROM im_messages
                   WHERE conversation_id = ?
                   ORDER BY id DESC LIMIT 1""",
                (conversation_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_unread_count(user_id):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT COUNT(*) as cnt FROM im_messages msg
                   INNER JOIN im_members m ON msg.conversation_id = m.conversation_id
                   WHERE m.user_id = ? AND msg.sender_id != ?""",
                (user_id, user_id)
            ).fetchone()
            return row["cnt"] if row else 0

    @staticmethod
    def delete_message(msg_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE im_messages SET content = '[消息已删除]' WHERE id = ?",
                (msg_id,)
            )
