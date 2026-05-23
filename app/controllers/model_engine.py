import json
import tornado.web
import tornado.gen
from tornado.iostream import StreamClosedError
from openai import OpenAI, AsyncOpenAI
import datetime
import asyncio
from app.controllers.base import BaseHandler
from app.models.ai_model import AIModelRepository

class ModelPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("model_list.html")

class ModelApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 6))
        total, models = AIModelRepository.get_models(page, limit)
        # 隐藏 API Key 敏感信息
        for m in models:
            if m.get("api_key") and len(m["api_key"]) > 8:
                m["api_key"] = m["api_key"][:4] + "****" + m["api_key"][-4:]
        self.write({
            "code": 0,
            "msg": "",
            "count": total,
            "data": models
        })

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        provider = self.get_argument("provider", "").strip()
        base_url = self.get_argument("base_url", "").strip()
        api_key = self.get_argument("api_key", "").strip()
        model_name = self.get_argument("model_name", "").strip()
        description = self.get_argument("description", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name or not base_url or not api_key or not model_name:
            return self.write({"code": 1, "msg": "名称、BaseURL、API Key、模型名不能为空"})
            
        success = AIModelRepository.create_model(name, provider, base_url, api_key, model_name, description, sort_order)
        if success:
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "模型名已存在"})

    @tornado.web.authenticated
    def put(self):
        model_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        provider = self.get_argument("provider", "").strip()
        base_url = self.get_argument("base_url", "").strip()
        api_key = self.get_argument("api_key", "").strip()
        model_name = self.get_argument("model_name", "").strip()
        description = self.get_argument("description", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name or not base_url or not api_key or not model_name:
            return self.write({"code": 1, "msg": "名称、BaseURL、API Key、模型名不能为空"})
            
        success = AIModelRepository.update_model(model_id, name, provider, base_url, api_key, model_name, description, sort_order)
        if success:
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败"})

    @tornado.web.authenticated
    def delete(self):
        model_id = int(self.get_argument("id"))
        success = AIModelRepository.delete_model(model_id)
        if success:
            self.write({"code": 0, "msg": "删除成功"})
        else:
            self.write({"code": 1, "msg": "系统内置模型不能删除"})

class ModelSystemHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id"))
        AIModelRepository.set_system_model(model_id)
        self.write({"code": 0, "msg": "已设为系统默认模型"})

class ModelToggleHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        model_id = int(self.get_argument("id"))
        new_status = AIModelRepository.toggle_enabled(model_id)
        self.write({"code": 0, "msg": "已" + ("启用" if new_status == 1 else "禁用"), "is_enabled": new_status})

class ModelTokenStatsHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        model_id = int(self.get_argument("model_id", 0))
        days = int(self.get_argument("days", 30))
        if model_id > 0:
            stats = AIModelRepository.get_token_stats(model_id, days)
        else:
            stats = AIModelRepository.get_all_token_stats(days)
        self.write({"code": 0, "data": stats})

class ModelChatTestHandler(BaseHandler):
    @tornado.web.authenticated
    @tornado.gen.coroutine
    def post(self):
        model_id = int(self.get_argument("model_id", 0))
        message = self.get_argument("message", "").strip()
        use_stream = self.get_argument("stream", "false").lower() == "true"
        
        if not message:
            self.set_status(400)
            self.write({"error": "消息不能为空"})
            return
        
        # 获取模型配置
        if model_id > 0:
            model_config = AIModelRepository.get_model_by_id(model_id)
        else:
            model_config = AIModelRepository.get_system_model()
            
        if not model_config:
            self.set_status(400)
            self.write({"error": "未找到可用的模型配置"})
            return
        
        if not model_config["is_enabled"]:
            self.set_status(400)
            self.write({"error": "该模型已禁用"})
            return
        
        try:
            client = OpenAI(
                api_key=model_config["api_key"],
                base_url=model_config["base_url"]
            )
            
            if use_stream:
                # 流式响应
                response = client.chat.completions.create(
                    model=model_config["model_name"],
                    messages=[{"role": "user", "content": message}],
                    stream=True
                )
                
                total_prompt_tokens = 0
                total_completion_tokens = 0
                
                self.set_header("Content-Type", "text/event-stream")
                self.set_header("Cache-Control", "no-cache")
                self.set_header("Connection", "keep-alive")
                self.set_header("X-Accel-Buffering", "no")
                
                full_content = ""
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:
                        content = chunk.choices[0].delta.content
                        full_content += content
                        data = json.dumps({"content": content}, ensure_ascii=False)
                        try:
                            self.write(f"data: {data}\n\n")
                            yield self.flush()
                        except StreamClosedError:
                            break
                    # 获取 token 统计
                    if hasattr(chunk, 'usage') and chunk.usage:
                        total_prompt_tokens = chunk.usage.prompt_tokens
                        total_completion_tokens = chunk.usage.completion_tokens
                
                # 记录 token
                if total_prompt_tokens > 0 or total_completion_tokens > 0:
                    AIModelRepository.record_tokens(model_config["id"], total_prompt_tokens, total_completion_tokens)
                
                # 发送结束标记
                try:
                    self.write(f"data: [DONE]\n\n")
                    yield self.flush()
                except StreamClosedError:
                    pass
            else:
                # 非流式响应
                response = client.chat.completions.create(
                    model=model_config["model_name"],
                    messages=[{"role": "user", "content": message}]
                )
                
                content = response.choices[0].message.content
                
                # 记录 token
                if response.usage:
                    AIModelRepository.record_tokens(
                        model_config["id"],
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens
                    )
                
                self.write({
                    "code": 0,
                    "content": content,
                    "tokens": {
                        "prompt": response.usage.prompt_tokens,
                        "completion": response.usage.completion_tokens,
                        "total": response.usage.total_tokens
                    }
                })
                
        except Exception as e:
            self.set_status(500)
            self.write({"error": str(e)})
