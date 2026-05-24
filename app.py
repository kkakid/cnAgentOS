# 程序的主入口
# 服务器容器+程序作用
# 服务器容器：提供http容器服务，程序放置于该容器中运行
# 程序：本体+智能瞭望与智能问数系统
import os
import logging
import tornado.ioloop
import tornado.web
from tornado.httpserver import HTTPServer

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

#from app.controllers.base import BaseHandler
# 引入 auth controller层
from app.controllers.auth import LoginHandler, LogoutHandler, RegisterHandler
from app.controllers.home import IndexHandler, DashboardHandler
from app.controllers.user import UserPageHandler, UserApiHandler, UserRoleApiHandler
from app.controllers.role import RolePageHandler, RoleApiHandler, RoleFunctionApiHandler
from app.controllers.function import FunctionPageHandler, FunctionApiHandler
from app.controllers.model_engine import ModelPageHandler, ModelApiHandler, ModelSystemHandler, ModelToggleHandler, ModelTokenStatsHandler, ModelChatTestHandler
from app.controllers.observation import ObservationPageHandler, ObservationApiHandler, ObservationToggleHandler, CollectPageHandler, CollectApiHandler, DataWarehousePageHandler, DataWarehouseApiHandler, DeepCollectApiHandler
from app.controllers.api_config import ApiConfigPageHandler, ApiConfigApiHandler, ApiConfigToggleHandler
from app.controllers.digital_employee import DigitalEmployeePageHandler, DigitalEmployeeApiHandler, DigitalEmployeeToggleHandler, EmployeeChatPageHandler, EmployeeChatApiHandler
from app.controllers.chat_assistant import ChatAssistantPageHandler, ChatAssistantApiHandler, ConversationApiHandler, MessageApiHandler
# 引入db - model层
from app.models.db import init_db

# class HealthHandler(tornado.web.RequestHandler):
#     def get(self):
#         self.write({"status":"ok"})

# class LoginHandler(BaseHandler):
#     def get(self):
#         self.write(f"""
#                    <h3>模拟登录验证测试BaseHandler</h3>
#                    <form method="post">
#                    {self.xsrf_form_html()}
#                    <button type = "submit">登录</button>
#                    </form>
#                    """)
#     def post(self):
#         next_url = self.get_argument("next","/private")
#         self.set_secure_cookie("username" , "admin")
#         # 写完安全的cookie后，跳转目标地址
#         self.redirect(next_url)

# class PrivateHandler(BaseHandler):
#     @tornado.web.authenticated
#     def get(self):
#         self.write(self.current_user)

def make_app():
    # return tornado.web.Application([
    #     ("/abc",HealthHandler),
    #     ("/login.jsp",HealthHandler),
    #     ("/",HealthHandler),
    #     ("/login.php",HealthHandler),
    # ],debug=True)
    # return tornado.web.Application([
    #     (r"/" , LoginHandler),
    #     ("/login.jsp",HealthHandler),
    #     (r"/abc" , HealthHandler),
    #     (r"/private" , PrivateHandler)
    # ],
    #     cookie_secret="demo-cookie-secret-change-me",
    #     login_url="/", # 登录页配置
    #     xsrf_cookies = True,
    #     debug = True
    #     ) 
    base_url = os.path.dirname(os.path.abspath(__file__))
    settings = dict(
        # 预留 view层的内容配置
        template_path = os.path.join(base_url , "app", "templates"),
        static_path = os.path.join(base_url , "app","static"),
        cookie_secret="demo-cookie-secret-change-me",
        login_url="/auth/login", # 登录页配置
        xsrf_cookies = True,
        debug = True
    )
    return tornado.web.Application([
        (r"/" , IndexHandler),
        (r"/dashboard" , DashboardHandler),
        (r"/auth/login", LoginHandler),
        (r"/auth/logout", LogoutHandler),
        (r"/auth/register", RegisterHandler),
        (r"/users", UserPageHandler),
        (r"/api/users", UserApiHandler),
        (r"/api/user_roles", UserRoleApiHandler),
        (r"/roles", RolePageHandler),
        (r"/api/roles", RoleApiHandler),
        (r"/api/role_functions", RoleFunctionApiHandler),
        (r"/functions", FunctionPageHandler),
        (r"/api/functions", FunctionApiHandler),
        (r"/models", ModelPageHandler),
        (r"/api/models", ModelApiHandler),
        (r"/api/model_system", ModelSystemHandler),
        (r"/api/model_toggle", ModelToggleHandler),
        (r"/api/model_token_stats", ModelTokenStatsHandler),
        (r"/api/model_chat_test", ModelChatTestHandler),
        (r"/observation_sources", ObservationPageHandler),
        (r"/api/observation_sources", ObservationApiHandler),
        (r"/api/observation_toggle", ObservationToggleHandler),
        (r"/collect", CollectPageHandler),
        (r"/api/collect", CollectApiHandler),
        (r"/data_warehouse", DataWarehousePageHandler),
        (r"/api/data_warehouse", DataWarehouseApiHandler),
        (r"/api/deep_collect", DeepCollectApiHandler),
        (r"/api_configs", ApiConfigPageHandler),
        (r"/api/api_configs", ApiConfigApiHandler),
        (r"/api/api_config_toggle", ApiConfigToggleHandler),
        (r"/digital_employees", DigitalEmployeePageHandler),
        (r"/api/digital_employees", DigitalEmployeeApiHandler),
        (r"/api/digital_employee_toggle", DigitalEmployeeToggleHandler),
        (r"/employee_chat", EmployeeChatPageHandler),
        (r"/api/employee_chat", EmployeeChatApiHandler),
        (r"/chat_assistant", ChatAssistantPageHandler),
        (r"/api/chat_assistant", ChatAssistantApiHandler),
        (r"/api/conversations", ConversationApiHandler),
        (r"/api/messages", MessageApiHandler),
    ],
      **settings
    ) 
    
    
if __name__ == "__main__":
    # 启动程序前，检查并初始化数据库
    init_db()
    app = make_app()
    app.listen(10086)
    
    print("===== Server 启动成功 ===== 端口：10086 =====", flush=True)
    tornado.ioloop.IOLoop.current().start()
