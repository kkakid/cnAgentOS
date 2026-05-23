import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository

class UserPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("user_list.html")

class UserApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        # 获取分页参数
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        
        total, users = UserRepository.get_users(page, limit)
        
        # 返回 Layui table 所需的 JSON 格式
        self.write({
            "code": 0,
            "msg": "",
            "count": total,
            "data": users
        })

    @tornado.web.authenticated
    def post(self):
        # 新增用户
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()
        
        if not username or not password:
            return self.write({"code": 1, "msg": "用户名或密码不能为空"})
            
        success = UserRepository.create_user(username, password)
        if success:
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "用户名已存在"})

    @tornado.web.authenticated
    def put(self):
        # 修改用户
        user_id = int(self.get_argument("id"))
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()
        
        if not username:
            return self.write({"code": 1, "msg": "用户名不能为空"})
            
        # 如果密码为空，则不修改密码
        success = UserRepository.update_user(user_id, username, password if password else None)
        if success:
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败，可能用户名已存在"})

    @tornado.web.authenticated
    def delete(self):
        # 删除用户（支持单个或批量）
        # 约定前端传来的 ids 是逗号分隔的字符串，例如 "1,2,3"
        ids_str = self.get_argument("ids", "")
        if not ids_str:
            return self.write({"code": 1, "msg": "请选择要删除的用户"})
            
        user_ids = [int(id.strip()) for id in ids_str.split(",") if id.strip().isdigit()]
        
        if len(user_ids) == 1:
            UserRepository.delete_user(user_ids[0])
        else:
            UserRepository.batch_delete_users(user_ids)
            
        self.write({"code": 0, "msg": "删除成功"})
