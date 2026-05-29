import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.role import RoleRepository

class RolePageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("role_list.html")

class RoleApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        
        total, roles = RoleRepository.get_roles(page, limit)
        self.write({
            "code": 0,
            "msg": "",
            "count": total,
            "data": roles
        })

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        description = self.get_argument("description", "").strip()
        
        if not name:
            return self.write({"code": 1, "msg": "角色名称不能为空"})
            
        success = RoleRepository.create_role(name, description)
        if success:
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "角色名已存在"})

    @tornado.web.authenticated
    def put(self):
        role_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        description = self.get_argument("description", "").strip()
        
        if not name:
            return self.write({"code": 1, "msg": "角色名称不能为空"})
            
        success = RoleRepository.update_role(role_id, name, description)
        if success:
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败（不能修改系统内置角色或名称重复）"})

    @tornado.web.authenticated
    def delete(self):
        role_id = int(self.get_argument("id"))
        success = RoleRepository.delete_role(role_id)
        if success:
            self.write({"code": 0, "msg": "删除成功"})
        else:
            self.write({"code": 1, "msg": "不能删除系统内置角色"})

class RoleFunctionApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        role_id = int(self.get_argument("role_id"))
        func_ids = RoleRepository.get_role_functions(role_id)
        self.write({"code": 0, "data": func_ids})
        
    @tornado.web.authenticated
    def post(self):
        role_id = int(self.get_argument("role_id"))
        function_ids_str = self.get_argument("function_ids", "")
        if not function_ids_str:
            function_ids = []
        else:
            function_ids = [int(id.strip()) for id in function_ids_str.split(",") if id.strip().isdigit()]
            
        success = RoleRepository.update_role_functions(role_id, function_ids)
        if success:
            self.write({"code": 0, "msg": "权限分配成功"})
        else:
            self.write({"code": 1, "msg": "系统内置角色无需分配权限"})
