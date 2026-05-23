import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.function import FunctionRepository

class FunctionPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("function_list.html")

class FunctionApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        # 获取所有功能，返回用于 layui treeTable 或是直接树形数据
        functions = FunctionRepository.get_all_functions()
        self.write({
            "code": 0,
            "msg": "",
            "count": len(functions),
            "data": functions
        })

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        parent_id = int(self.get_argument("parent_id", 0))
        url = self.get_argument("url", "").strip()
        icon = self.get_argument("icon", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name:
            return self.write({"code": 1, "msg": "菜单名称不能为空"})
            
        FunctionRepository.create_function(name, parent_id, url, icon, sort_order)
        self.write({"code": 0, "msg": "添加成功"})

    @tornado.web.authenticated
    def put(self):
        func_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        parent_id = int(self.get_argument("parent_id", 0))
        url = self.get_argument("url", "").strip()
        icon = self.get_argument("icon", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name:
            return self.write({"code": 1, "msg": "菜单名称不能为空"})
            
        FunctionRepository.update_function(func_id, name, parent_id, url, icon, sort_order)
        self.write({"code": 0, "msg": "修改成功"})

    @tornado.web.authenticated
    def delete(self):
        func_id = int(self.get_argument("id"))
        FunctionRepository.delete_function(func_id)
        self.write({"code": 0, "msg": "删除成功"})
