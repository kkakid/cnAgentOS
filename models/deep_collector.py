import asyncio
import json
import logging
from datetime import datetime
import httpx
from app.models.collected_data import CollectedDataRepository
from app.models.ai_model import AIModelRepository

logger = logging.getLogger(__name__)


class DeepCollector:
    """AI深度采集引擎 — 使用 crawl4ai + AI模型 解析网页详细内容"""

    @staticmethod
    async def deep_collect_batch(data_ids, progress_callback=None):
        stats = {"total": len(data_ids), "completed": 0, "failed": 0, "skipped": 0}
        records = CollectedDataRepository.get_data_by_ids(data_ids)

        for i, record in enumerate(records):
            data_id = record["id"]
            title = record.get("title", "无标题")
            url = record.get("url", "")

            if progress_callback:
                await progress_callback({
                    "type": "progress",
                    "current": i + 1,
                    "total": len(records),
                    "data_id": data_id,
                    "title": title,
                    "status": "采集开始",
                })

            try:
                await DeepCollector._process_single(record, progress_callback)
                stats["completed"] += 1
                if progress_callback:
                    await progress_callback({
                        "type": "item_done",
                        "data_id": data_id,
                        "title": title,
                        "success": True,
                    })
            except Exception as e:
                stats["failed"] += 1
                logger.error(f"Deep collect failed for data_id={data_id}: {e}")
                CollectedDataRepository.update_deep_status(data_id, 3)
                if progress_callback:
                    await progress_callback({
                        "type": "item_done",
                        "data_id": data_id,
                        "title": title,
                        "success": False,
                        "error": str(e),
                    })

        if progress_callback:
            await progress_callback({"type": "summary", "stats": stats})

        return stats

    @staticmethod
    async def _process_single(record, progress_callback=None):
        data_id = record["id"]
        url = record.get("url", "")
        title = record.get("title", "")
        source = record.get("source", "")
        summary_old = record.get("summary", "")

        if not url:
            raise ValueError("数据缺少URL，无法进行深度采集")

        CollectedDataRepository.update_deep_status(data_id, 1)

        if progress_callback:
            await progress_callback({
                "type": "log",
                "data_id": data_id,
                "message": f"开始爬取: {title[:40]}",
            })

        full_content, images = await DeepCollector._crawl_url(url, title)

        if progress_callback:
            await progress_callback({
                "type": "log",
                "data_id": data_id,
                "message": f"爬取完成，获取 {len(full_content)} 字符，开始AI分析...",
            })

        keywords, summary_ai, entities = await DeepCollector._ai_analyze(
            title, full_content, source
        )

        if progress_callback:
            await progress_callback({
                "type": "log",
                "data_id": data_id,
                "message": f"AI分析完成，提取 {len(keywords.split(',')) if keywords else 0} 个关键词",
            })

        CollectedDataRepository.save_detail(
            data_id=data_id,
            full_content=full_content[:100000],
            keywords=keywords,
            summary_ai=summary_ai,
            entities_json=json.dumps(entities, ensure_ascii=False),
            images_json=json.dumps(images, ensure_ascii=False),
            source_url=url,
            crawl_status="completed",
            crawl_log=json.dumps({
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "content_length": len(full_content),
                "images_count": len(images),
            }, ensure_ascii=False),
        )

        CollectedDataRepository.update_deep_status(data_id, 2)

    @staticmethod
    async def _crawl_url(url, title=""):
        images = []
        full_content = ""

        try:
            try:
                from crawl4ai import AsyncWebCrawler
                async with AsyncWebCrawler() as crawler:
                    result = await crawler.arun(url=url)
                    full_content = result.markdown or result.text or ""
                    if result.media and result.media.get("images"):
                        images = [img.get("src", "") for img in result.media["images"][:10]]
            except ImportError:
                pass

            if not full_content or len(full_content) < 100:
                async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                    resp = await client.get(url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/148.0.0.0 Safari/537.36",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "zh-CN,zh;q=0.9",
                    })
                    html = resp.text
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(html, "html.parser")
                    for tag in soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()
                    body = soup.find("body")
                    if body:
                        full_content = body.get_text(separator="\n", strip=True)
                    else:
                        full_content = soup.get_text(separator="\n", strip=True)
                    imgs = soup.find_all("img")
                    for img in imgs[:10]:
                        src = img.get("src", "")
                        if src and src.startswith("http"):
                            images.append(src)
        except Exception as e:
            logger.warning(f"crawl4ai failed, fallback: {e}")
            if not full_content:
                async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                    resp = await client.get(url, headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/148.0.0.0 Safari/537.36",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "Accept-Language": "zh-CN,zh;q=0.9",
                    })
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for tag in soup(["script", "style", "nav", "footer", "header"]):
                        tag.decompose()
                    body = soup.find("body")
                    full_content = body.get_text(separator="\n", strip=True) if body else soup.get_text(separator="\n", strip=True)

        lines = [line.strip() for line in full_content.split("\n") if line.strip()]
        full_content = "\n".join(lines)
        if len(full_content) > 100000:
            full_content = full_content[:100000]

        return full_content, images

    @staticmethod
    async def _ai_analyze(title, content, source=""):
        keywords = ""
        summary_ai = ""
        entities = {}

        try:
            model_config = AIModelRepository.get_system_model()
            if not model_config or not model_config.get("is_enabled"):
                summary_ai = content[:500] if content else ""
                return keywords, summary_ai, entities

            content_sample = content[:8000] if content else ""

            prompt = (
                "你是一个专业的内容分析助手。请分析以下文章内容，并返回JSON格式的分析结果。\n\n"
                f"标题：{title}\n"
                f"来源：{source}\n\n"
                f"内容：\n{content_sample}\n\n"
                "请返回严格格式的JSON（不要包含markdown标记）：\n"
                '{"summary": "100字以内的内容摘要", '
                '"keywords": "逗号分隔的5-10个关键词", '
                '"entities": {"人物": [], "地点": [], "组织": [], "事件": []}}'
            )

            base_url = model_config["base_url"].rstrip("/")
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(
                    f"{base_url}/chat/completions",
                    json={
                        "model": model_config["model_name"],
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                        "max_tokens": 1024,
                    },
                    headers={
                        "Authorization": f"Bearer {model_config['api_key']}",
                        "Content-Type": "application/json",
                    },
                )

                if resp.status_code == 200:
                    result = resp.json()
                    ai_text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
                    try:
                        ai_text_clean = ai_text.strip()
                        if ai_text_clean.startswith("```"):
                            ai_text_clean = ai_text_clean.split("\n", 1)[1]
                            if ai_text_clean.endswith("```"):
                                ai_text_clean = ai_text_clean[:-3]
                        parsed = json.loads(ai_text_clean)
                        summary_ai = parsed.get("summary", "")
                        keywords = parsed.get("keywords", "")
                        entities = parsed.get("entities", {})
                    except (json.JSONDecodeError, AttributeError):
                        summary_ai = ai_text[:500]
                        keywords = title
                else:
                    summary_ai = content[:500] if content else title
        except Exception as e:
            logger.warning(f"AI analysis failed: {e}")
            summary_ai = content[:500] if content else title

        return keywords, summary_ai, entities
