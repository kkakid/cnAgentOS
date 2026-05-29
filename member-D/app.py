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

# 引入 controller层
from app.controllers.auth import LoginHandler, LogoutHandler, RegisterHandler
from app.controllers.home import IndexHandler, DashboardHandler
from app.controllers.user import UserPageHandler, UserApiHandler, UserRoleApiHandler
from app.controllers.role import RolePageHandler, RoleApiHandler, RoleFunctionApiHandler
from app.controllers.function import FunctionPageHandler, FunctionApiHandler
from app.controllers.model_engine import ModelPageHandler, ModelApiHandler, ModelSystemHandler, ModelToggleHandler, ModelTokenStatsHandler, ModelChatTestHandler
from app.controllers.observation import ObservationPageHandler, ObservationApiHandler, ObservationToggleHandler, CollectPageHandler, CollectApiHandler, DataWarehousePageHandler, DataWarehouseApiHandler, DeepCollectApiHandler, DeepCollectDetailHandler, AutoCollectConfigApiHandler, AutoCollectTriggerHandler
from app.controllers.api_config import ApiConfigPageHandler, ApiConfigApiHandler, ApiConfigToggleHandler
from app.controllers.digital_employee import DigitalEmployeePageHandler, DigitalEmployeeApiHandler, DigitalEmployeeToggleHandler, EmployeeChatPageHandler, EmployeeChatApiHandler
from app.controllers.chat_assistant import ChatAssistantPageHandler, ChatAssistantApiHandler, ConversationApiHandler, MessageApiHandler

# 新增：系统管理
from app.controllers.system import DbConfigPageHandler, DbConfigApiHandler, AuditLogPageHandler, AuditLogApiHandler

# 新增：IM即时通信
from app.controllers.im_chat import (
    ImEntryHandler, ImMainHandler,
    ImConversationApiHandler, ImMessageApiHandler,
    ImMessagePollHandler, ImUnreadApiHandler
)
from app.controllers.im_contact import ImContactPageHandler, ImContactApiHandler
from app.controllers.im_file import ImFileApiHandler
from app.controllers.im_admin import (
    ImGroupManagerHandler, ImGroupApiHandler, ImAnnouncementApiHandler,
    ImFileManagerHandler, ImFileAdminApiHandler,
    ImServerManagerHandler, ImServerApiHandler,
    ImToolManagerHandler, ImToolApiHandler
)
from app.controllers.im_employee import ImEmployeeTriggerHandler

# 新增：智慧舆情
from app.controllers.sentiment import (
    SentimentDashboardHandler, SentimentStatsApiHandler,
    SentimentAnalyzeApiHandler, SentimentReportApiHandler,
    SentimentSnapshotApiHandler
)
from app.controllers.weather_effect import WeatherEffectPageHandler, WeatherApiHandler
from app.controllers.auto_collect import AutoCollectPageHandler
from app.controllers.gesture_ws import GestureWebSocketHandler
from app.controllers.base import BaseHandler

class GesturePageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("gesture.html")

# 引入db - model层
from app.models.db import init_db


def make_app():
    base_url = os.path.dirname(os.path.abspath(__file__))
    settings = dict(
        template_path = os.path.join(base_url, "app", "templates"),
        static_path = os.path.join(base_url, "app", "static"),
        cookie_secret="a8f3c9e21b764d5f9a0c2e81b3d7f65e4c1a9d8b7e3f2c5d6a0b1c3d4e5f6a7b8",
        login_url="/auth/login",
        xsrf_cookies = True,
        debug = True
    )
    return tornado.web.Application([
        # === 基础功能 ===
        (r"/", IndexHandler),
        (r"/dashboard", DashboardHandler),
        (r"/auth/login", LoginHandler),
        (r"/auth/logout", LogoutHandler),
        (r"/auth/register", RegisterHandler),
        # === 用户管理 ===
        (r"/users", UserPageHandler),
        (r"/api/users", UserApiHandler),
        (r"/api/user_roles", UserRoleApiHandler),
        # === 角色管理 ===
        (r"/roles", RolePageHandler),
        (r"/api/roles", RoleApiHandler),
        (r"/api/role_functions", RoleFunctionApiHandler),
        # === 菜单管理 ===
        (r"/functions", FunctionPageHandler),
        (r"/api/functions", FunctionApiHandler),
        # === AI模型引擎 ===
        (r"/models", ModelPageHandler),
        (r"/api/models", ModelApiHandler),
        (r"/api/model_system", ModelSystemHandler),
        (r"/api/model_toggle", ModelToggleHandler),
        (r"/api/model_token_stats", ModelTokenStatsHandler),
        (r"/api/model_chat_test", ModelChatTestHandler),
        # === 智能瞭望 ===
        (r"/observation_sources", ObservationPageHandler),
        (r"/api/observation_sources", ObservationApiHandler),
        (r"/api/observation_toggle", ObservationToggleHandler),
        (r"/collect", CollectPageHandler),
        (r"/api/collect", CollectApiHandler),
        (r"/data_warehouse", DataWarehousePageHandler),
        (r"/api/data_warehouse", DataWarehouseApiHandler),
        (r"/api/deep_collect", DeepCollectApiHandler),
        (r"/api/deep_collect_detail", DeepCollectDetailHandler),

        # === 自动采集 ===
        (r"/auto_collect", AutoCollectPageHandler),
        (r"/api/auto_collect/config", AutoCollectConfigApiHandler),
        (r"/api/auto_collect/trigger", AutoCollectTriggerHandler),
        # === API配置 ===
        (r"/api_configs", ApiConfigPageHandler),
        (r"/api/api_configs", ApiConfigApiHandler),
        (r"/api/api_config_toggle", ApiConfigToggleHandler),
        # === 数字员工 ===
        (r"/digital_employees", DigitalEmployeePageHandler),
        (r"/api/digital_employees", DigitalEmployeeApiHandler),
        (r"/api/digital_employee_toggle", DigitalEmployeeToggleHandler),
        (r"/employee_chat", EmployeeChatPageHandler),
        (r"/api/employee_chat", EmployeeChatApiHandler),
        # === AI智能问数 ===
        (r"/chat_assistant", ChatAssistantPageHandler),
        (r"/api/chat_assistant", ChatAssistantApiHandler),
        (r"/api/conversations", ConversationApiHandler),
        (r"/api/messages", MessageApiHandler),

        # === 任务2：IM即时通信子系统（用户侧） ===
        (r"/im", ImEntryHandler),
        (r"/im/main", ImMainHandler),
        (r"/im/contacts", ImContactPageHandler),
        (r"/api/im/conversations", ImConversationApiHandler),
        (r"/api/im/messages", ImMessageApiHandler),
        (r"/api/im/messages/poll", ImMessagePollHandler),
        (r"/api/im/contacts", ImContactApiHandler),
        (r"/api/im/files", ImFileApiHandler),
        (r"/api/im/employee_trigger", ImEmployeeTriggerHandler),
        (r"/api/im/unread", ImUnreadApiHandler),

        # === 任务2：IM后台管理（管理侧） ===
        (r"/admin/im/groups", ImGroupManagerHandler),
        (r"/api/admin/im/groups", ImGroupApiHandler),
        (r"/api/admin/im/announcements", ImAnnouncementApiHandler),
        (r"/admin/im/files", ImFileManagerHandler),
        (r"/api/admin/im/files", ImFileAdminApiHandler),
        (r"/admin/im/servers", ImServerManagerHandler),
        (r"/api/admin/im/servers", ImServerApiHandler),
        (r"/admin/im/tools", ImToolManagerHandler),
        (r"/api/admin/im/tools", ImToolApiHandler),

        # === 任务3：智慧舆情 ===
        (r"/sentiment", SentimentDashboardHandler),
        (r"/api/sentiment/stats", SentimentStatsApiHandler),
        (r"/api/sentiment/analyze", SentimentAnalyzeApiHandler),
        (r"/api/sentiment/reports", SentimentReportApiHandler),
        (r"/api/sentiment/snapshots", SentimentSnapshotApiHandler),

        # === 任务5：多数据库 ===
        (r"/admin/db_config", DbConfigPageHandler),
        (r"/api/admin/db_config", DbConfigApiHandler),
        (r"/admin/audit_logs", AuditLogPageHandler),
        (r"/api/admin/audit_logs", AuditLogApiHandler),

        # === 任务4：天气特效 ===
        (r"/weather_effect", WeatherEffectPageHandler),
        (r"/api/weather/current", WeatherApiHandler),

        # === 任务4：手势控制（摄像头WebSocket） ===
        (r"/gesture", GesturePageHandler),
        (r"/gesture_ws", GestureWebSocketHandler),
    ],
      **settings
    )


if __name__ == "__main__":
    init_db()
    app = make_app()
    app.listen(10086)

    # 启动自动采集调度器
    from app.controllers.auto_collect import get_scheduler, AutoCollectPageHandler
    scheduler = get_scheduler()
    scheduler.start(tornado.ioloop.IOLoop.current())

    print("===== Server 启动成功 ===== 端口：10086 =====", flush=True)
    print("[AutoCollect] 自动采集调度器已就绪", flush=True)
    tornado.ioloop.IOLoop.current().start()
