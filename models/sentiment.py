import json
import logging
import httpx
from app.models.db import get_connection

logger = logging.getLogger(__name__)


class SentimentRepository:

    @staticmethod
    def get_stats(days=7):
        with get_connection() as conn:
            total = conn.execute(
                "SELECT count(*) as cnt FROM sentiment_results"
            ).fetchone()["cnt"]

            sentiment_dist = conn.execute(
                """SELECT sentiment, count(*) as cnt FROM sentiment_results
                   GROUP BY sentiment"""
            ).fetchall()

            risk_dist = conn.execute(
                """SELECT risk_level, count(*) as cnt FROM sentiment_results
                   GROUP BY risk_level"""
            ).fetchall()

            daily_trend = conn.execute(
                """SELECT date(analyzed_at) as dt,
                          count(*) as total,
                          sum(CASE WHEN sentiment='positive' THEN 1 ELSE 0 END) as positive,
                          sum(CASE WHEN sentiment='negative' THEN 1 ELSE 0 END) as negative,
                          sum(CASE WHEN sentiment='neutral' THEN 1 ELSE 0 END) as neutral
                   FROM sentiment_results
                   WHERE analyzed_at >= date('now', ? || ' days')
                   GROUP BY dt ORDER BY dt ASC""",
                (f"-{days}",)
            ).fetchall()

            hot_keywords_rows = conn.execute(
                """SELECT keywords FROM sentiment_results
                   WHERE keywords IS NOT NULL AND keywords != ''
                   ORDER BY id DESC LIMIT 200"""
            ).fetchall()
            keyword_freq = {}
            for row in hot_keywords_rows:
                try:
                    kws = json.loads(row["keywords"])
                    for kw in kws:
                        keyword_freq[kw] = keyword_freq.get(kw, 0) + 1
                except Exception:
                    pass
            hot_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:50]

            high_risk = conn.execute(
                "SELECT count(*) as cnt FROM sentiment_results WHERE risk_level IN ('high','critical')"
            ).fetchone()["cnt"]

            return {
                "total": total,
                "high_risk": high_risk,
                "sentiment_dist": [dict(r) for r in sentiment_dist],
                "risk_dist": [dict(r) for r in risk_dist],
                "daily_trend": [dict(r) for r in daily_trend],
                "hot_keywords": [{"name": k, "value": v} for k, v in hot_keywords],
            }

    @staticmethod
    def get_snapshots(limit=30):
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM sentiment_snapshots ORDER BY snapshot_date DESC LIMIT ?",
                (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_reports(report_type=None, limit=20):
        with get_connection() as conn:
            if report_type:
                rows = conn.execute(
                    "SELECT * FROM sentiment_reports WHERE report_type=? ORDER BY id DESC LIMIT ?",
                    (report_type, limit)
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM sentiment_reports ORDER BY id DESC LIMIT ?",
                    (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def save_result(source_type, source_id, content, sentiment, risk_level,
                    confidence, keywords, entities, summary):
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO sentiment_results
                   (source_type, source_id, content, sentiment, risk_level,
                    confidence, keywords, entities, summary)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (source_type, source_id, content[:5000] if content else "", sentiment,
                 risk_level, confidence, json.dumps(keywords, ensure_ascii=False) if keywords else "",
                 json.dumps(entities, ensure_ascii=False) if entities else "",
                 summary)
            )

    @staticmethod
    def save_snapshot(snapshot_date, total, positive, negative, neutral,
                      high_risk, critical_risk, hot_keywords):
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO sentiment_snapshots
                   (snapshot_date, total_analyzed, positive_count, negative_count,
                    neutral_count, high_risk_count, critical_risk_count, hot_keywords)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (snapshot_date, total, positive, negative, neutral,
                 high_risk, critical_risk,
                 json.dumps(hot_keywords, ensure_ascii=False))
            )

    @staticmethod
    def save_report(title, report_type, date_from, date_to, content_html, risk_summary, chart_data):
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO sentiment_reports
                   (title, report_type, date_from, date_to, content_html, risk_summary, chart_data_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (title, report_type, date_from, date_to, content_html, risk_summary,
                 json.dumps(chart_data, ensure_ascii=False) if chart_data else "")
            )

    @staticmethod
    def delete_report(report_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM sentiment_reports WHERE id=?", (report_id,))

    @staticmethod
    def get_report_by_id(report_id):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM sentiment_reports WHERE id=?", (report_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_im_messages_for_analysis(limit=200):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT id, content FROM im_messages
                   WHERE msg_type='text' AND content IS NOT NULL AND content != ''
                   AND id NOT IN (SELECT source_id FROM sentiment_results WHERE source_type='im_message')
                   ORDER BY id DESC LIMIT ?""",
                (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def get_collected_data_for_analysis(limit=200):
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT id, title, content, summary FROM collected_data
                   WHERE id NOT IN (SELECT source_id FROM sentiment_results WHERE source_type='observation_data')
                   ORDER BY id DESC LIMIT ?""",
                (limit,)
            ).fetchall()
            return [dict(r) for r in rows]


async def analyze_sentiment_with_ai(content, model_config):
    """调用AI模型进行情感分析"""
    system_prompt = """你是一个舆情分析专家。请分析以下文本的情感倾向和风险等级。

请以严格的JSON格式返回分析结果（不要包含任何其他文字）：
{"sentiment": "positive|negative|neutral", "risk_level": "low|medium|high|critical", "confidence": 0.0~1.0, "keywords": ["关键词1", "关键词2"], "entities": {"person": [], "org": [], "location": []}, "summary": "一句话摘要"}

风险判定标准：
- low: 普通日常交流
- medium: 包含轻微负面情绪
- high: 包含明显负面言论或敏感话题
- critical: 涉及安全威胁、违法行为、严重敏感事件"""

    try:
        base_url = model_config["base_url"].rstrip("/")
        headers = {
            "Authorization": f"Bearer {model_config['api_key']}",
            "Content-Type": "application/json",
        }
        body = {
            "model": model_config["model_name"],
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": content[:3000]},
            ],
            "stream": False,
            "temperature": 0.3,
            "max_tokens": 512,
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(f"{base_url}/chat/completions", json=body, headers=headers)
            if resp.status_code == 200:
                result = resp.json()
                text = result.get("choices", [{}])[0].get("message", {}).get("content", "{}")
                text = text.strip()
                if text.startswith("```"):
                    text = text.split("\n", 1)[-1].rsplit("\n```", 1)[0]
                return json.loads(text)
    except Exception as e:
        logger.error(f"Sentiment analysis AI call failed: {e}")
    return None
