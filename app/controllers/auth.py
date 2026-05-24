import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository
from app.models.db import get_connection


class LoginHandler(BaseHandler):
    def get(self):
        next_url = self.get_argument("next", "/")
        self.render("login.html", title="登录", error=None, next_url=next_url)

    def post(self):
        username = self.get_body_argument("username", "").strip()
        password = self.get_body_argument("password", "")
        if not username or not password:
            self.set_status(400)
            return self.render("login.html", title="登录",
                             error="用户名不能为空，输入为无效数据",
                             next_url=self.get_argument("next", "/"))
        if not UserRepository.vertify_user(username, password):
            self.set_status(401)
            return self.render("login.html", title="登录",
                             error="用户名或密码错误",
                             next_url=self.get_argument("next", "/"))

        self.set_secure_cookie("username", username)

        next_url = self.get_argument("next", "/")
        if next_url == "/" or next_url == "":
            next_url = self._get_home_for_user(username)
        self.redirect(next_url)

    def _get_home_for_user(self, username):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT r.is_system, r.name FROM roles r
                   INNER JOIN user_roles ur ON r.id = ur.role_id
                   INNER JOIN users u ON u.id = ur.user_id
                   WHERE u.username = ? LIMIT 1""",
                (username,)
            ).fetchone()
            if row and row["is_system"] == 1:
                return "/"
            return "/chat_assistant"


class RegisterHandler(BaseHandler):
    def get(self):
        self.render("register.html", error=None)

    def post(self):
        username = self.get_body_argument("username", "").strip()
        password = self.get_body_argument("password", "").strip()
        password2 = self.get_body_argument("password2", "").strip()

        if not username or not password:
            return self.render("register.html", error="用户名和密码不能为空")
        if len(username) < 2:
            return self.render("register.html", error="用户名至少2个字符")
        if len(password) < 6:
            return self.render("register.html", error="密码至少6个字符")
        if password != password2:
            return self.render("register.html", error="两次输入的密码不一致")

        success = UserRepository.create_user(username, password)
        if not success:
            return self.render("register.html", error="用户名已存在，请换一个")

        # Assign "普通用户" role
        with get_connection() as conn:
            user = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            role = conn.execute("SELECT id FROM roles WHERE name='普通用户'").fetchone()
            if user and role:
                conn.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)",
                           (user["id"], role["id"]))

        self.set_secure_cookie("username", username)
        self.redirect("/chat_assistant")


class LogoutHandler(BaseHandler):
    def post(self):
        self.clear_cookie("username")
        self.redirect("/auth/login")
