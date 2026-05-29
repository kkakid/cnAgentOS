import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.api_config import ApiConfigRepository


class ApiConfigPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("api_config_list.html")


class ApiConfigApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        total, configs = ApiConfigRepository.get_configs(page, limit)
        self.write({"code": 0, "msg": "", "count": total, "data": configs})

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        url = self.get_argument("url", "").strip()
        response_format = self.get_argument("response_format", "JSON").strip()
        request_method = self.get_argument("request_method", "GET").strip()
        request_example = self.get_argument("request_example", "").strip()
        qps_description = self.get_argument("qps_description", "").strip()
        remark = self.get_argument("remark", "").strip()
        response_example = self.get_argument("response_example", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))

        if not name or not url:
            return self.write({"code": 1, "msg": "名称和接口地址不能为空"})

        if response_example:
            try:
                json.loads(response_example)
            except Exception:
                response_example = ""

        success = ApiConfigRepository.create_config(
            name, url, response_format, request_method,
            request_example, qps_description, remark,
            response_example, sort_order
        )
        if success:
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "添加失败"})

    @tornado.web.authenticated
    def put(self):
        config_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        url = self.get_argument("url", "").strip()
        response_format = self.get_argument("response_format", "JSON").strip()
        request_method = self.get_argument("request_method", "GET").strip()
        request_example = self.get_argument("request_example", "").strip()
        qps_description = self.get_argument("qps_description", "").strip()
        remark = self.get_argument("remark", "").strip()
        response_example = self.get_argument("response_example", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))

        if not name or not url:
            return self.write({"code": 1, "msg": "名称和接口地址不能为空"})

        if response_example:
            try:
                json.loads(response_example)
            except Exception:
                response_example = ""

        success = ApiConfigRepository.update_config(
            config_id, name, url, response_format, request_method,
            request_example, qps_description, remark,
            response_example, sort_order
        )
        if success:
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败"})

    @tornado.web.authenticated
    def delete(self):
        config_id = int(self.get_argument("id"))
        ApiConfigRepository.delete_config(config_id)
        self.write({"code": 0, "msg": "删除成功"})


class ApiConfigToggleHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        config_id = int(self.get_argument("id"))
        new_status = ApiConfigRepository.toggle_enabled(config_id)
        self.write({"code": 0, "msg": "已" + ("启用" if new_status == 1 else "禁用"), "is_enabled": new_status})
