import json
import logging
import os
import httpx
import tornado.web
from app.controllers.base import BaseHandler
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class ImGroupManagerHandler(BaseHandler):
    """群组管理页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_group_manager.html")


class ImGroupApiHandler(BaseHandler):
    """群组管理接口"""

    @tornado.web.authenticated
    def get(self):
        """列出所有群组 或 查看群成员"""
        try:
            action = self.get_argument("action", "list").strip()
            if action == "members":
                conv_id = int(self.get_argument("id", 0))
                if not conv_id:
                    self.write({"code": 1, "msg": "缺少群组ID"})
                    return
                with get_connection() as conn:
                    rows = conn.execute(
                        """SELECT im.role, im.nickname, im.joined_at,
                                  u.id AS user_id, u.username
                           FROM im_members im
                           JOIN users u ON im.user_id = u.id
                           WHERE im.conversation_id = ?
                           ORDER BY im.role DESC, im.joined_at ASC""",
                        (conv_id,)
                    ).fetchall()
                    self.write({"code": 0, "data": [dict(r) for r in rows]})
                return

            page = int(self.get_argument("page", 1))
            limit = int(self.get_argument("limit", 20))
            offset = (page - 1) * limit

            with get_connection() as conn:
                total = conn.execute(
                    "SELECT count(*) as cnt FROM im_conversations WHERE type='group'"
                ).fetchone()["cnt"]
                rows = conn.execute(
                    """SELECT ic.*, u.username AS creator_name,
                              (SELECT count(*) FROM im_members im WHERE im.conversation_id = ic.id) AS member_count
                       FROM im_conversations ic
                       LEFT JOIN users u ON ic.created_by = u.id
                       WHERE ic.type = 'group'
                       ORDER BY ic.created_at DESC
                       LIMIT ? OFFSET ?""",
                    (limit, offset)
                ).fetchall()
                data = [dict(r) for r in rows]
                self.write({"code": 0, "msg": "", "count": total, "data": data})
        except Exception as e:
            logger.error(f"List groups error: {e}")
            self.write({"code": 1, "msg": f"获取群组列表失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """发布群公告"""
        try:
            conversation_id = int(self.get_argument("conversation_id"))
            content = self.get_argument("content", "").strip()
            if not content:
                self.write({"code": 1, "msg": "公告内容不能为空"})
                return

            username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
            with get_connection() as conn:
                user_row = conn.execute(
                    "SELECT id FROM users WHERE username=?", (username,)
                ).fetchone()
                if not user_row:
                    self.write({"code": 1, "msg": "用户不存在"})
                    return
                created_by = user_row["id"]

                conn.execute(
                    """INSERT INTO im_announcements (conversation_id, content, created_by)
                       VALUES (?, ?, ?)""",
                    (conversation_id, content, created_by)
                )
                self.write({"code": 0, "msg": "公告发布成功"})
        except Exception as e:
            logger.error(f"Create announcement error: {e}")
            self.write({"code": 1, "msg": f"发布公告失败: {str(e)}"})

    @tornado.web.authenticated
    def put(self):
        """更新群组状态（封禁/解封/解散）"""
        try:
            group_id = int(self.get_argument("id"))
            action = self.get_argument("action", "").strip()

            if action not in ("ban", "unban", "dissolve"):
                self.write({"code": 1, "msg": "无效操作"})
                return

            with get_connection() as conn:
                if action == "ban":
                    conn.execute("UPDATE im_conversations SET status='banned' WHERE id=?", (group_id,))
                    self.write({"code": 0, "msg": "群组已封禁"})
                elif action == "unban":
                    conn.execute("UPDATE im_conversations SET status='active' WHERE id=?", (group_id,))
                    self.write({"code": 0, "msg": "群组已解封"})
                elif action == "dissolve":
                    conn.execute("UPDATE im_conversations SET status='deleted' WHERE id=?", (group_id,))
                    self.write({"code": 0, "msg": "群组已解散"})
        except Exception as e:
            logger.error(f"Update group error: {e}")
            self.write({"code": 1, "msg": f"操作失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除群组"""
        try:
            group_id = int(self.get_argument("id"))
            with get_connection() as conn:
                conn.execute("DELETE FROM im_members WHERE conversation_id=?", (group_id,))
                conn.execute("DELETE FROM im_messages WHERE conversation_id=?", (group_id,))
                conn.execute("DELETE FROM im_announcements WHERE conversation_id=?", (group_id,))
                conn.execute("DELETE FROM im_conversations WHERE id=?", (group_id,))
                self.write({"code": 0, "msg": "群组已删除"})
        except Exception as e:
            logger.error(f"Delete group error: {e}")
            self.write({"code": 1, "msg": f"删除群组失败: {str(e)}"})


class ImAnnouncementApiHandler(BaseHandler):
    """群公告接口"""

    @tornado.web.authenticated
    def get(self):
        """获取群公告列表"""
        try:
            conversation_id = int(self.get_argument("conversation_id"))
            with get_connection() as conn:
                rows = conn.execute(
                    """SELECT ia.*, u.username AS creator_name
                       FROM im_announcements ia
                       LEFT JOIN users u ON ia.created_by = u.id
                       WHERE ia.conversation_id = ?
                       ORDER BY ia.is_pinned DESC, ia.created_at DESC""",
                    (conversation_id,)
                ).fetchall()
                data = [dict(r) for r in rows]
                self.write({"code": 0, "data": data})
        except Exception as e:
            logger.error(f"Get announcements error: {e}")
            self.write({"code": 1, "msg": f"获取公告失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除公告"""
        try:
            announcement_id = int(self.get_argument("id"))
            with get_connection() as conn:
                conn.execute("DELETE FROM im_announcements WHERE id=?", (announcement_id,))
                self.write({"code": 0, "msg": "公告已删除"})
        except Exception as e:
            logger.error(f"Delete announcement error: {e}")
            self.write({"code": 1, "msg": f"删除公告失败: {str(e)}"})


class ImFileManagerHandler(BaseHandler):
    """文件管理页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_file_manager.html")


class ImFileAdminApiHandler(BaseHandler):
    """文件管理接口"""

    @tornado.web.authenticated
    def get(self):
        """列出所有文件（Layui表格格式），支持查重"""
        try:
            action = self.get_argument("action", "list").strip()
            page = int(self.get_argument("page", 1))
            limit = int(self.get_argument("limit", 20))
            offset = (page - 1) * limit

            if action == "duplicates":
                with get_connection() as conn:
                    rows = conn.execute(
                        """SELECT md5_hash, count(*) as dup_count,
                                  group_concat(original_name, ', ') AS file_names,
                                  MIN(id) as first_id
                           FROM im_files
                           GROUP BY md5_hash
                           HAVING count(*) > 1
                           ORDER BY dup_count DESC
                           LIMIT ? OFFSET ?""",
                        (limit, offset)
                    ).fetchall()
                    total = conn.execute(
                        """SELECT count(*) as cnt FROM (
                               SELECT md5_hash FROM im_files
                               GROUP BY md5_hash
                               HAVING count(*) > 1
                           )""",
                    ).fetchone()["cnt"]
                    data = [dict(r) for r in rows]
                    self.write({"code": 0, "msg": "", "count": total, "data": data})
            else:
                with get_connection() as conn:
                    total = conn.execute("SELECT count(*) as cnt FROM im_files").fetchone()["cnt"]
                    rows = conn.execute(
                        """SELECT f.*, u.username AS uploader_name
                           FROM im_files f
                           LEFT JOIN users u ON f.uploaded_by = u.id
                           ORDER BY f.created_at DESC
                           LIMIT ? OFFSET ?""",
                        (limit, offset)
                    ).fetchall()
                    data = [dict(r) for r in rows]
                    self.write({"code": 0, "msg": "", "count": total, "data": data})
        except Exception as e:
            logger.error(f"List files error: {e}")
            self.write({"code": 1, "msg": f"获取文件列表失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """清理孤儿文件（action=cleanup）"""
        try:
            action = self.get_argument("action", "").strip()
            if action == "cleanup":
                with get_connection() as conn:
                    # 找出未被任何消息引用的文件
                    rows = conn.execute(
                        """SELECT f.id, f.stored_path
                           FROM im_files f
                           WHERE f.id NOT IN (
                               SELECT DISTINCT file_id FROM im_messages WHERE file_id IS NOT NULL
                           )"""
                    ).fetchall()
                    cleaned = 0
                    for row in rows:
                        # 尝试删除物理文件
                        try:
                            file_path = row["stored_path"]
                            if not os.path.isabs(file_path):
                                absolute_path = os.path.join(
                                    os.path.dirname(__file__), "..", file_path.lstrip("/")
                                )
                                absolute_path = os.path.abspath(absolute_path)
                            else:
                                absolute_path = file_path
                            if os.path.exists(absolute_path):
                                os.remove(absolute_path)
                        except Exception:
                            pass
                        conn.execute("DELETE FROM im_files WHERE id=?", (row["id"],))
                        cleaned += 1
                    self.write({"code": 0, "msg": f"已清理 {cleaned} 个孤儿文件"})
            else:
                self.write({"code": 1, "msg": "无效操作"})
        except Exception as e:
            logger.error(f"Cleanup files error: {e}")
            self.write({"code": 1, "msg": f"清理文件失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除文件"""
        try:
            file_id = int(self.get_argument("id"))
            with get_connection() as conn:
                file_record = conn.execute(
                    "SELECT * FROM im_files WHERE id=?", (file_id,)
                ).fetchone()
                if not file_record:
                    self.write({"code": 1, "msg": "文件不存在"})
                    return
                conn.execute("DELETE FROM im_files WHERE id=?", (file_id,))
                self.write({"code": 0, "msg": "文件已删除"})
        except Exception as e:
            logger.error(f"Delete file error: {e}")
            self.write({"code": 1, "msg": f"删除文件失败: {str(e)}"})


class ImServerManagerHandler(BaseHandler):
    """IM服务器管理页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_server_manager.html")


class ImServerApiHandler(BaseHandler):
    """IM服务器管理接口"""

    @tornado.web.authenticated
    def get(self):
        """列出服务器（Layui表格格式）"""
        try:
            page = int(self.get_argument("page", 1))
            limit = int(self.get_argument("limit", 20))
            offset = (page - 1) * limit

            with get_connection() as conn:
                total = conn.execute("SELECT count(*) as cnt FROM im_servers").fetchone()["cnt"]
                rows = conn.execute(
                    """SELECT * FROM im_servers
                       ORDER BY priority DESC, id ASC
                       LIMIT ? OFFSET ?""",
                    (limit, offset)
                ).fetchall()
                data = [dict(r) for r in rows]
                self.write({"code": 0, "msg": "", "count": total, "data": data})
        except Exception as e:
            logger.error(f"List servers error: {e}")
            self.write({"code": 1, "msg": f"获取服务器列表失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """添加服务器或健康检查"""
        try:
            action = self.get_argument("action", "").strip()
            if action == "health_check":
                server_id = int(self.get_argument("id", 0))
                with get_connection() as conn:
                    server = conn.execute(
                        "SELECT * FROM im_servers WHERE id=?", (server_id,)
                    ).fetchone()
                    if not server:
                        self.write({"code": 1, "msg": "服务器不存在"})
                        return
                    host = server["host"]
                    port = server["port"]
                    try:
                        import socket
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        result = sock.connect_ex((host, port))
                        sock.close()
                        if result == 0:
                            conn.execute(
                                "UPDATE im_servers SET status='online' WHERE id=?",
                                (server_id,)
                            )
                            self.write({"code": 0, "msg": f"服务器 {host}:{port} 健康检查通过"})
                        else:
                            conn.execute(
                                "UPDATE im_servers SET status='offline' WHERE id=?",
                                (server_id,)
                            )
                            self.write({"code": 1, "msg": f"服务器 {host}:{port} 无法连接"})
                    except Exception as ex:
                        conn.execute(
                            "UPDATE im_servers SET status='offline' WHERE id=?",
                            (server_id,)
                        )
                        self.write({"code": 1, "msg": f"健康检查失败: {str(ex)}"})
                return

            # 添加服务器
            name = self.get_argument("name", "").strip()
            host = self.get_argument("host", "").strip()
            port = int(self.get_argument("port", 8080))
            priority = int(self.get_argument("priority", 0))

            if not name or not host:
                self.write({"code": 1, "msg": "名称和主机地址不能为空"})
                return

            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO im_servers (name, host, port, priority)
                       VALUES (?, ?, ?, ?)""",
                    (name, host, port, priority)
                )
                self.write({"code": 0, "msg": "服务器添加成功"})
        except Exception as e:
            logger.error(f"Add server error: {e}")
            self.write({"code": 1, "msg": f"操作失败: {str(e)}"})

    @tornado.web.authenticated
    def put(self):
        """更新服务器"""
        try:
            server_id = int(self.get_argument("id"))
            name = self.get_argument("name", "").strip()
            host = self.get_argument("host", "").strip()
            port = int(self.get_argument("port", 8080))
            priority = int(self.get_argument("priority", 0))

            if not name or not host:
                self.write({"code": 1, "msg": "名称和主机地址不能为空"})
                return

            with get_connection() as conn:
                conn.execute(
                    """UPDATE im_servers SET name=?, host=?, port=?, priority=?
                       WHERE id=?""",
                    (name, host, port, priority, server_id)
                )
                self.write({"code": 0, "msg": "服务器更新成功"})
        except Exception as e:
            logger.error(f"Update server error: {e}")
            self.write({"code": 1, "msg": f"更新服务器失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除服务器"""
        try:
            server_id = int(self.get_argument("id"))
            with get_connection() as conn:
                conn.execute("DELETE FROM im_servers WHERE id=?", (server_id,))
                self.write({"code": 0, "msg": "服务器已删除"})
        except Exception as e:
            logger.error(f"Delete server error: {e}")
            self.write({"code": 1, "msg": f"删除服务器失败: {str(e)}"})


class ImToolManagerHandler(BaseHandler):
    """工具管理页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("im_tool_manager.html")


class ImToolApiHandler(BaseHandler):
    """工具管理接口"""

    @tornado.web.authenticated
    def get(self):
        """列出工具（Layui表格格式），支持查看绑定信息"""
        try:
            page = int(self.get_argument("page", 1))
            limit = int(self.get_argument("limit", 20))
            offset = (page - 1) * limit

            with get_connection() as conn:
                rows = conn.execute(
                    """SELECT t.*,
                              GROUP_CONCAT(de.name) AS bound_employees
                       FROM im_tools t
                       LEFT JOIN im_tool_bindings tb ON t.id = tb.tool_id
                       LEFT JOIN digital_employees de ON tb.employee_id = de.id
                       GROUP BY t.id
                       ORDER BY t.created_at DESC
                       LIMIT ? OFFSET ?""",
                    (limit, offset)
                ).fetchall()
                total_row = conn.execute("SELECT count(*) as cnt FROM im_tools").fetchone()
                total = total_row["cnt"] if total_row else 0
                data = [dict(r) for r in rows]
                self.write({"code": 0, "msg": "", "count": total, "data": data})
        except Exception as e:
            logger.error(f"List tools error: {e}")
            self.write({"code": 1, "msg": f"获取工具列表失败: {str(e)}"})

    @tornado.web.authenticated
    def post(self):
        """添加工具 或 绑定/解绑工具"""
        try:
            action = self.get_argument("action", "").strip()

            if action == "bind":
                tool_id = int(self.get_argument("tool_id"))
                employee_id = int(self.get_argument("employee_id"))
                with get_connection() as conn:
                    conn.execute(
                        "INSERT OR IGNORE INTO im_tool_bindings (tool_id, employee_id) VALUES (?, ?)",
                        (tool_id, employee_id)
                    )
                    self.write({"code": 0, "msg": "绑定成功"})
                return

            if action == "unbind":
                tool_id = int(self.get_argument("tool_id"))
                employee_id = int(self.get_argument("employee_id"))
                with get_connection() as conn:
                    conn.execute(
                        "DELETE FROM im_tool_bindings WHERE tool_id=? AND employee_id=?",
                        (tool_id, employee_id)
                    )
                    self.write({"code": 0, "msg": "解绑成功"})
                return

            # 默认：添加工具
            name = self.get_argument("name", "").strip()
            description = self.get_argument("description", "").strip()
            tool_type = self.get_argument("tool_type", "").strip()
            config_json = self.get_argument("config_json", "{}").strip()

            if not name or not tool_type:
                self.write({"code": 1, "msg": "名称和工具类型不能为空"})
                return

            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO im_tools (name, description, tool_type, config_json)
                       VALUES (?, ?, ?, ?)""",
                    (name, description, tool_type, config_json)
                )
                self.write({"code": 0, "msg": "工具添加成功"})
        except Exception as e:
            logger.error(f"Add/bind tool error: {e}")
            self.write({"code": 1, "msg": f"操作失败: {str(e)}"})

    @tornado.web.authenticated
    def put(self):
        """更新工具"""
        try:
            tool_id = int(self.get_argument("id"))
            name = self.get_argument("name", "").strip()
            description = self.get_argument("description", "").strip()
            tool_type = self.get_argument("tool_type", "").strip()
            config_json = self.get_argument("config_json", "{}").strip()
            is_enabled = int(self.get_argument("is_enabled", 1))

            if not name or not tool_type:
                self.write({"code": 1, "msg": "名称和工具类型不能为空"})
                return

            with get_connection() as conn:
                conn.execute(
                    """UPDATE im_tools SET name=?, description=?, tool_type=?,
                       config_json=?, is_enabled=? WHERE id=?""",
                    (name, description, tool_type, config_json, is_enabled, tool_id)
                )
                self.write({"code": 0, "msg": "工具更新成功"})
        except Exception as e:
            logger.error(f"Update tool error: {e}")
            self.write({"code": 1, "msg": f"更新工具失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        """删除工具"""
        try:
            tool_id = int(self.get_argument("id"))
            with get_connection() as conn:
                conn.execute("DELETE FROM im_tool_bindings WHERE tool_id=?", (tool_id,))
                conn.execute("DELETE FROM im_tools WHERE id=?", (tool_id,))
                self.write({"code": 0, "msg": "工具已删除"})
        except Exception as e:
            logger.error(f"Delete tool error: {e}")
            self.write({"code": 1, "msg": f"删除工具失败: {str(e)}"})
