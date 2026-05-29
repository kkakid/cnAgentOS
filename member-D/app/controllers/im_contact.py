import logging
import tornado.web
from app.controllers.base import BaseHandler
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class ImContactPageHandler(BaseHandler):
    """IM联系人页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_contacts.html")


class ImContactApiHandler(BaseHandler):
    """IM联系人接口"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    def get(self):
        """获取联系人列表，支持用户搜索"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            action = self.get_argument("action", "list").strip()
            keyword = self.get_argument("keyword", "").strip()

            if action == "pending":
                # 获取待处理的好友请求（别人发给我的）
                with get_connection() as conn:
                    rows = conn.execute(
                        """SELECT u.id AS user_id, u.username,
                                  ic.created_at AS request_time
                           FROM im_contacts ic
                           INNER JOIN users u ON ic.user_id = u.id
                           WHERE ic.contact_id = ? AND ic.status = 'pending'
                           ORDER BY ic.created_at DESC""",
                        (user_id,)
                    ).fetchall()
                    data = [dict(r) for r in rows]
                    self.write({"code": 0, "data": data})
            elif action == "search" and keyword:
                # 搜索用户（排除自己）
                with get_connection() as conn:
                    rows = conn.execute(
                        """SELECT u.id, u.username, u.create_at,
                                  (SELECT ic.status FROM im_contacts ic
                                   WHERE ic.user_id = ? AND ic.contact_id = u.id) AS contact_status
                           FROM users u
                           WHERE u.username LIKE ? AND u.id != ?
                           LIMIT 50""",
                        (user_id, f"%{keyword}%", user_id)
                    ).fetchall()
                    data = [dict(r) for r in rows]
                    for d in data:
                        d["is_contact"] = d["contact_status"] in ("accepted",)
                    self.write({"code": 0, "data": data})
            else:
                # 获取联系人列表（仅accepted状态）
                with get_connection() as conn:
                    rows = conn.execute(
                        """SELECT u.id AS contact_id, u.username, u.create_at,
                                  ic.remark, ic.created_at AS friend_since
                           FROM im_contacts ic
                           INNER JOIN users u ON ic.contact_id = u.id
                           WHERE ic.user_id = ? AND ic.status = 'accepted'
                           ORDER BY u.username ASC""",
                        (user_id,)
                    ).fetchall()
                    data = [dict(r) for r in rows]
                    self.write({"code": 0, "data": data})
        except Exception as e:
            logger.error(f"Get contacts error: {e}")
            self.write({"code": 1, "msg": f"获取联系人失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """发送好友请求"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            contact_id = self.get_argument("contact_id", None)
            contact_username = self.get_argument("username", None)

            target_id = None
            if contact_id and contact_id.isdigit():
                target_id = int(contact_id)
            elif contact_username:
                with get_connection() as conn:
                    row = conn.execute(
                        "SELECT id FROM users WHERE username=?",
                        (contact_username.strip(),)
                    ).fetchone()
                    if row:
                        target_id = row["id"]

            if not target_id:
                self.write({"code": 1, "msg": "未找到目标用户"})
                return
            if target_id == user_id:
                self.write({"code": 1, "msg": "不能添加自己为好友"})
                return

            with get_connection() as conn:
                existing = conn.execute(
                    "SELECT * FROM im_contacts WHERE user_id=? AND contact_id=?",
                    (user_id, target_id)
                ).fetchone()
                if existing:
                    status = existing["status"]
                    if status == "pending":
                        self.write({"code": 1, "msg": "已发送过好友请求，等待对方确认"})
                        return
                    elif status == "accepted":
                        self.write({"code": 1, "msg": "已经是好友"})
                        return
                    elif status == "blocked":
                        self.write({"code": 1, "msg": "该用户已被你拉黑"})
                        return
                    elif status == "rejected":
                        # 可以重新申请
                        conn.execute(
                            "UPDATE im_contacts SET status='pending', created_at=datetime('now','localtime') WHERE user_id=? AND contact_id=?",
                            (user_id, target_id)
                        )
                        self.write({"code": 0, "msg": "好友请求已重新发送"})
                        return

                conn.execute(
                    "INSERT INTO im_contacts (user_id, contact_id, status) VALUES (?, ?, ?)",
                    (user_id, target_id, "pending")
                )
                self.write({"code": 0, "msg": "好友请求已发送"})
        except Exception as e:
            logger.error(f"Send friend request error: {e}")
            self.write({"code": 1, "msg": f"发送好友请求失败: {str(e)}"})

    @tornado.web.authenticated
    def put(self):
        """处理好友请求（接受/拒绝/拉黑）"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            action = self.get_argument("action", "").strip()
            contact_id = int(self.get_argument("contact_id"))

            if action not in ("accept", "reject", "block"):
                self.write({"code": 1, "msg": "无效的操作"})
                return

            with get_connection() as conn:
                # 对方的请求：对方是 user_id, 我是 contact_id
                request = conn.execute(
                    "SELECT * FROM im_contacts WHERE user_id=? AND contact_id=? AND status='pending'",
                    (contact_id, user_id)
                ).fetchone()
                if not request:
                    self.write({"code": 1, "msg": "未找到待处理的好友请求"})
                    return

                if action == "accept":
                    conn.execute(
                        "UPDATE im_contacts SET status='accepted', created_at=datetime('now','localtime') WHERE user_id=? AND contact_id=?",
                        (contact_id, user_id)
                    )
                    # 建立双向好友关系
                    existing_reverse = conn.execute(
                        "SELECT * FROM im_contacts WHERE user_id=? AND contact_id=?",
                        (user_id, contact_id)
                    ).fetchone()
                    if existing_reverse:
                        conn.execute(
                            "UPDATE im_contacts SET status='accepted' WHERE user_id=? AND contact_id=?",
                            (user_id, contact_id)
                        )
                    else:
                        conn.execute(
                            "INSERT INTO im_contacts (user_id, contact_id, status) VALUES (?, ?, ?)",
                            (user_id, contact_id, "accepted")
                        )
                    self.write({"code": 0, "msg": "已接受好友请求"})
                elif action == "reject":
                    conn.execute(
                        "UPDATE im_contacts SET status='rejected' WHERE user_id=? AND contact_id=?",
                        (contact_id, user_id)
                    )
                    self.write({"code": 0, "msg": "已拒绝好友请求"})
                elif action == "block":
                    conn.execute(
                        "UPDATE im_contacts SET status='blocked' WHERE user_id=? AND contact_id=?",
                        (contact_id, user_id)
                    )
                    # 将我这边也标记为 block
                    me_existing = conn.execute(
                        "SELECT * FROM im_contacts WHERE user_id=? AND contact_id=?",
                        (user_id, contact_id)
                    ).fetchone()
                    if me_existing:
                        conn.execute(
                            "UPDATE im_contacts SET status='blocked' WHERE user_id=? AND contact_id=?",
                            (user_id, contact_id)
                        )
                    else:
                        conn.execute(
                            "INSERT INTO im_contacts (user_id, contact_id, status) VALUES (?, ?, ?)",
                            (user_id, contact_id, "blocked")
                        )
                    self.write({"code": 0, "msg": "已拉黑该用户"})
        except Exception as e:
            logger.error(f"Handle friend request error: {e}")
            self.write({"code": 1, "msg": f"操作失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除联系人"""
        try:
            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            user_id = self._get_user_id(username)
            contact_id = int(self.get_argument("contact_id"))

            with get_connection() as conn:
                conn.execute(
                    "DELETE FROM im_contacts WHERE user_id=? AND contact_id=?",
                    (user_id, contact_id)
                )
                self.write({"code": 0, "msg": "删除成功"})
        except Exception as e:
            logger.error(f"Delete contact error: {e}")
            self.write({"code": 1, "msg": f"删除联系人失败: {str(e)}"})
