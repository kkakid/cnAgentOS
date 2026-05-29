# Controller 公共基础类（BaseHandler)
"""
在tornado中
- 每一个Url对应一个RequestHandler 可以理解为Controller
- RequestHandler 提供 post 、 get 等方法来处理http请求

本程序提供一个统一的基础类，用于处理一些公共业务，如登录太的助理或获得逻辑，使其他Handler继承使用
"""
import tornado.web

class BaseHandler(tornado.web.RequestHandler):
    # 公共类的用户态认证机制
    # - 框架通过 xxx（） 的返回值来判断是否一已登录
    # - 如果返回None 则@tornado.web.authenticated 触发跳转到指定的路由URL ： login_url
    def get_current_user(self):
        # 返回当前登录用户的字符串 或None
        username = self.get_secure_cookie("username")
        if not username:
            return None
        return username.decode('utf-8') 