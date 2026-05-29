from app.models.db import get_connection


class ImConversationRepo:
    @staticmethod
    def get_user_conversations(user_id):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT c.*
                   FROM im_conversations c
                   INNER JOIN im_members m ON c.id = m.conversation_id
                   WHERE m.user_id = ?
                   ORDER BY c.updated_at DESC""",
                (user_id,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_conversation_by_id(conv_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM im_conversations WHERE id = ?",
                (conv_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_private_conversation(user1_id, user2_id):
        with get_connection() as conn:
            # 检查两人之间是否已有私聊会话
            existing = conn.execute(
                """SELECT c.id FROM im_conversations c
                   INNER JOIN im_members m1 ON c.id = m1.conversation_id AND m1.user_id = ?
                   INNER JOIN im_members m2 ON c.id = m2.conversation_id AND m2.user_id = ?
                   WHERE c.type = 'private'""",
                (user1_id, user2_id)
            ).fetchone()
            if existing:
                return existing["id"]

            # 创建新私聊会话
            conn.execute(
                "INSERT INTO im_conversations (type, created_by) VALUES ('private', ?)",
                (user1_id,)
            )
            conv_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            # 添加两个成员
            conn.execute(
                "INSERT INTO im_members (conversation_id, user_id) VALUES (?, ?)",
                (conv_id, user1_id)
            )
            conn.execute(
                "INSERT INTO im_members (conversation_id, user_id) VALUES (?, ?)",
                (conv_id, user2_id)
            )
            return conv_id

    @staticmethod
    def create_group_conversation(name, created_by, member_ids):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO im_conversations (type, name, created_by) VALUES ('group', ?, ?)",
                (name, created_by)
            )
            conv_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            # 添加创建者为 owner
            conn.execute(
                "INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, 'owner')",
                (conv_id, created_by)
            )
            # 添加其他成员
            for member_id in member_ids:
                if member_id != created_by:
                    conn.execute(
                        "INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, 'member')",
                        (conv_id, member_id)
                    )
            return conv_id

    @staticmethod
    def update_conversation(conv_id, **kwargs):
        allowed_fields = ['name', 'avatar', 'status']
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        if not updates:
            return
        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [conv_id]
        with get_connection() as conn:
            conn.execute(
                f"UPDATE im_conversations SET {set_clause}, updated_at = datetime('now','localtime') WHERE id = ?",
                values
            )

    @staticmethod
    def dissolve_group(conv_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE im_conversations SET status = 'dissolved', updated_at = datetime('now','localtime') WHERE id = ?",
                (conv_id,)
            )

    @staticmethod
    def ban_conversation(conv_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE im_conversations SET status = 'banned', updated_at = datetime('now','localtime') WHERE id = ?",
                (conv_id,)
            )

    @staticmethod
    def unban_conversation(conv_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE im_conversations SET status = 'active', updated_at = datetime('now','localtime') WHERE id = ?",
                (conv_id,)
            )

    @staticmethod
    def touch(conv_id):
        with get_connection() as conn:
            conn.execute(
                "UPDATE im_conversations SET updated_at = datetime('now','localtime') WHERE id = ?",
                (conv_id,)
            )

    @staticmethod
    def delete_conversation(conv_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM im_messages WHERE conversation_id = ?", (conv_id,))
            conn.execute("DELETE FROM im_members WHERE conversation_id = ?", (conv_id,))
            conn.execute("DELETE FROM im_announcements WHERE conversation_id = ?", (conv_id,))
            conn.execute("DELETE FROM im_conversations WHERE id = ?", (conv_id,))
