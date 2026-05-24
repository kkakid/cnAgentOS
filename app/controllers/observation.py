import json
import tornado.web
import tornado.gen
from app.controllers.base import BaseHandler
from app.models.observation_source import ObservationSourceRepository
from app.models.collected_data import CollectedDataRepository
from app.models.collector import WebCollector
from app.models.deep_collector import DeepCollector

class ObservationPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("observation_source.html")

class ObservationApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        total, sources = ObservationSourceRepository.get_sources(page, limit)
        self.write({"code": 0, "msg": "", "count": total, "data": sources})

    @tornado.web.authenticated
    def post(self):
        name = self.get_argument("name", "").strip()
        entry_url = self.get_argument("entry_url", "").strip()
        entry_url_desc = self.get_argument("entry_url_desc", "").strip()
        headers_json = self.get_argument("headers_json", "{}").strip()
        content_selector = self.get_argument("content_selector", "").strip()
        title_selector = self.get_argument("title_selector", "").strip()
        summary_selector = self.get_argument("summary_selector", "").strip()
        link_selector = self.get_argument("link_selector", "").strip()
        date_selector = self.get_argument("date_selector", "").strip()
        author_selector = self.get_argument("author_selector", "").strip()
        source_selector = self.get_argument("source_selector", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name or not entry_url:
            return self.write({"code": 1, "msg": "名称和入口URL不能为空"})
        
        try:
            json.loads(headers_json)
        except Exception:
            headers_json = "{}"
            
        success = ObservationSourceRepository.create_source(
            name, entry_url, entry_url_desc, headers_json,
            content_selector, title_selector, summary_selector, link_selector,
            date_selector, author_selector, source_selector, sort_order
        )
        if success:
            self.write({"code": 0, "msg": "添加成功"})
        else:
            self.write({"code": 1, "msg": "添加失败"})

    @tornado.web.authenticated
    def put(self):
        source_id = int(self.get_argument("id"))
        name = self.get_argument("name", "").strip()
        entry_url = self.get_argument("entry_url", "").strip()
        entry_url_desc = self.get_argument("entry_url_desc", "").strip()
        headers_json = self.get_argument("headers_json", "{}").strip()
        content_selector = self.get_argument("content_selector", "").strip()
        title_selector = self.get_argument("title_selector", "").strip()
        summary_selector = self.get_argument("summary_selector", "").strip()
        link_selector = self.get_argument("link_selector", "").strip()
        date_selector = self.get_argument("date_selector", "").strip()
        author_selector = self.get_argument("author_selector", "").strip()
        source_selector = self.get_argument("source_selector", "").strip()
        sort_order = int(self.get_argument("sort_order", 0))
        
        if not name or not entry_url:
            return self.write({"code": 1, "msg": "名称和入口URL不能为空"})
        
        try:
            json.loads(headers_json)
        except Exception:
            headers_json = "{}"
            
        success = ObservationSourceRepository.update_source(
            source_id, name, entry_url, entry_url_desc, headers_json,
            content_selector, title_selector, summary_selector, link_selector,
            date_selector, author_selector, source_selector, sort_order
        )
        if success:
            self.write({"code": 0, "msg": "修改成功"})
        else:
            self.write({"code": 1, "msg": "修改失败"})

    @tornado.web.authenticated
    def delete(self):
        source_id = int(self.get_argument("id"))
        ObservationSourceRepository.delete_source(source_id)
        self.write({"code": 0, "msg": "删除成功"})

class ObservationToggleHandler(BaseHandler):
    @tornado.web.authenticated
    def post(self):
        source_id = int(self.get_argument("id"))
        new_status = ObservationSourceRepository.toggle_enabled(source_id)
        self.write({"code": 0, "msg": "已" + ("启用" if new_status == 1 else "禁用"), "is_enabled": new_status})

class CollectPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("collect.html")

class CollectApiHandler(BaseHandler):
    @tornado.web.authenticated
    async def post(self):
        source_ids_str = self.get_argument("source_ids", "").strip()
        keyword = self.get_argument("keyword", "").strip()
        page_count = int(self.get_argument("page_count", 1))
        items_per_page = int(self.get_argument("items_per_page", 10))

        if not keyword:
            self.set_status(400)
            self.write({"code": 1, "msg": "关键词不能为空"})
            return

        if not source_ids_str:
            self.set_status(400)
            self.write({"code": 1, "msg": "请选择至少一个采集源"})
            return

        source_ids = [int(s.strip()) for s in source_ids_str.split(",") if s.strip().isdigit()]
        all_count = 0

        print(f"[采集] 关键词={keyword}, 来源={source_ids}, 页数={page_count}, 每页={items_per_page}", flush=True)

        for sid in source_ids:
            source_config = ObservationSourceRepository.get_source_by_id(sid)
            if not source_config:
                print(f"[采集] 采集源id={sid}不存在", flush=True)
                continue
            if not source_config.get("is_enabled"):
                print(f"[采集] 采集源id={sid}已禁用", flush=True)
                continue
            print(f"[采集] 开始采集: {source_config['name']}", flush=True)
            try:
                saved_ids = await WebCollector.execute_and_save(source_config, keyword, page_count, items_per_page)
                all_count += len(saved_ids)
                print(f"[采集] {source_config['name']}: 采集到{len(saved_ids)}条", flush=True)
            except Exception as e:
                print(f"[采集] {source_config['name']} 出错: {e}", flush=True)

        print(f"[采集] 采集完成，共获取 {all_count} 条数据", flush=True)
        self.write({"code": 0, "msg": f"采集完成，共获取 {all_count} 条数据", "count": all_count})

class DataWarehousePageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        sources = ObservationSourceRepository.get_all_sources()
        self.render("data_warehouse.html", sources=sources)

class DataWarehouseApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        source_id = int(self.get_argument("source_id", 0))
        total, data_list = CollectedDataRepository.get_data(page, limit, source_id)
        self.write({"code": 0, "msg": "", "count": total, "data": data_list})

    @tornado.web.authenticated
    def delete(self):
        ids_str = self.get_argument("ids", "")
        if not ids_str:
            return self.write({"code": 1, "msg": "请选择要删除的数据"})
        data_ids = [int(id.strip()) for id in ids_str.split(",") if id.strip().isdigit()]
        if len(data_ids) == 1:
            CollectedDataRepository.delete_data(data_ids[0])
        else:
            CollectedDataRepository.batch_delete_data(data_ids)
        self.write({"code": 0, "msg": "删除成功"})


class DeepCollectApiHandler(BaseHandler):
    @tornado.web.authenticated
    async def post(self):
        ids_str = self.get_argument("ids", "")
        if not ids_str:
            self.set_status(400)
            self.write({"code": 1, "msg": "请选择要深度采集的数据"})
            return

        data_ids = [int(s.strip()) for s in ids_str.split(",") if s.strip().isdigit()]
        if not data_ids:
            self.set_status(400)
            self.write({"code": 1, "msg": "无效的数据ID"})
            return

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")
        self.set_header("X-Accel-Buffering", "no")

        # Send initial connection event
        self.write(f"data: {json.dumps({'type': 'connected', 'total': len(data_ids)}, ensure_ascii=False)}\n\n")
        await self.flush()

        client_closed = False

        async def progress_callback(event):
            nonlocal client_closed
            if client_closed:
                return
            try:
                self.write(f"data: {json.dumps(event, ensure_ascii=False)}\n\n")
                await self.flush()
            except tornado.iostream.StreamClosedError:
                client_closed = True

        try:
            stats = await DeepCollector.deep_collect_batch(data_ids, progress_callback)
            if not client_closed:
                self.write(f"data: {json.dumps({'type': 'done', 'stats': stats}, ensure_ascii=False)}\n\n")
                await self.flush()
        except Exception as e:
            logger.error(f"Deep collect error: {e}")
            if not client_closed:
                try:
                    self.write(f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n")
                    await self.flush()
                except Exception:
                    pass
