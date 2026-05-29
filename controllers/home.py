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
        stats = {}
        with get_connection() as conn:
            stats["user_count"] = conn.execute(
                "SELECT count(*) as cnt FROM users"
            ).fetchone()["cnt"]

            today = conn.execute("SELECT date('now','localtime')").fetchone()[0]
            ai_conv_today = conn.execute(
                "SELECT count(*) as cnt FROM conversations WHERE date(created_at)=?",
                (today,)
            ).fetchone()["cnt"]
            im_msg_today = conn.execute(
                "SELECT count(*) as cnt FROM im_messages WHERE date(created_at)=?",
                (today,)
            ).fetchone()["cnt"]
            stats["conv_today"] = ai_conv_today + im_msg_today

            stats["data_count"] = conn.execute(
                "SELECT count(*) as cnt FROM collected_data"
            ).fetchone()["cnt"]

            stats["model_count"] = conn.execute(
                "SELECT count(*) as cnt FROM ai_models WHERE is_enabled=1"
            ).fetchone()["cnt"]

            stats["emp_count"] = conn.execute(
                "SELECT count(*) as cnt FROM digital_employees"
            ).fetchone()["cnt"]

            high_risk = conn.execute(
                "SELECT count(*) as cnt FROM sentiment_results WHERE risk_level IN ('high','critical')"
            ).fetchone()["cnt"]
            stats["risk_count"] = high_risk

            db_row = conn.execute(
                "SELECT db_type FROM db_config WHERE is_active=1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            stats["db_type"] = db_row["db_type"] if db_row else "sqlite"

        self.render("dashboard.html", stats=stats)