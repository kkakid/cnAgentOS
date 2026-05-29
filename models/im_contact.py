from app.models.db import get_connection


class ImContactRepo:
    @staticmethod
    def get_contacts(user_id):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT c.*, u.username
                   FROM im_contacts c
                   INNER JOIN users u ON c.contact_id = u.id
                   WHERE c.user_id = ? AND c.status = 'accepted'""",
                (user_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_pending_requests(user_id):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT c.*, u.username
                   FROM im_contacts c
                   INNER JOIN users u ON c.user_id = u.id
                   WHERE c.contact_id = ? AND c.status = 'pending'""",
                (user_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def send_request(user_id, contact_id):
        with get_connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO im_contacts (user_id, contact_id, status) VALUES (?, ?, 'pending')",
                (user_id, contact_id)
            )

    @staticmethod
    def accept_request(user_id, contact_id):
        with get_connection() as conn:
            conn.execute(
                """UPDATE im_contacts SET status = 'accepted'
                   WHERE user_id = ? AND contact_id = ? AND status = 'pending'""",
                (user_id, contact_id)
            )
            # 创建反向关系
            conn.execute(
                "INSERT OR IGNORE INTO im_contacts (user_id, contact_id, status) VALUES (?, ?, 'accepted')",
                (contact_id, user_id)
            )

    @staticmethod
    def reject_request(user_id, contact_id):
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM im_contacts WHERE user_id = ? AND contact_id = ? AND status = 'pending'",
                (user_id, contact_id)
            )

    @staticmethod
    def block_contact(user_id, contact_id):
        with get_connection() as conn:
            conn.execute(
                """UPDATE im_contacts SET status = 'blocked'
                   WHERE user_id = ? AND contact_id = ?""",
                (user_id, contact_id)
            )

    @staticmethod
    def remove_contact(user_id, contact_id):
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM im_contacts WHERE user_id = ? AND contact_id = ?",
                (user_id, contact_id)
            )
            conn.execute(
                "DELETE FROM im_contacts WHERE user_id = ? AND contact_id = ?",
                (contact_id, user_id)
            )

    @staticmethod
    def search_users(keyword, exclude_user_id):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, username FROM users WHERE username LIKE ? AND id != ?",
                (f"%{keyword}%", exclude_user_id)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def is_contact(user_id, contact_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id FROM im_contacts WHERE user_id = ? AND contact_id = ? AND status = 'accepted'",
                (user_id, contact_id)
            ).fetchone()
            return row is not None
