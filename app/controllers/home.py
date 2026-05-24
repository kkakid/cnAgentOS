import tornado.web
from app.controllers.base import BaseHandler
from app.models.db import get_connection

class IndexHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        username = self.current_user

        # 非管理员用户重定向到聊天助手
        with get_connection() as conn:
            user = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            if user:
                role_row = conn.execute(
                    """SELECT r.is_system FROM roles r
                       INNER JOIN user_roles ur ON r.id = ur.role_id
                       WHERE ur.user_id = ? LIMIT 1""",
                    (user["id"],)
                ).fetchone()
                if not role_row or role_row["is_system"] != 1:
                    self.redirect("/chat_assistant")
                    return
        
        # 获取用户的菜单权限
        menus = []
        with get_connection() as conn:
            user = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            if user:
                # 查询用户角色
                user_role = conn.execute("SELECT role_id FROM user_roles WHERE user_id=?", (user["id"],)).fetchone()
                if user_role:
                    role_id = user_role["role_id"]
                    role = conn.execute("SELECT is_system FROM roles WHERE id=?", (role_id,)).fetchone()
                    
                    if role and role["is_system"] == 1:
                        # 超级管理员，获取所有菜单
                        rows = conn.execute("SELECT * FROM functions ORDER BY sort_order ASC, id ASC").fetchall()
                    else:
                        # 普通角色，获取分配的菜单
                        rows = conn.execute('''
                            SELECT f.* FROM functions f
                            INNER JOIN role_functions rf ON f.id = rf.function_id
                            WHERE rf.role_id = ?
                            ORDER BY f.sort_order ASC, f.id ASC
                        ''', (role_id,)).fetchall()
                    
                    # 转为树形结构
                    items = [dict(row) for row in rows]
                    item_map = {item["id"]: item for item in items}
                    for item in items:
                        if item["parent_id"] and item["parent_id"] != 0 and item["parent_id"] in item_map:
                            parent = item_map[item["parent_id"]]
                            if "children" not in parent:
                                parent["children"] = []
                            parent["children"].append(item)
                        else:
                            menus.append(item)
                            
        self.render("index.html" , title="后台" , username=username, menus=menus)

class DashboardHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("dashboard.html")