import json
import logging
import tornado.web
import httpx
from app.controllers.base import BaseHandler
from app.models.digital_employee import DigitalEmployeeRepository
from app.models.ai_model import AIModelRepository

logger = logging.getLogger(__name__)


class DigitalEmployeePageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("digital_employee_list.html")


class DigitalEmployeeApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        total, employees = DigitalEmployeeRepository.get_employees(page, limit)
        self.write({"code": 0, "msg": "", "count": total, "data": employees})

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        alias = self.get_argument("alias", "").strip()
        emp_type = self.get_argument("emp_type", "AI").strip()
        description = self.get_argument("description", "").strip()
        model_id = self.get_argument("model_id", None)
        prompt = self.get_argument("prompt", "").strip()
        api_config_id = self.get_argument("api_config_id", None)
        sort_order = int(self.get_argument("sort_order", 0))

        if not name or not alias:
            return self.write({"code": 1, "msg": "名称和别名不能为空"})

        model_id = int(model_id) if model_id and model_id.isdigit() else None
        api_config_id = int(api_config_id) if api_config_id and api_config_id.isdigit() else None

        if emp_type == 'AI' and not model_id:
            return self.write({"code": 1, "msg": "AI类型必须选择关联模型"})
        if emp_type == 'api' and not api_config_id:
            return self.write({"code": 1, "msg": "普通类型必须选择关联API接口"})

        success = DigitalEmployeeRepository.create_employee(
            name, alias, emp_type, description, model_id, prompt, api_config_id, sort_order
        )
        self.write({"code": 0, "msg": "添加成功"} if success else {"code": 1, "msg": "添加失败，别名可能重复"})

    @tornado.web.authenticated
    def put(self):
        employee_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        alias = self.get_argument("alias", "").strip()
        emp_type = self.get_argument("emp_type", "AI").strip()
        description = self.get_argument("description", "").strip()
        model_id = self.get_argument("model_id", None)
        prompt = self.get_argument("prompt", "").strip()
        api_config_id = self.get_argument("api_config_id", None)
        sort_order = int(self.get_argument("sort_order", 0))

        if not name or not alias:
            return self.write({"code": 1, "msg": "名称和别名不能为空"})

        model_id = int(model_id) if model_id and model_id.isdigit() else None
        api_config_id = int(api_config_id) if api_config_id and api_config_id.isdigit() else None

        if emp_type == 'AI' and not model_id:
            return self.write({"code": 1, "msg": "AI类型必须选择关联模型"})
        if emp_type == 'api' and not api_config_id:
            return self.write({"code": 1, "msg": "普通类型必须选择关联API接口"})

        success = DigitalEmployeeRepository.update_employee(
            employee_id, name, alias, emp_type, description,
            model_id, prompt, api_config_id, sort_order
        )
        self.write({"code": 0, "msg": "修改成功"} if success else {"code": 1, "msg": "修改失败，别名可能重复"})

    @tornado.web.authenticated
    def delete(self):
        employee_id = int(self.get_argument("id"))
        DigitalEmployeeRepository.delete_employee(employee_id)
        self.write({"code": 0, "msg": "删除成功"})


class DigitalEmployeeToggleHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        employee_id = int(self.get_argument("id"))
        new_status = DigitalEmployeeRepository.toggle_enabled(employee_id)
        self.write({"code": 0, "msg": "已" + ("启用" if new_status == 1 else "禁用"), "is_enabled": new_status})


class EmployeeChatPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("digital_employee_chat.html")


class EmployeeChatApiHandler(BaseHandler):
    @tornado.web.authenticated
    async def post(self):
        message = self.get_argument("message", "").strip()
        alias = self.get_argument("alias", "").strip()
        stream = self.get_argument("stream", "true").lower() == "true"

        if not message:
            self.set_status(400)
            self.write({"code": 1, "msg": "消息不能为空"})
            return

        if alias:
            employee = DigitalEmployeeRepository.get_employee_by_alias(alias)
        else:
            employee = DigitalEmployeeRepository.get_employee_by_alias("川小农")

        if not employee:
            self.set_status(404)
            self.write({"code": 1, "msg": f"未找到数字员工: @{alias}"})
            return

        emp_type = employee.get("emp_type", "AI")

        if emp_type == "api":
            await self._handle_api_call(employee, message)
        else:
            await self._handle_ai_chat(employee, message, stream)

    async def _handle_ai_chat(self, employee, message, stream):
        model_id = employee.get("model_id")
        if not model_id:
            model_config = AIModelRepository.get_system_model()
        else:
            model_config = AIModelRepository.get_model_by_id(model_id)

        if not model_config:
            self.set_status(500)
            self.write({"code": 1, "msg": "未找到可用的AI模型"})
            return

        system_prompt = employee.get("prompt", "") or "你是一个有用的AI助手。"

        base_url = model_config["base_url"].rstrip("/")
        url = f"{base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {model_config['api_key']}",
        }
        body = {
            "model": model_config["model_name"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            "stream": stream,
        }

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                if stream:
                    await self._stream_response(client, url, headers, body, model_config)
                else:
                    await self._plain_response(client, url, headers, body, model_config)
        except httpx.TimeoutException:
            self.set_status(504)
            self.write({"code": 1, "msg": "AI模型响应超时"})
        except Exception as e:
            logger.error(f"AI chat error: {e}")
            self.set_status(500)
            self.write({"code": 1, "msg": f"对话出错: {str(e)}"})

    async def _stream_response(self, client, url, headers, body, model_config):
        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        full_content = ""
        try:
            async with client.stream("POST", url, json=body, headers=headers) as resp:
                if resp.status_code != 200:
                    error_text = await resp.aread()
                    self.write(f"data: {{\"error\": \"模型返回错误: {resp.status_code}\"}}\n\n")
                    await self.flush()
                    return

                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                full_content += content
                                self.write(f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n")
                                await self.flush()
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue

            self.write("data: [DONE]\n\n")
            await self.flush()

            self._record_tokens(model_config, full_content)
        except tornado.iostream.StreamClosedError:
            pass

    async def _plain_response(self, client, url, headers, body, model_config):
        resp = await client.post(url, json=body, headers=headers)

        if resp.status_code != 200:
            try:
                error_data = resp.json()
                error_msg = error_data.get("error", {}).get("message", f"HTTP {resp.status_code}")
            except Exception:
                error_msg = f"模型API返回错误: HTTP {resp.status_code}"
            self.set_status(500)
            self.write({"code": 1, "msg": error_msg})
            return

        result = resp.json()
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = result.get("usage", {})

        if model_config.get("id"):
            AIModelRepository.record_tokens(
                model_config["id"],
                usage.get("prompt_tokens", 0),
                usage.get("completion_tokens", 0),
                usage.get("total_tokens", 0),
            )

        self.write({"code": 0, "content": content})

    def _record_tokens(self, model_config, full_content):
        try:
            if model_config.get("id") and full_content:
                prompt_tokens = 0
                completion_tokens = 0
                total_tokens = 0
                try:
                    import tiktoken
                    enc = tiktoken.get_encoding("cl100k_base")
                    completion_tokens = len(enc.encode(full_content))
                    total_tokens = completion_tokens
                except ImportError:
                    completion_tokens = len(full_content) // 2
                    total_tokens = completion_tokens
                AIModelRepository.record_tokens(model_config["id"], prompt_tokens, completion_tokens, total_tokens)
        except Exception:
            pass

    async def _handle_api_call(self, employee, message):
        api_url = employee.get("api_url", "")
        api_method = employee.get("api_method", "GET").upper()

        if not api_url:
            self.set_status(500)
            self.write({"code": 1, "msg": "未配置API接口地址"})
            return

        alias = employee.get("alias", "")
        param_text = message
        if alias and param_text.startswith("@" + alias):
            param_text = param_text[len(alias) + 1:].strip()

        if employee.get("alias") == "天气" and param_text:
            city = self._extract_city(param_text)
            if city:
                from urllib.parse import urlencode
                api_url = api_url + "?" + urlencode({"city": city})

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                if api_method == "GET":
                    resp = await client.get(api_url)
                else:
                    resp = await client.post(api_url)

                if resp.status_code == 200:
                    try:
                        result = resp.json()
                    except Exception:
                        result = {"raw": resp.text}
                    resp_data = {"code": 0, "data": result, "employee": employee.get("name")}
                    if employee.get("alias") == "天气":
                        try:
                            inner = result.get("data", result)
                            w = inner.get("weather", "") if isinstance(inner, dict) else ""
                            wl = w.lower()
                            if any(k in wl for k in ["雨"]): resp_data["weather_type"] = "rain"
                            elif any(k in wl for k in ["雪"]): resp_data["weather_type"] = "snow"
                            elif any(k in wl for k in ["晴","sun","clear"]): resp_data["weather_type"] = "sunny"
                            elif any(k in wl for k in ["云","阴","cloud","overcast"]): resp_data["weather_type"] = "cloudy"
                            elif any(k in wl for k in ["雾"]): resp_data["weather_type"] = "fog"
                            elif any(k in wl for k in ["雷"]): resp_data["weather_type"] = "thunder"
                        except Exception: pass
                    self.write(resp_data)
                else:
                    self.set_status(500)
                    self.write({"code": 1, "msg": f"API调用失败: HTTP {resp.status_code}"})
        except httpx.TimeoutException:
            self.set_status(504)
            self.write({"code": 1, "msg": "API调用超时"})
        except Exception as e:
            logger.error(f"API call error: {e}")
            self.set_status(500)
            self.write({"code": 1, "msg": f"API调用出错: {str(e)}"})

    def _extract_city(self, text):
        if not text:
            return ""
        import re
        text = re.sub(r'[天气][气预][预报]?|怎么样|如何|查询|查一下|今天|明天|后天|热不热|冷不冷|下雨|吗|呢|吧|的|了|在|是', '', text)
        text = text.strip()
        common_cities = [
            "北京", "上海", "广州", "深圳", "成都", "重庆", "杭州", "武汉", "西安", "南京",
            "天津", "苏州", "长沙", "郑州", "东莞", "青岛", "沈阳", "宁波", "昆明", "大连",
            "厦门", "合肥", "佛山", "福州", "哈尔滨", "济南", "温州", "长春", "石家庄", "常州",
            "泉州", "南宁", "贵阳", "南昌", "太原", "烟台", "嘉兴", "南通", "金华", "珠海",
            "惠州", "徐州", "海口", "乌鲁木齐", "兰州", "呼和浩特", "银川", "西宁", "拉萨",
            "雅安", "绵阳", "德阳", "宜宾", "南充", "泸州", "达州", "乐山", "自贡", "眉山",
            "内江", "遂宁", "广安", "巴中", "广元", "资阳", "攀枝花", "阿坝", "甘孜", "凉山",
        ]
        for city in sorted(common_cities, key=len, reverse=True):
            if city in text:
                return city
        if len(text) >= 2 and len(text) <= 6:
            return text
        return text[:6] if len(text) >= 2 else ""
