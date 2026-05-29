"""自动采集调度器 — PeriodicCallback定时爬取 + 采集→分析工作流"""
import json
import logging
import asyncio
from datetime import datetime, timedelta
from app.models.db import get_connection
from app.models.observation_source import ObservationSourceRepository
from app.models.collector import WebCollector
from app.models.deep_collector import DeepCollector

logger = logging.getLogger(__name__)

# 全局调度器实例
_scheduler = None


class AutoCollectScheduler:
    """自动采集调度器 — 通过Tornado PeriodicCallback驱动"""

    def __init__(self):
        self._running = False
        self._callback = None
        self._check_interval_ms = 60000  # 每60秒检查一次

    def start(self, ioloop):
        if self._running:
            return
        from tornado.ioloop import PeriodicCallback
        self._callback = PeriodicCallback(self._tick, self._check_interval_ms)
        self._callback.start()
        self._running = True
        logger.info("自动采集调度器已启动 (检查间隔: 60s)")

    def stop(self):
        if self._callback:
            self._callback.stop()
            self._callback = None
        self._running = False
        logger.info("自动采集调度器已停止")

    def _tick(self):
        """每次tick检查是否有到期的采集任务"""
        try:
            with get_connection() as conn:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                tasks = conn.execute(
                    """SELECT * FROM auto_collect_config
                       WHERE enabled=1 AND status='idle'
                         AND (next_run_at IS NULL OR next_run_at <= ?)
                       ORDER BY next_run_at ASC LIMIT 1""",
                    (now,)
                ).fetchall()

                for task in tasks:
                    task_dict = dict(task)
                    task_id = task_dict["id"]
                    # 标记为运行中
                    conn.execute(
                        "UPDATE auto_collect_config SET status='running', updated_at=datetime('now','localtime') WHERE id=?",
                        (task_id,)
                    )
                    # 在后台异步执行
                    from tornado.ioloop import IOLoop
                    IOLoop.current().add_callback(self._execute_task, task_dict)
        except Exception as e:
            logger.error(f"调度器tick异常: {e}")

    async def _execute_task(self, task):
        """执行单个自动采集任务"""
        task_id = task["id"]
        name = task.get("name", "未命名")
        source_ids_str = task.get("source_ids", "")
        keywords_str = task.get("keywords", "")
        page_count = task.get("page_count", 2)
        auto_deep = task.get("auto_deep_collect", 0)
        retain_days = task.get("retain_days", 30)
        interval_minutes = task.get("interval_minutes", 30)

        logger.info(f"[AutoCollect] 开始执行任务: {name} (id={task_id})")

        try:
            if not source_ids_str or not keywords_str:
                raise ValueError("采集源或关键词为空")

            source_ids = [int(s.strip()) for s in source_ids_str.split(",") if s.strip().isdigit()]
            keywords = [k.strip() for k in keywords_str.split("\n") if k.strip()]

            if not source_ids or not keywords:
                raise ValueError("无效的采集源或关键词")

            total_saved = 0
            all_collected_ids = []
            items_per_page = 10

            for keyword in keywords:
                keyword = keyword.strip()
                if not keyword:
                    continue

                for sid in source_ids:
                    source_config = ObservationSourceRepository.get_source_by_id(sid)
                    if not source_config or not source_config.get("is_enabled"):
                        continue

                    try:
                        saved_ids = await WebCollector.execute_and_save(
                            source_config, keyword, page_count, items_per_page
                        )
                        all_collected_ids.extend(saved_ids)
                        total_saved += len(saved_ids)
                        logger.info(f"[AutoCollect] {source_config['name']}/{keyword}: 采集{len(saved_ids)}条")
                    except Exception as e:
                        logger.error(f"[AutoCollect] 采集失败 {keyword}: {e}")

            # 自动深度采集
            deep_done = 0
            if auto_deep and all_collected_ids:
                logger.info(f"[AutoCollect] 开始自动深度采集 {len(all_collected_ids)} 条数据")
                try:
                    stats = await DeepCollector.deep_collect_batch(all_collected_ids[:50])
                    deep_done = stats.get("completed", 0)
                except Exception as e:
                    logger.error(f"[AutoCollect] 深度采集失败: {e}")

            # 清理过期数据
            cleaned = 0
            if retain_days > 0:
                try:
                    cutoff = (datetime.now() - timedelta(days=retain_days)).strftime("%Y-%m-%d %H:%M:%S")
                    with get_connection() as conn:
                        old = conn.execute(
                            "SELECT id FROM collected_data WHERE collected_at < ? ORDER BY id DESC LIMIT 1000 OFFSET ?",
                            (cutoff, retain_days * 10)
                        ).fetchall()
                        for row in old:
                            conn.execute("DELETE FROM collected_data WHERE id=?", (row["id"],))
                            cleaned += 1
                except Exception as e:
                    logger.error(f"[AutoCollect] 清理过期数据失败: {e}")

            # 更新任务状态
            now = datetime.now()
            next_run = now + timedelta(minutes=interval_minutes)
            with get_connection() as conn:
                conn.execute(
                    """UPDATE auto_collect_config SET
                       status='idle', last_run_at=?, next_run_at=?,
                       run_count=run_count+1, updated_at=datetime('now','localtime')
                       WHERE id=?""",
                    (now.strftime("%Y-%m-%d %H:%M:%S"),
                     next_run.strftime("%Y-%m-%d %H:%M:%S"),
                     task_id)
                )

            logger.info(
                f"[AutoCollect] 任务完成: {name} — "
                f"采集{total_saved}条, 深度分析{deep_done}条, 清理{cleaned}条"
            )

        except Exception as e:
            logger.error(f"[AutoCollect] 任务失败 {name}: {e}")
            with get_connection() as conn:
                conn.execute(
                    "UPDATE auto_collect_config SET status='error', updated_at=datetime('now','localtime') WHERE id=?",
                    (task_id,)
                )


def get_scheduler():
    global _scheduler
    if _scheduler is None:
        _scheduler = AutoCollectScheduler()
    return _scheduler


# ====================== Page Handler ======================
import tornado.web
from app.controllers.base import BaseHandler


class AutoCollectPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("auto_collect.html")
