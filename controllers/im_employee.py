import json
import logging
import tornado.web
import tornado.gen
import httpx
from app.controllers.base import BaseHandler
from app.models.digital_employee import DigitalEmployeeRepository
from app.models.ai_model import AIModelRepository
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class ImEmployeeTriggerHandler(BaseHandler):
    """IM聊天中 @数字员工 触发处理"""

    def _get_user_id(self, username):
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
            return row["id"] if row else 0

    @tornado.web.authenticated
    async def post(self):
        """处理 @employee 触发"""
        try:
            alias = self.get_argument("alias", "").strip()
            message = self.get_argument("message", "").strip()
            conversation_id = self.get_argument("conversation_id", None)
            sender_id_str = self.get_argument("sender_id", None)

            if not alias:
                self.write({"code": 1, "msg": "缺少员工别名"})
                return
            if not message:
                self.write({"code": 1, "msg": "消息不能为空"})
                return

            # 查找数字员工
            emp = DigitalEmployeeRepository.get_employee_by_alias(alias)
            if not emp:
                self.write({"code": 1, "msg": f"未找到数字员工: @{alias}"})
                return

            emp_type = emp.get("emp_type", "AI")

            # 获取 sender_id
            if sender_id_str and sender_id_str.isdigit():
                sender_id = int(sender_id_str)
            else:
                username = self.current_user.decode("utf-8") if isinstance(self.current_user, bytes) else self.current_user
                sender_id = self._get_user_id(username)

            # 将用户消息写入数据库
            conv_id = None
            if conversation_id and conversation_id.isdigit():
                conv_id = int(conversation_id)
                with get_connection() as conn:
                    conn.execute(
                        """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content)
                           VALUES (?, ?, 'text', ?)""",
                        (conv_id, sender_id, message)
                    )

            if emp_type == "api":
                await self._handle_api_employee(emp, message, conv_id, sender_id)
            else:
                await self._handle_ai_employee(emp, message, conv_id, sender_id)

        except Exception as e:
            logger.error(f"Employee trigger error: {e}")
            self.write({"code": 1, "msg": f"调用失败: {str(e)}"})

    async def _handle_ai_employee(self, emp, message, conversation_id, sender_id):
        """处理 AI 类型的数字员工"""
        model_id = emp.get("model_id")
        if model_id:
            model_config = AIModelRepository.get_model_by_id(model_id)
        else:
            model_config = AIModelRepository.get_system_model()

        if not model_config:
            self.write({"code": 1, "msg": "未找到可用的AI模型"})
            return

        system_prompt = emp.get("prompt", "") or "你是一个有用的AI助手。"
        base_url = model_config["base_url"].rstrip("/")
        headers = {
            "Authorization": f"Bearer {model_config['api_key']}",
            "Content-Type": "application/json",
        }

        try:
            full_response = ""
            async with httpx.AsyncClient(timeout=120.0) as client:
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
                            data_str = line[6:]
                            if data_str == "[DONE]":
                                break
                            try:
                                chunk = json.loads(data_str)
                                delta = chunk.get("choices", [{}])[0].get("delta", {})
                                content = delta.get("content", "")
                                if content:
                                    full_response += content
                            except Exception:
                                continue
                    else:
                        try:
                            err_body = await resp.aread()
                            err_data = json.loads(err_body)
                            err_msg = err_data.get("error", {}).get("message", f"HTTP {resp.status_code}")
                        except Exception:
                            err_msg = f"HTTP {resp.status_code}"
                        self.write({"code": 1, "msg": f"AI模型错误: {err_msg}"})
                        return

            if not full_response:
                # 尝试非流式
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
                        else:
                            self.write({"code": 1, "msg": f"AI模型返回错误: HTTP {resp2.status_code}"})
                            return
                except Exception as e2:
                    self.write({"code": 1, "msg": f"非流式请求失败: {str(e2)}"})
                    return

            if not full_response:
                self.write({"code": 1, "msg": "AI模型返回空内容"})
                return

            # 将回复写入 im_messages（sender_id=0 表示系统）
            if conversation_id:
                with get_connection() as conn:
                    conn.execute(
                        """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content)
                           VALUES (?, 0, 'text', ?)""",
                        (conversation_id, full_response)
                    )
                    conn.execute(
                        "UPDATE im_conversations SET updated_at=datetime('now','localtime') WHERE id=?",
                        (conversation_id,)
                    )

            self.write({"code": 0, "reply": full_response, "msg_type": "text", "extra_data": {}})

        except Exception as e:
            logger.error(f"AI employee error: {e}")
            self.write({"code": 1, "msg": f"AI调用出错: {str(e)}"})

    async def _handle_api_employee(self, emp, message, conversation_id, sender_id):
        """处理 API 类型的数字员工"""
        api_url = emp.get("api_url", "")
        api_method = emp.get("api_method", "GET").upper()

        if not api_url:
            self.write({"code": 1, "msg": "未配置API接口地址"})
            return

        # 提取参数文本
        alias = emp.get("alias", "")
        param_text = message
        if alias and param_text.startswith("@" + alias):
            param_text = param_text[len(alias) + 1:].strip()

        if emp.get("alias") == "天气" and param_text:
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
                        data = resp.json()
                    except Exception:
                        data = {"raw": resp.text}

                    formatted = self._format_api_result(emp["alias"], data)
                    msg_type = "weather_card" if emp.get("alias") == "天气" else "text"

                    # 提取天气类型用于前端特效
                    extra = {}
                    if emp.get("alias") == "天气":
                        extra = {"weather": self._detect_weather_type(data), "data": data}

                    # 将回复写入 im_messages
                    if conversation_id:
                        with get_connection() as conn:
                            conn.execute(
                                """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content)
                                   VALUES (?, 0, ?, ?)""",
                                (conversation_id, msg_type, formatted)
                            )
                            conn.execute(
                                "UPDATE im_conversations SET updated_at=datetime('now','localtime') WHERE id=?",
                                (conversation_id,)
                            )

                    self.write({
                        "code": 0,
                        "reply": formatted,
                        "msg_type": msg_type,
                        "extra_data": extra,
                    })
                else:
                    err_text = f"API调用失败: HTTP {resp.status_code}"
                    if conversation_id:
                        with get_connection() as conn:
                            conn.execute(
                                """INSERT INTO im_messages (conversation_id, sender_id, msg_type, content)
                                   VALUES (?, 0, 'text', ?)""",
                                (conversation_id, err_text)
                            )
                    self.write({"code": 1, "msg": err_text})
        except httpx.TimeoutException:
            self.write({"code": 1, "msg": "API调用超时"})
        except Exception as e:
            logger.error(f"API employee error: {e}")
            self.write({"code": 1, "msg": f"API调用出错: {str(e)}"})

    def _format_api_result(self, alias, data):
        """格式化API返回结果"""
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
        """格式化天气卡片HTML"""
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
        """格式化音乐卡片HTML"""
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
            html += f'<a href="{music_url}" target="_blank" style="color:#1565c0;font-size:13px;text-decoration:none;">Click to play</a>'
        html += '</div></div>'
        return html

    def _detect_weather_type(self, data):
        """从天气API返回数据中提取天气类型"""
        try:
            inner = data.get("data", data)
            if isinstance(inner, dict):
                w = inner.get("weather", inner.get("wea", ""))
            else:
                w = str(inner)
            wl = w.lower()
            if any(k in wl for k in ["雨"]): return "rain"
            if any(k in wl for k in ["雪"]): return "snow"
            if any(k in wl for k in ["晴", "sun", "clear"]): return "sunny"
            if any(k in wl for k in ["云", "阴", "cloud", "overcast"]): return "cloudy"
            if any(k in wl for k in ["雾"]): return "fog"
            if any(k in wl for k in ["雷"]): return "thunder"
            return "cloudy"
        except Exception:
            return "cloudy"

    def _extract_city(self, text):
        """从文本中提取城市名"""
        if not text:
            return ""
        import re
        text = re.sub(
            r'[天气][气预][预报]?|怎么样|如何|查询|查一下|今天|明天|后天|热不热|冷不冷|下雨|吗|呢|吧|的|了|在|是',
            '', text
        )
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
