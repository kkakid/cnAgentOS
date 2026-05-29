import json
import logging
import time
import tornado.web
import tornado.gen
from app.controllers.base import BaseHandler
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class ImEntryHandler(BaseHandler):
    """IM子系统入口页面，提供两个选择入口"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_entry.html")


class ImMainHandler(BaseHandler):
    """IM主聊天页面"""
    @tornado.web.authenticated
    def get(self):
        username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            user_id = row["id"] if row else 0
        self.render("im_main.html", current_user_id=user_id, current_username=username)


class ImConversationApiHandler(BaseHandler):
    """IM会话接口"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def get(self):
        """获取用户会话列表（含最后一条消息和未读数）"""
        try:
            self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            with get_connection() as conn:
                rows = conn.execute(
                    """SELECT ic.*,
                              (SELECT count(*) FROM im_messages im2
                               WHERE im2.conversation_id = ic.id
                                 AND im2.id > COALESCE(
                                   (SELECT im3.id FROM im_messages im3
                                    WHERE im3.conversation_id = ic.id AND im3.sender_id = ?
                                    ORDER BY im3.id DESC LIMIT 1), 0)
                              ) AS unread_count
                       FROM im_conversations ic
                       INNER JOIN im_members im ON ic.id = im.conversation_id
                       WHERE im.user_id = ? AND ic.status != 'deleted'
                       ORDER BY ic.updated_at DESC""",
                    (user_id, user_id)
                ).fetchall()
                data = []
                for row in rows:
                    d = dict(row)
                    conv_id = d["id"]
                    # 为私聊生成友好的会话名：显示对方用户名
                    if d.get("type") == "private":
                        other_user = conn.execute(
                            """SELECT u.username FROM im_members im
                               JOIN users u ON im.user_id = u.id
                               WHERE im.conversation_id = ? AND im.user_id != ?
                               LIMIT 1""",
                            (conv_id, user_id)
                        ).fetchone()
                        d["display_name"] = other_user["username"] if other_user else "私聊"
                    else:
                        d["display_name"] = d.get("name") or "群聊"
                    last_msg = conn.execute(
                        "SELECT content, msg_type, created_at FROM im_messages WHERE conversation_id=? ORDER BY id DESC LIMIT 1",
                        (conv_id,)
                    ).fetchone()
                    if last_msg:
                        lm = dict(last_msg)
                        preview = lm.get("content", "")
                        if isinstance(preview, str) and len(preview) > 50:
                            preview = preview[:50] + "..."
                        d["last_message"] = preview
                        d["last_time"] = lm.get("created_at", "")
                        d["last_msg_type"] = lm.get("msg_type", "text")
                    else:
                        d["last_message"] = ""
                        d["last_time"] = ""
                    data.append(d)
                self.write({"code": 0, "data": data})
        except Exception as e:
            logger.error(f"Get conversations error: {e}")
            self.write({"code": 1, "msg": f"获取会话列表失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """创建会话"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            conv_type = self.get_argument("type", "private").strip()
            name = self.get_argument("name", "").strip()
            member_ids_str = self.get_argument("member_ids", "").strip()
            target_user_id = self.get_argument("target_user_id", None)

            with get_connection() as conn:
                if conv_type == "private":
                    if not target_user_id:
                        self.write({"code": 1, "msg": "私聊需要指定目标用户"})
                        return
                    target_user_id = int(target_user_id)
                    # 检查是否已有私聊会话
                    existing = conn.execute(
                        """SELECT ic.id FROM im_conversations ic
                           INNER JOIN im_members m1 ON ic.id = m1.conversation_id AND m1.user_id = ?
                           INNER JOIN im_members m2 ON ic.id = m2.conversation_id AND m2.user_id = ?
                           WHERE ic.type = 'private' AND ic.status != 'deleted'""",
                        (user_id, target_user_id)
                    ).fetchone()
                    if existing:
                        self.write({"code": 0, "conv_id": existing["id"], "data": {"id": existing["id"]}, "msg": "会话已存在"})
                        return
                    conn.execute(
                        "INSERT INTO im_conversations (type, name, created_by) VALUES (?, ?, ?)",
                        ("private", name or "", user_id)
                    )
                    conv_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                    conn.execute("INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, ?)",
                                 (conv_id, user_id, "member"))
                    conn.execute("INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, ?)",
                                 (conv_id, target_user_id, "member"))
                else:  # group
                    conn.execute(
                        "INSERT INTO im_conversations (type, name, created_by) VALUES (?, ?, ?)",
                        ("group", name or "群聊", user_id)
                    )
                    conv_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                    conn.execute("INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, ?)",
                                 (conv_id, user_id, "owner"))
                    if member_ids_str:
                        member_ids = [int(m.strip()) for m in member_ids_str.split(",") if m.strip().isdigit()]
                        for mid in member_ids:
                            if mid != user_id:
                                conn.execute(
                                    "INSERT INTO im_members (conversation_id, user_id, role) VALUES (?, ?, ?)",
                                    (conv_id, mid, "member")
                                )

                self.write({"code": 0, "conv_id": conv_id, "data": {"id": conv_id}, "msg": "创建成功"})
        except Exception as e:
            logger.error(f"Create conversation error: {e}")
            self.write({"code": 1, "msg": f"创建会话失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除会话"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            conv_id = int(self.get_argument("id"))
            with get_connection() as conn:
                # 验证用户是该会话成员
                member = conn.execute(
                    "SELECT * FROM im_members WHERE conversation_id=? AND user_id=?",
                    (conv_id, user_id)
                ).fetchone()
                if not member:
                    self.write({"code": 1, "msg": "无权操作此会话"})
                    return
                role = member["role"]
                if role == "owner":
                    conn.execute("UPDATE im_conversations SET status='deleted' WHERE id=?", (conv_id,))
                else:
                    conn.execute("DELETE FROM im_members WHERE conversation_id=? AND user_id=?",
                                 (conv_id, user_id))
                self.write({"code": 0, "msg": "删除成功"})
        except Exception as e:
            logger.error(f"Delete conversation error: {e}")
            self.write({"code": 1, "msg": f"删除会话失败: {str(e)}"})


class ImMessageApiHandler(BaseHandler):
    """IM消息接口"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def get(self):
        """获取消息列表"""
        try:
            self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            conv_id = int(self.get_argument("conversation_id"))
            since_id = self.get_argument("since_id", None)
            if since_id and since_id.isdigit():
                since_id = int(since_id)
            else:
                since_id = None

            with get_connection() as conn:
                if since_id:
                    rows = conn.execute(
                        "SELECT * FROM im_messages WHERE conversation_id=? AND id > ? ORDER BY id ASC LIMIT 100",
                        (conv_id, since_id)
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM im_messages WHERE conversation_id=? ORDER BY id ASC LIMIT 100",
                        (conv_id,)
                    ).fetchall()
                data = [dict(r) for r in rows]
                self.write({"code": 0, "data": data})
        except Exception as e:
            logger.error(f"Get messages error: {e}")
            self.write({"code": 1, "msg": f"获取消息失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """发送消息"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            sender_id = self._get_user_id(username)
            conv_id = int(self.get_argument("conversation_id"))
            msg_type = self.get_argument("msg_type", "text").strip()
            content = self.get_argument("content", "").strip()
            file_id = self.get_argument("file_id", None)

            if file_id and file_id.isdigit():
                file_id = int(file_id)
            else:
                file_id = None

            if not content and msg_type != "file":
                self.write({"code": 1, "msg": "消息内容不能为空"})
                return

            with get_connection() as conn:
                # 验证用户是会话成员
                member = conn.execute(
                    "SELECT * FROM im_members WHERE conversation_id=? AND user_id=?",
                    (conv_id, sender_id)
                ).fetchone()
                if not member:
                    self.write({"code": 1, "msg": "你不是该会话的成员"})
                    return

                conn.execute(
                    """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content, file_id)
                       VALUES (?, ?, ?, ?, ?)""",
                    (conv_id, sender_id, msg_type, content, file_id)
                )
                msg_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                conn.execute(
                    "UPDATE im_conversations SET updated_at=datetime('now','localtime') WHERE id=?",
                    (conv_id,)
                )

                msg = conn.execute("SELECT * FROM im_messages WHERE id=?", (msg_id,)).fetchone()
                self.write({"code": 0, "data": dict(msg), "msg": "发送成功"})

                # 异步触发舆情分析（后台执行，不阻塞消息发送）
                if content and len(content) > 10:
                    from tornado.ioloop import IOLoop
                    IOLoop.current().add_callback(
                        self._async_sentiment_check, msg_id, content
                    )
        except Exception as e:
            logger.error(f"Send message error: {e}")
            self.write({"code": 1, "msg": f"发送消息失败: {str(e)}"})

    async def _async_sentiment_check(self, msg_id, content):
        """后台异步舆情分析：检测高风险消息"""
        try:
            from app.models.ai_model import AIModelRepository
            from app.models.sentiment import analyze_sentiment_with_ai
            model_config = AIModelRepository.get_system_model()
            if not model_config:
                return
            result = await analyze_sentiment_with_ai(content, model_config)
            if result and result.get("risk_level") in ("high", "critical"):
                from app.models.db import get_connection
                import json
                with get_connection() as conn:
                    conn.execute(
                        """INSERT INTO sentiment_results
                           (source_type, source_id, content, sentiment, risk_level,
                            confidence, keywords, entities, summary)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        ("im_message", msg_id, content[:5000],
                         result.get("sentiment", "negative"),
                         result.get("risk_level", "low"),
                         result.get("confidence", 0.5),
                         json.dumps(result.get("keywords", []), ensure_ascii=False),
                         json.dumps(result.get("entities", {}), ensure_ascii=False),
                         result.get("summary", ""))
                    )
                logger.info(f"舆情预警: 消息#{msg_id} 风险等级={result.get('risk_level')}")
        except Exception as e:
            logger.error(f"Async sentiment check error: {e}")


class ImMessagePollHandler(BaseHandler):
    """IM消息轮询接口（兼顾SSE长轮询和简单JSON轮询）"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def get(self):
        """简单JSON轮询：立即返回新消息"""
        try:
            self.set_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.set_header("Pragma", "no-cache")
            conv_id = int(self.get_argument("conversation_id"))
            since_id = self.get_argument("since_id", None)
            if since_id and since_id.isdigit():
                since_id = int(since_id)
            else:
                since_id = 0

            with get_connection() as conn:
                rows = conn.execute(
                    "SELECT * FROM im_messages WHERE conversation_id=? AND id > ? ORDER BY id ASC",
                    (conv_id, since_id)
                ).fetchall()
                data = [dict(r) for r in rows]
                self.write({"code": 0, "data": data})
        except Exception as e:
            logger.error(f"Poll error: {e}")
            self.write({"code": 1, "msg": str(e)})


class ImUnreadApiHandler(BaseHandler):
    """未读消息接口"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def get(self):
        """获取当前用户的总未读消息数"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            with get_connection() as conn:
                # 统计所有会话中，最后一条是自己发送的消息之后的新消息数
                total_unread = 0
                convs = conn.execute(
                    """SELECT ic.id AS conversation_id
                       FROM im_conversations ic
                       INNER JOIN im_members im ON ic.id = im.conversation_id
                       WHERE im.user_id = ? AND ic.status != 'deleted'""",
                    (user_id,)
                ).fetchall()
                for conv in convs:
                    cid = conv["conversation_id"]
                    last_self = conn.execute(
                        "SELECT id FROM im_messages WHERE conversation_id=? AND sender_id=? ORDER BY id DESC LIMIT 1",
                        (cid, user_id)
                    ).fetchone()
                    if last_self:
                        count_row = conn.execute(
                            "SELECT count(*) as cnt FROM im_messages WHERE conversation_id=? AND id > ? AND sender_id != ?",
                            (cid, last_self["id"], user_id)
                        ).fetchone()
                    else:
                        count_row = conn.execute(
                            "SELECT count(*) as cnt FROM im_messages WHERE conversation_id=? AND sender_id != ?",
                            (cid, user_id)
                        ).fetchone()
                    total_unread += count_row["cnt"] if count_row else 0
                self.write({"code": 0, "data": {"count": total_unread}})
        except Exception as e:
            logger.error(f"Get unread count error: {e}")
            self.write({"code": 1, "msg": f"获取未读数失败: {str(e)}"})
