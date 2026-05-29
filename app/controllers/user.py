import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.user import UserRepository
from app.models.role import RoleRepository
from app.models.db import get_connection

class UserPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        roles = RoleRepository.get_all_roles()
        self.render("user_list.html", roles=roles)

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
        role_ids_str = self.get_argument("role_ids", "").strip()
        
        if not username or not password:
            return self.write({"code": 1, "msg": "用户名或密码不能为空"})
            
        success = UserRepository.create_user(username, password)
        if success:
            # 获取刚创建的用户ID并绑定角色
            with self.application.settings.get('db_conn') or __import__('app.models.db', fromlist=['get_connection']).get_connection() as conn:
                new_user = conn.execute("select id from users where username=?", (username,)).fetchone()
                if new_user and role_ids_str:
                    role_ids = [int(r.strip()) for r in role_ids_str.split(",") if r.strip().isdigit()]
                    UserRepository.set_user_roles(new_user["id"], role_ids)
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "用户名已存在"})

    @tornado.web.authenticated
    def put(self):
        # 修改用户
        user_id = int(self.get_argument("id"))
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "").strip()
        role_ids_str = self.get_argument("role_ids", "").strip()
        
        if not username:
            return self.write({"code": 1, "msg": "用户名不能为空"})
        
        # 检查是否是admin用户
        user = UserRepository.get_user_by_username(username)
        if user and user["username"] == "admin":
            # admin用户只能改密码
            if password:
                success = UserRepository.update_user(user_id, "admin", password)
                if success:
                    self.write({"code": 0, "msg": "密码修改成功"})
                else:
                    self.write({"code": 1, "msg": "密码修改失败"})
            else:
                self.write({"code": 1, "msg": "admin用户只能修改密码，不能修改用户名"})
            return
            
        # 如果密码为空，则不修改密码
        success = UserRepository.update_user(user_id, username, password if password else None)
        if success:
            # 更新角色
            if role_ids_str:
                role_ids = [int(r.strip()) for r in role_ids_str.split(",") if r.strip().isdigit()]
                UserRepository.set_user_roles(user_id, role_ids)
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败，可能用户名已存在"})

    @tornado.web.authenticated
    def delete(self):
        # 删除用户（支持单个或批量）
        ids_str = self.get_argument("ids", "")
        if not ids_str:
            return self.write({"code": 1, "msg": "请选择要删除的用户"})
            
        user_ids = [int(id.strip()) for id in ids_str.split(",") if id.strip().isdigit()]
        
        # 过滤掉admin用户
        deletable_ids = [uid for uid in user_ids if UserRepository.is_deletable(uid)]
        if not deletable_ids:
            return self.write({"code": 1, "msg": "不能删除系统内置用户 admin"})
        
        if len(deletable_ids) == 1:
            UserRepository.delete_user(deletable_ids[0])
        else:
            UserRepository.batch_delete_users(deletable_ids)
            
        self.write({"code": 0, "msg": "删除成功"})

class UserRoleApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        user_id = int(self.get_argument("user_id"))
        role_ids = UserRepository.get_user_roles(user_id)
        self.write({"code": 0, "data": role_ids})
