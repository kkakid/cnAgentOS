import asyncio
import json
import logging
import os
import re
import ipaddress
from urllib.parse import quote, urlparse
import httpx
from bs4 import BeautifulSoup
from app.models.collected_data import CollectedDataRepository

logger = logging.getLogger(__name__)

_DEBUG_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "debug_html",
)

# SSRF防护：禁止访问的内网地址段
_SSRF_BLOCKED_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("0.0.0.0/8"),
]

_SSRF_BLOCKED_HOSTS = {"localhost", "0.0.0.0", "127.0.0.1", "[::1]", "::1"}


def _validate_url_safe(url):
    """检查URL是否安全（防止SSRF攻击）"""
    try:
        parsed = urlparse(url)
        hostname = parsed.hostname or ""
        if hostname.lower() in _SSRF_BLOCKED_HOSTS:
            return False, f"禁止访问内网地址: {hostname}"
        try:
            addr = ipaddress.ip_address(hostname)
            if addr.is_loopback or addr.is_private or addr.is_link_local:
                return False, f"禁止访问内网地址: {hostname}"
            for net in _SSRF_BLOCKED_NETWORKS:
                if addr in net:
                    return False, f"禁止访问内网地址: {hostname}"
        except ValueError:
            pass
        return True, ""
    except Exception as e:
        return False, f"URL解析失败: {str(e)}"


class WebCollector:
    @staticmethod
    async def collect(source_config, keyword, page_count=1, items_per_page=10):
        collected = []
        entry_url = source_config["entry_url"]
        headers = json.loads(source_config["headers_json"]) if source_config.get("headers_json") else {}

        if not headers:
            headers = {
                "Accept": (
                    "text/html,application/xhtml+xml,application/xml;q=0.9,"
                    "image/avif,image/webp,image/apng,*/*;q=0.8,"
                    "application/signed-exchange;v=b3;q=0.7"
                ),
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Pragma": "no-cache",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1",
                "Upgrade-Insecure-Requests": "1",
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/148.0.0.0 Safari/537.36"
                ),
                "sec-ch-ua": (
                    '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"'
                ),
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
            }

        encoded_keyword = quote(keyword)
        base_url = entry_url.replace("{keyword}", encoded_keyword).replace("{pn}", "0")
        headers.setdefault("Referer", base_url)
        headers.setdefault("Host", "www.baidu.com")

        for page in range(page_count):
            pn = page * 10
            url = entry_url.replace("{keyword}", encoded_keyword).replace("{pn}", str(pn))

            try:
                safe, err_msg = _validate_url_safe(url)
                if not safe:
                    logger.warning("SSRF防护拦截 [%s]: %s", keyword, err_msg)
                    continue
                async with httpx.AsyncClient(
                    timeout=30.0, follow_redirects=True
                ) as client:
                    resp = await client.get(url, headers=headers)

                    if resp.status_code != 200:
                        logger.warning(
                            "采集请求失败 [%s] status=%s", keyword, resp.status_code
                        )
                        continue

                    html = resp.text
                    if not html or len(html) < 500:
                        logger.warning("采集页面内容过短 [%s] len=%s", keyword, len(html))
                        continue

                    WebCollector._save_debug_html(keyword, page, html)

                    soup = BeautifulSoup(html, "html.parser")

                    items = WebCollector._find_result_items(soup, source_config)
                    if not items:
                        logger.warning(
                            "未找到匹配元素 [%s], HTML已保存到 debug_html/", keyword
                        )
                        continue

                    items = items[:items_per_page]

                    for item in items:
                        data = WebCollector._extract_item_data(item, source_config)
                        if data["title"]:
                            collected.append(data)

                    logger.info(
                        "采集完成 [%s] 第%s页: 获取%s条",
                        keyword, page + 1, len(items),
                    )

                    if page < page_count - 1:
                        await asyncio.sleep(1.5)

            except httpx.TimeoutException:
                logger.warning("采集超时 [%s] 第%s页", keyword, page + 1)
                continue
            except httpx.HTTPStatusError as e:
                logger.warning("采集HTTP错误 [%s] 第%s页: %s", keyword, page + 1, e)
                continue
            except Exception as e:
                logger.error("采集出错 [%s] 第%s页: %s", keyword, page + 1, e)
                continue

        return collected

    @staticmethod
    def _save_debug_html(keyword, page, html):
        try:
            os.makedirs(_DEBUG_DIR, exist_ok=True)
            safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in keyword)
            filepath = os.path.join(_DEBUG_DIR, f"baidu_{safe_name}_p{page}.html")
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html)
            logger.info("HTML已保存: %s (%s字节)", filepath, len(html))
        except Exception as e:
            logger.warning("保存HTML失败: %s", e)

    @staticmethod
    def _find_result_items(soup, source_config):
        content_selector = source_config.get("content_selector", "").strip()
        if content_selector:
            items = soup.select(content_selector)
            if items:
                logger.info("主选择器匹配: %s -> %s条", content_selector, len(items))
                return items

        all_selectors = [
            'div[tpl="news-normal"]',
            '.result-op.c-container[tpl]',
            'div[tpl]',
            '.c-container',
            '.result-op',
            '.result',
            '.news-item', '.news-list-item',
            'div[class*="news"][class*="item"]',
            'article', '.article-item',
            '.card-wrap', '.card-container',
            '.search-result-item', '.searchresult',
            'h3 a', 'h3',
        ]
        for sel in all_selectors:
            if sel == content_selector:
                continue
            try:
                items = soup.select(sel)
                if items and len(items) >= 3:
                    logger.info("备选选择器匹配: %s -> %s条", sel, len(items))
                    return items
            except Exception:
                continue

        all_divs = soup.find_all("div")
        result_candidates = []
        for div in all_divs:
            a_tag = div.find("a")
            if not a_tag:
                continue
            text = a_tag.get_text(strip=True)
            if len(text) >= 6 and len(text) <= 200:
                attrs = div.get("muatts", "") or div.get("tpl", "") or ""
                class_str = " ".join(div.get("class", []))
                if any(kw in class_str.lower() or kw in attrs.lower()
                       for kw in ["result", "news", "article", "card", "item"]):
                    result_candidates.append(div)
                elif div.find(["h3", "em", "strong"]):
                    result_candidates.append(div)

        if len(result_candidates) >= 3:
            logger.info("启发式解析匹配: -> %s条", len(result_candidates))
            return result_candidates

        all_a_tags = soup.find_all("a")
        link_candidates = []
        seen = set()
        for a in all_a_tags:
            text = a.get_text(strip=True)
            href = a.get("href", "")
            if len(text) >= 8 and "baidu" not in text and text not in seen:
                parent = a.find_parent(["div", "li", "article"])
                if parent and parent not in link_candidates:
                    seen.add(text)
                    link_candidates.append(parent)

        if len(link_candidates) >= 3:
            logger.info("链接解析匹配: -> %s条", len(link_candidates))
            return link_candidates

        return []

    @staticmethod
    def _extract_item_data(item, source_config):
        data = {
            "title": "",
            "content": "",
            "summary": "",
            "url": "",
            "author": "",
            "source": "",
            "publish_date": "",
        }

        title_selectors = [s.strip() for s in source_config.get("title_selector", "").split(",") if s.strip()]
        if not title_selectors:
            title_selectors = [
                "h3 a",
                "h3 a[href]",
                ".news-title-font_1xS-F",
                "[class*=\"news-title\"] a",
                ".c-title a",
                "a[href]",
            ]

        for sel in title_selectors:
            try:
                el = item.select_one(sel)
                if el:
                    data["title"] = el.get_text(strip=True)
                    href = el.get("href", "")
                    if href:
                        data["url"] = href
                    break
            except Exception:
                continue

        if not data["title"]:
            for tag_type in ["h3", "h4", "h2"]:
                h = item.find(tag_type)
                if h:
                    a = h.find("a")
                    if a:
                        data["title"] = a.get_text(strip=True)
                        data["url"] = a.get("href", "")
                        break
                    else:
                        text = h.get_text(strip=True)
                        if len(text) >= 6:
                            data["title"] = text
                            break

        if not data["title"]:
            a_tag = item.find("a")
            if a_tag:
                data["title"] = a_tag.get_text(strip=True)
                data["url"] = a_tag.get("href", "")

        if not data["url"] and data["title"]:
            a_tag = item.find("a")
            if a_tag:
                data["url"] = a_tag.get("href", "")

        summary_selectors = [s.strip() for s in source_config.get("summary_selector", "").split(",") if s.strip()]
        if not summary_selectors:
            summary_selectors = [
                "span.c-color-text",
                "span.c-font-normal.c-color-text",
                ".c-span-last span.c-color-text",
                '[class*="summary"]',
                '[class*="abstract"]',
                '.c-summary', '.c-abstract',
                'p',
            ]
        for sel in summary_selectors:
            try:
                el = item.select_one(sel)
                if el:
                    text = el.get_text(strip=True)
                    if text and len(text) > 10 and text != data["title"]:
                        data["summary"] = text[:500]
                        break
            except Exception:
                continue

        if not data["summary"]:
            c_span = item.select_one(".c-span-last")
            if c_span:
                spans = c_span.find_all("span")
                for sp in spans:
                    text = sp.get_text(strip=True)
                    if len(text) > 20 and text != data["title"]:
                        data["summary"] = text[:500]
                        break

        date_selectors = [s.strip() for s in source_config.get("date_selector", "").split(",") if s.strip()]
        if not date_selectors:
            date_selectors = [
                "span.c-color-gray2",
                "span.c-color-gray2.c-font-normal",
                'span[class*="time"]',
                'span[class*="date"]',
                '.c-span-last span.c-color-gray2',
            ]
        for sel in date_selectors:
            try:
                el = item.select_one(sel)
                if el:
                    data["publish_date"] = el.get_text(strip=True)
                    break
            except Exception:
                continue

        source_selectors = [s.strip() for s in source_config.get("source_selector", "").split(",") if s.strip()]
        if not source_selectors:
            source_selectors = [
                '[class*="news-source"] span',
                '[class*="news-source"] a span',
                '.news-source_Xj4Dv .c-color-gray',
                '[class*="source"] span.c-color-gray',
                '.c-source',
                'span[class*="source"]',
                'span[class*="author"]',
            ]
        for sel in source_selectors:
            try:
                el = item.select_one(sel)
                if el:
                    data["source"] = el.get_text(strip=True)
                    break
            except Exception:
                continue

        if not data["source"]:
            src_div = item.select_one('[class*="news-source"], [class*="source"]')
            if src_div:
                data["source"] = src_div.get_text(strip=True)[:100]

        author_selectors = [s.strip() for s in source_config.get("author_selector", "").split(",") if s.strip()]
        if author_selectors:
            for sel in author_selectors:
                try:
                    el = item.select_one(sel)
                    if el:
                        data["author"] = el.get_text(strip=True)
                        break
                except Exception:
                    continue

        data["content"] = item.get_text(strip=True)[:2000]
        return data

    @staticmethod
    async def execute_and_save(source_config, keyword, page_count=1, items_per_page=10):
        results = await WebCollector.collect(
            source_config, keyword, page_count, items_per_page
        )
        saved_ids = []
        for item in results:
            source_id = source_config["id"]
            data_id = CollectedDataRepository.add_data(
                source_id=source_id,
                title=item["title"],
                content=item["content"],
                summary=item["summary"],
                url=item["url"],
                author=item["author"],
                source=item["source"],
                publish_date=item["publish_date"],
            )
            saved_ids.append(data_id)
        return saved_ids
