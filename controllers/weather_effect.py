"""天气特效联动 — API 代理 + 页面渲染"""
import json, logging, httpx
import tornado.web
from app.controllers.base import BaseHandler

logger = logging.getLogger(__name__)

# 已有天气 API 配置
WEATHER_API_URL = "https://api.52vmy.cn/api/query/tian"
DEFAULT_CITY = "成都"


class WeatherEffectPageHandler(BaseHandler):
    """天气特效页面"""
    @tornado.web.authenticated
    def get(self):
        self.render("weather_effect.html")


class WeatherApiHandler(BaseHandler):
    """获取当前天气类型，代理已有天气接口"""
    @tornado.web.authenticated
    async def get(self):
        city = self.get_argument("city", DEFAULT_CITY)
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(f"{WEATHER_API_URL}?city={city}")
                if resp.status_code == 200:
                    data = resp.json()
                    weather_info = self._parse_weather(data)
                    self.write({"code": 0, "data": weather_info})
                else:
                    self.write({"code": 1, "msg": f"天气API失败: HTTP {resp.status_code}"})
        except Exception as e:
            logger.error(f"天气查询异常: {e}")
            self.write({"code": 1, "msg": str(e)})

    def _parse_weather(self, data):
        """从 API 返回数据中提取天气类型和详情"""
        weather_type = "cloudy"  # 默认多云
        weather_text = "多云"
        temp = "--"
        city = "--"

        # 适配常见天气 API 返回格式
        if isinstance(data, dict):
            city = data.get("city", data.get("address", DEFAULT_CITY))
            raw = data.get("weather", data.get("data", data))
            if isinstance(raw, dict):
                w = raw.get("weather", raw.get("wea", raw.get("text", "")))
                t = raw.get("temperature", raw.get("temp", raw.get("wendu", "")))
            elif isinstance(raw, str):
                w = raw
                t = data.get("temperature", data.get("temp", ""))
            elif isinstance(raw, list):
                w = raw[0] if raw else ""
                t = ""
            else:
                w = str(raw)
                t = ""
            weather_text = str(w) if w else "多云"
            temp = str(t) if t else "--"
        elif isinstance(data, str):
            weather_text = data
        elif isinstance(data, list) and data:
            weather_text = str(data[0])

        wl = weather_text.lower()
        if any(k in wl for k in ["雨"]):
            weather_type = "rain"
        elif any(k in wl for k in ["雪"]):
            weather_type = "snow"
        elif any(k in wl for k in ["晴", "sun", "clear"]):
            weather_type = "clear"
        elif any(k in wl for k in ["云", "阴", "cloud", "overcast"]):
            weather_type = "cloudy"

        return {
            "type": weather_type,
            "text": weather_text,
            "temp": temp,
            "city": city,
        }
