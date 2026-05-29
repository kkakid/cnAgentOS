import json
import logging
import re
import tornado.web
import tornado.gen
import httpx
from app.controllers.base import BaseHandler
from app.models.ai_model import AIModelRepository
from app.models.conversation import ConversationRepository
from app.models.digital_employee import DigitalEmployeeRepository
from app.models.db import get_connection

logger = logging.getLogger(__name__)

DB_SCHEMA = """
SQLite数据库包含以下表：
- collected_data: id, source_id, title, content, summary, url, author, source, publish_date, collected_at, deep_status(0未采集/1采集中/2已完成/3失败), extra_info
- collected_data_detail: id, data_id, full_content(全文), keywords(关键词), summary_ai(AI摘要), entities_json(实体), images_json(图片), source_url, crawl_status

当用户询问数据相关问题时，请生成SQL查询（仅SELECT）并用```sql ... ```包裹。
查询结果将自动执行并反馈给你，你再基于结果用自然语言回复用户。
"""


class ChatAssistantPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
        is_admin = False
        with get_connection() as conn:
            row = conn.execute(
                """SELECT r.is_system FROM roles r
                   INNER JOIN user_roles ur ON r.id = ur.role_id
                   INNER JOIN users u ON u.id = ur.user_id
                   WHERE u.username = ? LIMIT 1""",
                (username,)
            ).fetchone()
            if row and row["is_system"] == 1:
                is_admin = True
        self.render("chat_assistant.html", is_admin=is_admin, username=username)


class ChatAssistantApiHandler(BaseHandler):
    @tornado.web.authenticated
    async def post(self):
        message = self.get_argument("message", "").strip()
        conversation_id = self.get_argument("conversation_id", None)
        model_id = self.get_argument("model_id", None)
        username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user

        if not message:
            self.set_status(400)
            self.write({"code": 1, "msg": "消息不能为空"})
            return

        model_id = int(model_id) if model_id and str(model_id).isdigit() else None

        alias_match = re.match(r'^@(\S+)', message)
        if alias_match:
            alias = alias_match.group(1)
            emp = DigitalEmployeeRepository.get_employee_by_alias(alias)
            if emp:
                await self._handle_employee(emp, message, conversation_id, username)
                return

        if model_id:
            model_config = AIModelRepository.get_model_by_id(model_id)
        else:
            model_config = AIModelRepository.get_system_model()
        if not model_config:
            self.set_status(500)
            self.write({"code": 1, "msg": "未找到可用的AI模型"})
            return

        if not conversation_id or not str(conversation_id).isdigit():
            user = self._get_user_id(username)
            conv_id = ConversationRepository.create_conversation(
                user, message[:30] if message else "新对话", model_id
            )
        else:
            conv_id = int(conversation_id)

        ConversationRepository.add_message(conv_id, "user", message)

        system_prompt = (
            "你是一个智能AI助手，具备以下能力：\n"
            "1. 普通对话：回答各类问题，提供建议和分析\n"
            "2. 数据查询：访问数据库回答数据相关问题\n"
            "3. 内容分析：对文章、数据进行深度解读\n\n"
            + DB_SCHEMA +
            "\n请用中文回复，使用Markdown格式让回复更清晰。"
            "如果不需要查数据库就直接回答。"
        )

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        client_ok = True

        async def send_event(data):
            nonlocal client_ok
            if not client_ok:
                return
            try:
                self.write(f"data: {json.dumps(data, ensure_ascii=False)}\n\n")
                await self.flush()
            except tornado.iostream.StreamClosedError:
                client_ok = False

        await send_event({"type": "connected", "conv_id": conv_id})

        try:
            full_response = ""
            base_url = model_config["base_url"].rstrip("/")
            headers = {
                "Authorization": f"Bearer {model_config['api_key']}",
                "Content-Type": "application/json",
            }
            body = {
                "model": model_config["model_name"],
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                "stream": True,
                "temperature": 0.7,
                "max_tokens": 2048,
            }

            streamed_ok = False
            async with httpx.AsyncClient(timeout=120.0) as client:
                try:
                    async with client.stream("POST", f"{base_url}/chat/completions",
                                             json=body, headers=headers) as resp:
                        if resp.status_code == 200:
                            async for line in resp.aiter_lines():
                                if not client_ok:
                                    break
                                if not line or not line.startswith("data: "):
                                    continue
                                data_str = line[6:]
                                if data_str == "[DONE]":
                                    break
                                try:
                                    chunk = json.loads(data_str)
                                    delta = chunk.get("choices", [{}])[0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        full_response += content
                                        streamed_ok = True
                                        await send_event({"type": "chunk", "content": content})
                                except Exception:
                                    continue
                        else:
                            try:
                                err_body = await resp.aread()
                                err_data = json.loads(err_body)
                                err_msg = err_data.get("error", {}).get("message", f"HTTP {resp.status_code}")
                            except Exception:
                                err_msg = f"HTTP {resp.status_code}"
                            await send_event({"type": "error",
                                "message": f"模型API错误: {err_msg}\n\n请检查模型引擎中的API Key余额是否充足。"})
                            return
                except httpx.TimeoutException:
                    pass

            if not client_ok:
                return

            if not streamed_ok:
                await send_event({"type": "status", "message": "流式请求未返回数据，尝试普通请求..."})
                try:
                    async with httpx.AsyncClient(timeout=120.0) as client2:
                        nbody = dict(body)
                        nbody["stream"] = False
                        resp2 = await client2.post(f"{base_url}/chat/completions", json=nbody, headers=headers)
                        if resp2.status_code == 200:
                            result = resp2.json()
                            full_response = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                            if full_response:
                                await send_event({"type": "chunk", "content": full_response})
                            else:
                                await send_event({"type": "error",
                                    "message": "模型返回了空内容。请检查API Key余额或模型配置。"})
                                return
                        else:
                            try:
                                err_body = resp2.json()
                                err_msg = err_body.get("error", {}).get("message", f"HTTP {resp2.status_code}")
                            except Exception:
                                err_msg = f"HTTP {resp2.status_code}"
                            await send_event({"type": "error",
                                "message": f"模型API错误: {err_msg}\n\n请检查模型引擎中的配置。"})
                            return
                except httpx.TimeoutException:
                    await send_event({"type": "error", "message": "模型请求超时，请稍后重试。"})
                    return
                except Exception as e2:
                    await send_event({"type": "error", "message": f"模型请求异常: {str(e2)}"})
                    return

            sql_pattern = r'```sql\s*\n(.*?)\n\s*```'
            sql_matches = re.findall(sql_pattern, full_response, re.DOTALL)
            if sql_matches:
                db_results = []
                for sql in sql_matches:
                    sql = sql.strip()
                    if sql.upper().startswith("SELECT"):
                        try:
                            result = await self._execute_sql(sql)
                            db_results.append({"sql": sql, "result": result})
                        except Exception as e:
                            db_results.append({"sql": sql, "error": str(e)})

                if db_results:
                    await send_event({"type": "status", "message": "正在分析数据库查询结果..."})
                    result_text = json.dumps(db_results, ensure_ascii=False, indent=2)
                    followup_body = {
                        "model": model_config["model_name"],
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": message},
                            {"role": "assistant", "content": full_response},
                            {"role": "user",
                             "content": f"数据库查询结果如下，请用自然语言总结回复用户：\n{result_text}"},
                        ],
                        "stream": True,
                        "temperature": 0.7,
                        "max_tokens": 1024,
                    }
                    summary = ""
                    try:
                        async with httpx.AsyncClient(timeout=120.0) as client3:
                            async with client3.stream(
                                "POST", f"{base_url}/chat/completions",
                                json=followup_body, headers=headers
                            ) as resp3:
                                if resp3.status_code == 200:
                                    async for line in resp3.aiter_lines():
                                        if not line or not line.startswith("data: "):
                                            continue
                                        ds = line[6:]
                                        if ds == "[DONE]":
                                            break
                                        try:
                                            c2 = json.loads(ds)
                                            d2 = c2.get("choices", [{}])[0].get("delta", {})
                                            ct = d2.get("content", "")
                                            if ct:
                                                summary += ct
                                                await send_event({"type": "chunk", "content": ct})
                                        except Exception:
                                            continue
                    except Exception:
                        pass
                    if summary:
                        full_response += "\n\n" + summary

            await send_event({"type": "done", "conv_id": conv_id})
            ConversationRepository.add_message(conv_id, "assistant", full_response)

        except Exception as e:
            logger.error(f"Chat error: {e}")
            await send_event({"type": "error", "message": f"对话出错: {str(e)}"})

    async def _handle_employee(self, emp, message, conv_id, username):
        emp_type = emp.get("emp_type", "AI")
        if not conv_id or not str(conv_id).isdigit():
            user = self._get_user_id(username)
            conv_id = ConversationRepository.create_conversation(
                user, f"@{emp['alias']}: {message[:20]}", None
            )
        conv_id = int(conv_id) if conv_id else conv_id
        ConversationRepository.add_message(conv_id, "user", message)

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        client_ok = True

        async def send_event(data):
            nonlocal client_ok
            if not client_ok:
                return
            try:
                self.write(f"data: {json.dumps(data, ensure_ascii=False)}\n\n")
                await self.flush()
            except tornado.iostream.StreamClosedError:
                client_ok = False

        await send_event({"type": "connected", "conv_id": conv_id})
        await send_event({"type": "status", "message": f"正在调用: @{emp['alias']} ({emp['name']})"})

        full_response = ""

        if emp_type == "api":
            try:
                api_url = emp.get("api_url", "")
                emp_alias = emp.get("alias", "")
                param_text = message
                if emp_alias and param_text.startswith("@" + emp_alias):
                    param_text = param_text[len(emp_alias) + 1:].strip()
                if emp_alias == "天气" and param_text:
                    city = self._extract_city(param_text)
                    if city:
                        from urllib.parse import urlencode
                        api_url = api_url + "?" + urlencode({"city": city})

                async with httpx.AsyncClient(timeout=30.0) as client:
                    if emp.get("api_method", "GET").upper() == "GET":
                        resp = await client.get(api_url)
                    else:
                        resp = await client.post(api_url)
                    if resp.status_code == 200:
                        data = resp.json()
                        formatted = self._format_api_result(emp["alias"], data)
                        full_response = formatted
                        await send_event({"type": "chunk", "content": formatted})
                    else:
                        full_response = f"API调用失败: HTTP {resp.status_code}"
                        await send_event({"type": "chunk", "content": full_response})
            except Exception as e:
                full_response = f"调用出错: {str(e)}"
                await send_event({"type": "chunk", "content": full_response})

            await send_event({"type": "done", "conv_id": conv_id})
            ConversationRepository.add_message(conv_id, "assistant", full_response)
        else:
            model_id = emp.get("model_id")
            model_config = AIModelRepository.get_model_by_id(model_id) if model_id else AIModelRepository.get_system_model()
            if not model_config:
                await send_event({"type": "error", "message": "未找到可用的AI模型"})
                return

            system_prompt = emp.get("prompt", "") or "你是一个有用的AI助手。"
            base_url = model_config["base_url"].rstrip("/")
            headers = {
                "Authorization": f"Bearer {model_config['api_key']}",
                "Content-Type": "application/json",
            }

            try:
                streamed = False
                async with httpx.AsyncClient(timeout=120.0) as client:
                    try:
                        async with client.stream(
                            "POST", f"{base_url}/chat/completions",
                            json={
                                "model": model_config["model_name"],
                                "messages": [
                                    {"role": "system", "content": system_prompt},
                                    {"role": "user", "content": message},
                                ],
                                "stream": True,
                                "temperature": 0.7,
                                "max_tokens": 2048,
                            },
                            headers=headers,
                        ) as resp:
                            if resp.status_code == 200:
                                async for line in resp.aiter_lines():
                                    if not line or not line.startswith("data: "):
                                        continue
                                    ds = line[6:]
                                    if ds == "[DONE]":
                                        break
                                    try:
                                        c = json.loads(ds)
                                        ct = c.get("choices", [{}])[0].get("delta", {}).get("content", "")
                                        if ct:
                                            full_response += ct
                                            streamed = True
                                            await send_event({"type": "chunk", "content": ct})
                                    except Exception:
                                        continue
                            else:
                                try:
                                    eb = await resp.aread()
                                    ed = json.loads(eb)
                                    em = ed.get("error", {}).get("message", f"HTTP {resp.status_code}")
                                except Exception:
                                    em = f"HTTP {resp.status_code}"
                                await send_event({"type": "error", "message": f"模型错误: {em}"})
                                return
                    except httpx.TimeoutException:
                        pass

                if not streamed and not full_response:
                    await send_event({"type": "status", "message": "尝试非流式请求..."})
                    try:
                        async with httpx.AsyncClient(timeout=120.0) as client2:
                            resp2 = await client2.post(
                                f"{base_url}/chat/completions",
                                json={
                                    "model": model_config["model_name"],
                                    "messages": [
                                        {"role": "system", "content": system_prompt},
                                        {"role": "user", "content": message},
                                    ],
                                    "stream": False,
                                    "temperature": 0.7,
                                    "max_tokens": 2048,
                                },
                                headers=headers,
                            )
                            if resp2.status_code == 200:
                                result = resp2.json()
                                full_response = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                                if full_response:
                                    await send_event({"type": "chunk", "content": full_response})
                                else:
                                    await send_event({"type": "error", "message": "模型返回空内容，请检查API Key余额"})
                                    return
                            else:
                                await send_event({"type": "error", "message": f"模型错误: HTTP {resp2.status_code}"})
                                return
                    except Exception as e2:
                        await send_event({"type": "error", "message": f"请求异常: {str(e2)}"})
                        return

                await send_event({"type": "done", "conv_id": conv_id})
                ConversationRepository.add_message(conv_id, "assistant", full_response)
            except Exception as e:
                await send_event({"type": "error", "message": str(e)})

    def _format_api_result(self, alias, data):
        code = data.get("code", -1)
        inner = data.get("data", data)

        if alias == "天气":
            return self._format_weather(inner)
        elif alias == "音乐":
            return self._format_music(inner)
        else:
            if isinstance(inner, dict):
                return json.dumps(data, ensure_ascii=False, indent=2)
            return str(data)

    def _format_weather(self, data):
        if not isinstance(data, dict):
            return json.dumps(data, ensure_ascii=False, indent=2)
        city = data.get("city", "未知")
        temp = data.get("temp", "--")
        tempn = data.get("tempn", "--")
        weather = data.get("weather", "--")
        wind = data.get("wind", "--")
        wind_speed = data.get("windSpeed", "--")
        current = data.get("current", {})
        humidity = current.get("humidity", "--")
        air = current.get("air", "--")
        ctime = current.get("time", "")
        living = data.get("living", [])

        html = (
            '<div style="background:linear-gradient(135deg,#e3f2fd,#bbdefb);border-radius:16px;padding:20px;margin:8px 0;font-family:sans-serif;">'
            f'<h2 style="margin:0 0 4px;font-size:24px;">{city}</h2>'
            f'<p style="margin:0;font-size:32px;font-weight:700;color:#1565c0;">{temp}°C'
            f'<span style="font-size:14px;color:#666;"> / {tempn}°C</span></p>'
            f'<p style="margin:4px 0;font-size:15px;">{weather} | {wind} {wind_speed}</p>'
            f'<p style="margin:2px 0;font-size:12px;color:#666;">湿度 {humidity} | 空气质量 {air} | {ctime}</p>'
        )
        if living:
            html += '<div style="margin-top:12px;border-top:1px solid rgba(0,0,0,0.1);padding-top:8px;"><b>生活指数</b><div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:4px;">'
            for item in living[:8]:
                html += (
                    f'<span style="background:rgba(255,255,255,0.7);padding:4px 10px;border-radius:20px;font-size:11px;">'
                    f'{item.get("name","")}: {item.get("index","")}</span>'
                )
            html += '</div></div>'
        html += '</div>'
        return html

    def _format_music(self, data):
        if not isinstance(data, dict):
            return json.dumps(data, ensure_ascii=False, indent=2)
        song = data.get("song", "未知")
        singer = data.get("singer", "未知")
        cover = data.get("cover", "")
        music_url = data.get("Music", "")
        html = (
            '<div style="background:linear-gradient(135deg,#fce4ec,#f3e5f5);border-radius:16px;padding:20px;margin:8px 0;display:flex;gap:16px;align-items:center;">'
        )
        if cover:
            html += f'<img src="{cover}" style="width:80px;height:80px;border-radius:12px;object-fit:cover;box-shadow:0 4px 12px rgba(0,0,0,0.15);">'
        html += '<div>'
        html += f'<h3 style="margin:0;font-size:18px;">{song}</h3>'
        html += f'<p style="margin:4px 0;color:#666;">歌手: {singer}</p>'
        if music_url:
            html += f'<a href="{music_url}" target="_blank" style="color:#1565c0;font-size:13px;text-decoration:none;">▶ 点击播放</a>'
        html += '</div></div>'
        return html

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

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    async def _execute_sql(self, sql):
        def _run():
            with get_connection() as conn:
                rows = conn.execute(sql).fetchall()
                return [dict(r) for r in rows[:50]]
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _run)


class ConversationApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
        user = self._get_user_id(username)
        conversations = ConversationRepository.get_user_conversations(user)
        self.write({"code": 0, "data": conversations})

    @tornado.web.authenticated
    def delete(self):
        conv_id = int(self.get_argument("id"))
        ConversationRepository.delete_conversation(conv_id)
        self.write({"code": 0, "msg": "删除成功"})

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0


class MessageApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        conv_id = int(self.get_argument("conversation_id"))
        messages = ConversationRepository.get_messages(conv_id)
        self.write({"code": 0, "data": messages})
