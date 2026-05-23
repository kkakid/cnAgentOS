# 认证相关的controller(登录、注册、退出、)

# 通过Handler 展示 mvc 中controller层如何接收表单，检验输入，调用model层，再渲染view层或跳转
# 登录态 用secure cookie 保存username

import tornado.web

from app.controllers.base import BaseHandler
from app.models.user import UserRepository

class LoginHandler(BaseHandler):
    # /auth/login
    # get : 渲染登录页
    # post:校验用户名和密码，通过后写入secure cookie 并跳转到目标页
    def get(self):
        # self.write(f"""
        #            <h3>登录</h3>
        #            <form method="post" action="/auth/login">
        #            {self.xsrf_form_html()}
        #            <input name="username">
        #            <input name = "password>
        #            <button type = "submit">登录</button>
                   
        #            </form>
        #            """)
        self.render("login.html" , title = "登录" , error=None)

    def post(self):
        username = self.get_body_argument("username","" or "").strip()
        password = self.get_body_argument("password","")
        if not username or not password :
            self.set_status(400)
            # return self.write(f"""
            #        <h3>登录</h3>
            #        用户名不能为空，输入为无效数据
            #        <form method="post" action="/auth/login">
            #        {self.xsrf_form_html()}
            #        <input name="username">
            #        <input name = "password>
            #        <button type = "submit">登录</button>
                   
            #        </form>
            #        """)
            return self.render("login.html" , title = "登录" , error="用户名不能为空，输入为无效数据")
        if UserRepository.vertify_user(username , password):
            self.set_status(401)
            # return self.write(f"""
            #        <h3>登录</h3>
            #        用户名或密码错误
            #        <form method="post" action="/auth/login">
            #        {self.xsrf_form_html()}
            #        <input name="username">
            #        <input name = "password>
            #        <button type = "submit">登录</button>
                   
            #        </form>
            #        """)
            return self.render("login.html" , title = "登录" , error="用户名或密码错误")
        
        # 登录成功逻辑
        self.set_secure_cookie("username",username)
        self.redirect("/")
        
class LogoutHandler(BaseHandler):
    def post(self):
        self.clear_cookie("username")
        self.redirect("/auth/login")     