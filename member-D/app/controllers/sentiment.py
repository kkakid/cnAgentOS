import json
import logging
import tornado.web
from app.controllers.base import BaseHandler
from app.models.sentiment import SentimentRepository, analyze_sentiment_with_ai
from app.models.ai_model import AIModelRepository
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class SentimentDashboardHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("sentiment_dashboard.html")


class SentimentStatsApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        days = int(self.get_argument("days", 7))
        stats = SentimentRepository.get_stats(days)
        self.write({"code": 0, "data": stats})


class SentimentAnalyzeApiHandler(BaseHandler):
    @tornado.web.authenticated
    async def post(self):
        source_type = self.get_argument("source_type", "all")
        limit = int(self.get_argument("limit", 50))

        model_config = AIModelRepository.get_system_model()
        if not model_config:
            self.write({"code": 1, "msg": "未找到可用的AI模型"})
            return

        analyzed = 0

        if source_type in ("im_message", "all"):
            messages = SentimentRepository.get_im_messages_for_analysis(limit)
            for msg in messages:
                if not msg.get("content"):
                    continue
                result = await analyze_sentiment_with_ai(msg["content"], model_config)
                if result:
                    try:
                        SentimentRepository.save_result(
                            source_type="im_message",
                            source_id=msg["id"],
                            content=msg["content"],
                            sentiment=result.get("sentiment", "neutral"),
                            risk_level=result.get("risk_level", "low"),
                            confidence=result.get("confidence", 0.5),
                            keywords=result.get("keywords", []),
                            entities=result.get("entities", {}),
                            summary=result.get("summary", ""),
                        )
                        analyzed += 1
                    except Exception as e:
                        logger.error(f"Save sentiment result error: {e}")

        if source_type in ("observation_data", "all"):
            items = SentimentRepository.get_collected_data_for_analysis(limit)
            for item in items:
                content = item.get("content") or item.get("title") or ""
                if not content:
                    continue
                result = await analyze_sentiment_with_ai(content, model_config)
                if result:
                    try:
                        SentimentRepository.save_result(
                            source_type="observation_data",
                            source_id=item["id"],
                            content=content,
                            sentiment=result.get("sentiment", "neutral"),
                            risk_level=result.get("risk_level", "low"),
                            confidence=result.get("confidence", 0.5),
                            keywords=result.get("keywords", []),
                            entities=result.get("entities", {}),
                            summary=result.get("summary", ""),
                        )
                        analyzed += 1
                    except Exception as e:
                        logger.error(f"Save sentiment result error: {e}")

        self.write({"code": 0, "msg": f"分析完成，共分析 {analyzed} 条数据", "analyzed": analyzed})


class SentimentReportApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        action = self.get_argument("action", "list")
        if action == "view":
            report_id = int(self.get_argument("id"))
            report = SentimentRepository.get_report_by_id(report_id)
            if report:
                self.write({"code": 0, "data": report})
            else:
                self.write({"code": 1, "msg": "报告不存在"})
            return

        report_type = self.get_argument("report_type", None)
        reports = SentimentRepository.get_reports(report_type)
        self.write({"code": 0, "data": reports})

    @tornado.web.authenticated
    async def post(self):
        report_type = self.get_argument("report_type", "daily")
        date_from = self.get_argument("date_from", "")
        date_to = self.get_argument("date_to", "")

        stats = SentimentRepository.get_stats(7)
        model_config = AIModelRepository.get_system_model()
        if not model_config:
            self.write({"code": 1, "msg": "未找到可用的AI模型"})
            return

        report_prompt = f"""基于以下舆情统计数据，生成一份舆情{report_type}报告（HTML格式，用<div>包装）。

统计数据：{json.dumps(stats, ensure_ascii=False)}

要求：
1. 包含数据概览、情感分布分析、风险评级总结、热点话题、趋势判断
2. 使用HTML标签排版，风格专业简洁
3. 如有高风险项，重点标注"""

        try:
            import httpx
            base_url = model_config["base_url"].rstrip("/")
            headers = {
                "Authorization": f"Bearer {model_config['api_key']}",
                "Content-Type": "application/json",
            }
            body = {
                "model": model_config["model_name"],
                "messages": [
                    {"role": "system", "content": "你是一个专业的舆情分析师，用HTML格式生成报告。"},
                    {"role": "user", "content": report_prompt},
                ],
                "stream": False,
                "temperature": 0.7,
                "max_tokens": 2048,
            }
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(f"{base_url}/chat/completions", json=body, headers=headers)
                if resp.status_code == 200:
                    result = resp.json()
                    content_html = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    risk_summary = "高风险" if stats.get("high_risk", 0) > 0 else "暂无高风险"
                    SentimentRepository.save_report(
                        f"舆情{report_type}报告 - {date_from or '最新'}",
                        report_type, date_from, date_to,
                        content_html, risk_summary,
                        stats
                    )
                    self.write({"code": 0, "msg": "报告生成成功"})
                else:
                    self.write({"code": 1, "msg": f"AI模型调用失败: HTTP {resp.status_code}"})
        except Exception as e:
            self.write({"code": 1, "msg": f"报告生成失败: {str(e)}"})

    @tornado.web.authenticated
    def delete(self):
        report_id = int(self.get_argument("id"))
        SentimentRepository.delete_report(report_id)
        self.write({"code": 0, "msg": "删除成功"})


class SentimentSnapshotApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        limit = int(self.get_argument("limit", 30))
        snapshots = SentimentRepository.get_snapshots(limit)
        self.write({"code": 0, "data": snapshots})

    @tornado.web.authenticated
    def post(self):
        """手动触发快照生成"""
        from datetime import datetime, timedelta
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        with get_connection() as conn:
            results = conn.execute(
                """SELECT sentiment, risk_level, count(*) as cnt
                   FROM sentiment_results
                   WHERE date(analyzed_at) = ?
                   GROUP BY sentiment, risk_level""",
                (yesterday,)
            ).fetchall()

        positive = negative = neutral = 0
        high_risk = critical_risk = 0
        for r in results:
            if r["sentiment"] == "positive":
                positive += r["cnt"]
            elif r["sentiment"] == "negative":
                negative += r["cnt"]
            else:
                neutral += r["cnt"]
            if r["risk_level"] == "high":
                high_risk += r["cnt"]
            elif r["risk_level"] == "critical":
                critical_risk += r["cnt"]

        total = positive + negative + neutral
        keywords_data = SentimentRepository.get_stats(1).get("hot_keywords", [])
        hot_kw = [kw["name"] for kw in keywords_data[:10]]

        SentimentRepository.save_snapshot(
            yesterday, total, positive, negative, neutral,
            high_risk, critical_risk, hot_kw
        )
        self.write({"code": 0, "msg": f"快照已生成: {yesterday}"})
