# 数据库连接与建表
import os
import json
import sqlite3
import hashlib
import secrets
from abc import ABC, abstractmethod

def _project_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__),os.pardir,os.pardir))

DB_PATH = os.path.join(_project_root(),"database","app.db")

# =====================================================================
# 数据库抽象层：支持 SQLite / MySQL 双后端
# =====================================================================

class DBAdapter(ABC):
    """数据库适配器抽象基类"""

    @abstractmethod
    def get_connection(self):
        """返回数据库连接"""

    @abstractmethod
    def execute(self, sql, params=None):
        """执行SQL，返回cursor"""

    @abstractmethod
    def fetchone(self, sql, params=None):
        """查询单行，返回dict或None"""

    @abstractmethod
    def fetchall(self, sql, params=None):
        """查询多行，返回list[dict]"""

    @abstractmethod
    def insert(self, table, data):
        """插入一行，返回自增ID"""

    @abstractmethod
    def init_tables(self):
        """建表（适应数据库方言）"""


class SQLiteAdapter(DBAdapter):
    """SQLite 数据库适配器"""

    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH

    def get_connection(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def execute(self, sql, params=None):
        with self.get_connection() as conn:
            sql_adapted = sql.replace("%s", "?")
            cursor = conn.execute(sql_adapted, params or [])
            conn.commit()
            return cursor

    def fetchone(self, sql, params=None):
        with self.get_connection() as conn:
            sql_adapted = sql.replace("%s", "?")
            row = conn.execute(sql_adapted, params or []).fetchone()
            return dict(row) if row else None

    def fetchall(self, sql, params=None):
        with self.get_connection() as conn:
            sql_adapted = sql.replace("%s", "?")
            rows = conn.execute(sql_adapted, params or []).fetchall()
            return [dict(r) for r in rows]

    def insert(self, table, data):
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["?"] * len(data))
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        with self.get_connection() as conn:
            conn.execute(sql, list(data.values()))
            row = conn.execute("SELECT last_insert_rowid()").fetchone()
            return row[0]

    def init_tables(self):
        _init_tables_sqlite()


class MySQLAdapter(DBAdapter):
    """MySQL 数据库适配器（基于 PyMySQL）"""

    def __init__(self, host="127.0.0.1", port=3306, user="root",
                 password="", database="cnagentos", charset="utf8mb4"):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.charset = charset
        self._conn = None

    def _connect(self):
        try:
            import pymysql
            self._conn = pymysql.connect(
                host=self.host, port=self.port, user=self.user,
                password=self.password, database=self.database,
                charset=self.charset, cursorclass=pymysql.cursors.DictCursor
            )
        except ImportError:
            raise RuntimeError("pymysql 未安装，请执行: pip install pymysql")
        except Exception as e:
            raise RuntimeError(f"MySQL 连接失败: {e}")

    def get_connection(self):
        if self._conn is None or not self._conn.open:
            self._connect()
        return self._conn

    def execute(self, sql, params=None):
        conn = self.get_connection()
        sql_adapted = sql.replace("?", "%s")
        with conn.cursor() as cursor:
            cursor.execute(sql_adapted, params or [])
            conn.commit()
            return cursor

    def fetchone(self, sql, params=None):
        conn = self.get_connection()
        sql_adapted = sql.replace("?", "%s")
        with conn.cursor() as cursor:
            cursor.execute(sql_adapted, params or [])
            return cursor.fetchone()

    def fetchall(self, sql, params=None):
        conn = self.get_connection()
        sql_adapted = sql.replace("?", "%s")
        with conn.cursor() as cursor:
            cursor.execute(sql_adapted, params or [])
            return cursor.fetchall()

    def insert(self, table, data):
        columns = ", ".join(data.keys())
        placeholders = ", ".join(["%s"] * len(data))
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        conn = self.get_connection()
        with conn.cursor() as cursor:
            cursor.execute(sql, list(data.values()))
            conn.commit()
            return cursor.lastrowid

    def init_tables(self):
        _init_tables_mysql()


# =====================================================================
# 全局数据库实例管理
# =====================================================================

_current_adapter = None

def get_db():
    """获取当前数据库适配器单例"""
    global _current_adapter
    if _current_adapter is not None:
        return _current_adapter
    _current_adapter = SQLiteAdapter()
    return _current_adapter

def set_db(adapter):
    """切换数据库适配器"""
    global _current_adapter
    _current_adapter = adapter

def get_active_db_config():
    """获取当前激活的数据库配置"""
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM db_config WHERE is_active = 1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            return dict(row) if row else {"db_type": "sqlite"}
    except Exception:
        return {"db_type": "sqlite"}

# =====================================================================
# 底层连接函数（保持向后兼容）
# =====================================================================

def get_connection():
    """获取数据库连接（向后兼容，默认使用 SQLite）"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
                id integer PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        # 兼容旧数据库：修复 create_ata → create_at 拼写错误
        try:
            conn.execute("ALTER TABLE users RENAME COLUMN create_ata TO create_at")
        except:
            pass
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS roles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT,
                is_system INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS functions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parent_id INTEGER DEFAULT 0,
                name TEXT NOT NULL,
                url TEXT,
                icon TEXT,
                sort_order INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS role_functions (
                role_id INTEGER NOT NULL,
                function_id INTEGER NOT NULL,
                PRIMARY KEY (role_id, function_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS user_roles (
                user_id INTEGER NOT NULL,
                role_id INTEGER NOT NULL,
                PRIMARY KEY (user_id, role_id)
            )
            """
        )
        
        # 初始化角色
        for role_name, role_desc, role_system in [
            ('超级管理员', '系统默认超级管理员，拥有所有权限', 1),
            ('普通用户', '前台注册用户，使用AI对话和数字员工功能', 0),
            ('会员', '付费订阅会员，享有更多AI调用配额（预留）', 0),
        ]:
            existing = conn.execute("SELECT id FROM roles WHERE name = ?", (role_name,)).fetchone()
            if not existing:
                conn.execute("INSERT INTO roles (name, description, is_system) VALUES (?, ?, ?)",
                           (role_name, role_desc, role_system))
            
        # 绑定admin用户到超级管理员角色
        role_row = conn.execute("SELECT id FROM roles WHERE name = '超级管理员'").fetchone()
        if role_row:
            role_id = role_row["id"]
            user = conn.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
            if user:
                conn.execute("INSERT OR IGNORE INTO user_roles (user_id, role_id) VALUES (?, ?)", (user["id"], role_id))
        
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_models (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                provider TEXT NOT NULL,
                base_url TEXT NOT NULL,
                api_key TEXT NOT NULL,
                model_name TEXT NOT NULL,
                is_system INTEGER DEFAULT 0,
                is_enabled INTEGER DEFAULT 1,
                description TEXT,
                sort_order INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS model_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                model_id INTEGER NOT NULL,
                prompt_tokens INTEGER DEFAULT 0,
                completion_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                request_date TEXT NOT NULL,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        
        # 初始化一个默认模型（如果不存在）
        model_count = conn.execute("SELECT count(*) as cnt FROM ai_models").fetchone()["cnt"]
        if model_count == 0:
            conn.execute("""
                INSERT INTO ai_models (name, provider, base_url, api_key, model_name, is_system, description)
                VALUES ('DeepSeek R1 Distill Qwen 7B', 'AIToolCore', 'https://aigc-api.aitoolcore.com/api/v1', 'sk-aigc-92d91ded89cec21ac749538ce43ca87377241ac7', 'deepseek-r1-distill-qwen-7b', 1, 'DeepSeek R1 蒸馏版 Qwen 7B 模型')
            """)
        
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS observation_sources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                entry_url TEXT NOT NULL,
                entry_url_desc TEXT,
                headers_json TEXT,
                content_selector TEXT,
                title_selector TEXT,
                summary_selector TEXT,
                link_selector TEXT,
                date_selector TEXT,
                author_selector TEXT,
                source_selector TEXT,
                is_enabled INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS collected_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id INTEGER NOT NULL,
                title TEXT,
                content TEXT,
                summary TEXT,
                url TEXT,
                author TEXT,
                source TEXT,
                publish_date TEXT,
                collected_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime')),
                extra_info TEXT
            )
            """
        )
        # 添加 deep_status 列（兼容已有数据库）
        try:
            conn.execute("ALTER TABLE collected_data ADD COLUMN deep_status INTEGER DEFAULT 0")
        except:
            pass

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS collected_data_detail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_id INTEGER NOT NULL,
                full_content TEXT,
                keywords TEXT,
                summary_ai TEXT,
                entities_json TEXT,
                images_json TEXT,
                source_url TEXT,
                crawl_status TEXT DEFAULT 'pending',
                crawl_log TEXT,
                collected_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime')),
                FOREIGN KEY (data_id) REFERENCES collected_data(id) ON DELETE CASCADE
            )
            """
        )
        
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS api_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                url TEXT NOT NULL,
                response_format TEXT DEFAULT 'JSON',
                request_method TEXT DEFAULT 'GET',
                request_example TEXT,
                qps_limit TEXT,
                qps_description TEXT,
                remark TEXT,
                response_example TEXT,
                is_enabled INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
        
        api_count = conn.execute("SELECT count(*) as cnt FROM api_configs").fetchone()["cnt"]
        if api_count == 0:
            import json
            music_response_example = json.dumps({
                "code": 200,
                "msg": "成功",
                "data": {
                    "song": "悬溺",
                    "singer": "葛东琪",
                    "cover": "http://p1.music.126.net/CDhYcShQKH2VAMENuCxWWQ==/109951164166513349.jpg",
                    "Music": "http://music.163.com/song/media/outer/url?id=1397345903",
                    "id": 1397345903
                }
            }, ensure_ascii=False)
            conn.execute("""
                INSERT INTO api_configs (name, url, response_format, request_method, request_example, qps_description, response_example, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '随机音乐',
                'https://api.52vmy.cn/api/music/wy/rand',
                'JSON',
                'GET',
                'https://api.52vmy.cn/api/music/wy/rand',
                '每2秒最多4次 携带Token可无限制',
                music_response_example,
                1,
            ))
            conn.execute("""
                INSERT INTO api_configs (name, url, response_format, request_method, request_example, qps_description, remark, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '天气查询',
                'https://api.52vmy.cn/api/query/tian',
                'JSON',
                'GET',
                'https://api.52vmy.cn/api/query/tian?city=北京市',
                '每2秒最多4次 携带Token可无限制',
                '点击前往三日天气API',
                2,
            ))

        # 初始化/更新默认采集源（百度新闻）
        source_count = conn.execute("SELECT count(*) as cnt FROM observation_sources").fetchone()["cnt"]
        if source_count == 0:
            import json
            default_headers = {
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Cookie": "PSTM=1758550489; BIDUPSID=4FDA2BA717791E7281595A7C798CB1B6; BAIDUID=5B55E33914AD9DB6F0C802A36905C372:FG=1; MCITY=-%3A; BDUSS=ERueGM5Q3p3VzJFYWYxakNzY0lYV1VsT1FEeHgwWEZ1TC1uekZJcTZFTXdDUHRwRVFBQUFBJCQAAAAAAAAAAAEAAAAB~tOUa2tha2lkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADB702kwe9NpO; BDUSS_BFESS=ERueGM5Q3p3VzJFYWYxakNzY0lYV1VsT1FEeHgwWEZ1TC1uekZJcTZFTXdDUHRwRVFBQUFBJCQAAAAAAAAAAAEAAAAB~tOUa2tha2lkAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADB702kwe9NpO; H_PS_PSSID=63145_67721_67862_68736_69294_69372_69588_69613_69763_69799_69780_69844_69913_69905_69962_70007_70051_70092_70036_70117_70138_70143_70154_70236_70263_70242_70284_70321_70142_69917_70355_70426_70408_70448_70464_70476_70471_70479; BD_UPN=12314753; H_WISE_SIDS=63145_67721_67862_68736_69294_69372_69588_69613_69763_69799_69780_69844_69913_69905_69962_70007_70051_70092_70036_70117_70138_70143_70154_70236_70263_70242_70284_70321_70142_69917_70355_70426_70408_70448_70464_70476_70471_70479; BDORZ=B490B5EBF6F3CD402E515D22BCDA1598; BAIDUID_BFESS=5B55E33914AD9DB6F0C802A36905C372:FG=1; BA_HECTOR=0k042g042k8l8lahak84aha1a42ga11l12s9c29; ZFY=wW4HIieJra47DK8deFHGZkXIWevdLXMB9KfYI21FlwE:C; delPer=0; BD_CK_SAM=1; PSINO=6; BDRCVFR[feWj1Vr5u3D]=mk3SLVN4HKm; minjie_card=1; sugstore=1; SMARTINPUT=%5Bobject%20Object%5D; H_PS_645EC=55e2GZYZzB1Zn4i8MvD18cydJ74ii553FZhaYpZpGPKb6G7OiC724zcv%2FbY; baikeVisitId=152c6079-92f7-439c-a5f7-33e707ec1b5e; BDRCVFR[C0p6oIjvx-c]=mk3SLVN4HKm; arialoadData=false; BDSVRTM=785",
                "Host": "www.baidu.com",
                "Pragma": "no-cache",
                "Referer": "https://www.baidu.com/",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "same-origin",
                "Sec-Fetch-User": "?1",
                "Upgrade-Insecure-Requests": "1",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
                "sec-ch-ua": '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"',
                "sec-ch-ua-mobile": "?0",
                "sec-ch-ua-platform": '"Windows"',
            }
            conn.execute("""
                INSERT INTO observation_sources (name, entry_url, entry_url_desc, headers_json, content_selector, title_selector, summary_selector, link_selector, date_selector, author_selector, source_selector)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '百度新闻',
                'https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tn=news&rsv_dl=ns_pc&word={keyword}&pn={pn}',
                '百度新闻搜索结果页，{keyword}=搜索关键词占位符，{pn}=分页步进(0=第一页,10=第二页,20=第三页...)',
                json.dumps(default_headers, ensure_ascii=False),
                'div[tpl="news-normal"]',
                'h3 a, [class*="news-title"] a, a[href]',
                'span.c-color-text, .c-span-last span.c-color-text',
                'h3 a, [class*="news-title"] a',
                'span.c-color-gray2, span.c-color-gray2.c-font-normal',
                '.c-author, span[class*="author"]',
                '[class*="news-source"] span, [class*="source"] span.c-color-gray',
            ))
        else:
            # 更新已有百度新闻源的CSS选择器到最新版本
            conn.execute("""
                UPDATE observation_sources SET
                    content_selector = 'div[tpl=\"news-normal\"]',
                    title_selector = 'h3 a, [class*=\"news-title\"] a, a[href]',
                    summary_selector = 'span.c-color-text, .c-span-last span.c-color-text',
                    link_selector = 'h3 a, [class*=\"news-title\"] a',
                    date_selector = 'span.c-color-gray2, span.c-color-gray2.c-font-normal',
                    source_selector = '[class*=\"news-source\"] span, [class*=\"source\"] span.c-color-gray'
                WHERE name = '百度新闻' AND content_selector LIKE '%.result%'
            """)

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS digital_employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                alias TEXT NOT NULL UNIQUE,
                emp_type TEXT NOT NULL DEFAULT 'AI',
                description TEXT,
                model_id INTEGER,
                prompt TEXT,
                api_config_id INTEGER,
                is_enabled INTEGER DEFAULT 1,
                sort_order INTEGER DEFAULT 0,
                create_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )

        emp_count = conn.execute("SELECT count(*) as cnt FROM digital_employees").fetchone()["cnt"]
        if emp_count == 0:
            conn.execute("""
                INSERT INTO digital_employees (name, alias, emp_type, description, model_id, prompt, sort_order)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                '川小农',
                '川小农',
                'AI',
                '基于大模型的AI智能助手，可进行多轮对话、知识问答、内容创作等。通过模型引擎中的默认模型+提示词实现智能对话。',
                1,
                '你是"川小农"，一位友好、专业的AI智能助手。你的回答应该准确、有条理、易于理解。请用中文回答用户的问题。如果用户问你是谁，请介绍自己是川小农。',
                1,
            ))
            conn.execute("""
                INSERT INTO digital_employees (name, alias, emp_type, description, api_config_id, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                '天气',
                '天气',
                'api',
                '查询全国城市天气预报，包括温度、天气状况、风力等信息。通过接口管理中的天气查询API提供实时天气数据。',
                2,
                2,
            ))
            conn.execute("""
                INSERT INTO digital_employees (name, alias, emp_type, description, api_config_id, sort_order)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                '音乐',
                '音乐',
                'api',
                '随机推荐音乐，返回歌曲名称、歌手、封面及播放链接。通过接口管理中的随机音乐API提供音乐推荐服务。',
                1,
                3,
            ))

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT DEFAULT '新对话',
                model_id INTEGER,
                created_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime')),
                updated_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                content TEXT,
                created_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime')),
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            )
            """
        )

        # ========== 数字员工扩展字段 ==========
        for col, col_type in [("avatar", "TEXT"), ("trigger_words", "TEXT")]:
            try:
                conn.execute(f"ALTER TABLE digital_employees ADD COLUMN {col} {col_type}")
            except:
                pass

        # ========== 审计日志表 ==========
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                action TEXT NOT NULL,
                target_type TEXT,
                target_id INTEGER,
                detail TEXT,
                ip_address TEXT,
                created_at TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )

        # ========== 数据库配置表 ==========
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS db_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                db_type TEXT NOT NULL DEFAULT 'sqlite',
                host TEXT,
                port INTEGER DEFAULT 3306,
                database_name TEXT,
                username TEXT,
                password TEXT,
                charset TEXT DEFAULT 'utf8mb4',
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT(datetime('now','localtime')),
                updated_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )

        # ========== 任务2：IM即时通信表 ==========
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL DEFAULT 'private',
                name TEXT,
                avatar TEXT,
                created_by INTEGER NOT NULL,
                status TEXT DEFAULT 'active',
                created_at TEXT DEFAULT(datetime('now','localtime')),
                updated_at TEXT DEFAULT(datetime('now','localtime')),
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_members (
                conversation_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT DEFAULT 'member',
                nickname TEXT,
                joined_at TEXT DEFAULT(datetime('now','localtime')),
                PRIMARY KEY (conversation_id, user_id),
                FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                sender_id INTEGER NOT NULL,
                msg_type TEXT DEFAULT 'text',
                content TEXT,
                file_id INTEGER,
                reply_to_id INTEGER,
                created_at TEXT DEFAULT(datetime('now','localtime')),
                FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
                FOREIGN KEY (sender_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_contacts (
                user_id INTEGER NOT NULL,
                contact_id INTEGER NOT NULL,
                status TEXT DEFAULT 'pending',
                remark TEXT,
                created_at TEXT DEFAULT(datetime('now','localtime')),
                PRIMARY KEY (user_id, contact_id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (contact_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_name TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                file_size INTEGER,
                mime_type TEXT,
                md5_hash TEXT NOT NULL,
                ref_count INTEGER DEFAULT 1,
                uploaded_by INTEGER NOT NULL,
                created_at TEXT DEFAULT(datetime('now','localtime')),
                FOREIGN KEY (uploaded_by) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_announcements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                is_pinned INTEGER DEFAULT 0,
                created_at TEXT DEFAULT(datetime('now','localtime')),
                FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_servers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER NOT NULL,
                status TEXT DEFAULT 'offline',
                max_connections INTEGER DEFAULT 1000,
                current_connections INTEGER DEFAULT 0,
                priority INTEGER DEFAULT 0,
                created_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_tools (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                tool_type TEXT NOT NULL,
                config_json TEXT,
                is_enabled INTEGER DEFAULT 1,
                created_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS im_tool_bindings (
                tool_id INTEGER NOT NULL,
                employee_id INTEGER NOT NULL,
                PRIMARY KEY (tool_id, employee_id),
                FOREIGN KEY (tool_id) REFERENCES im_tools(id) ON DELETE CASCADE,
                FOREIGN KEY (employee_id) REFERENCES digital_employees(id) ON DELETE CASCADE
            )
            """
        )

        # ========== 任务3：智慧舆情表 ==========
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sentiment_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_type TEXT NOT NULL,
                source_id INTEGER,
                content TEXT,
                sentiment TEXT,
                risk_level TEXT,
                confidence REAL DEFAULT 0.0,
                keywords TEXT,
                entities TEXT,
                summary TEXT,
                analyzed_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sentiment_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_date TEXT NOT NULL,
                total_analyzed INTEGER DEFAULT 0,
                positive_count INTEGER DEFAULT 0,
                negative_count INTEGER DEFAULT 0,
                neutral_count INTEGER DEFAULT 0,
                high_risk_count INTEGER DEFAULT 0,
                critical_risk_count INTEGER DEFAULT 0,
                hot_keywords TEXT,
                created_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sentiment_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                report_type TEXT DEFAULT 'daily',
                date_from TEXT,
                date_to TEXT,
                content_html TEXT,
                risk_summary TEXT,
                chart_data_json TEXT,
                created_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )

        # ========== 初始化新增数字员工 ==========
        existing_aliases = {r["alias"] for r in conn.execute("SELECT alias FROM digital_employees").fetchall()}
        if "天气小助手" not in existing_aliases:
            conn.execute("""
                INSERT INTO digital_employees (name, alias, emp_type, description, api_config_id, prompt, sort_order, avatar)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '天气小助手', '天气小助手', 'api',
                '输入城市名查询天气，返回天气卡片+动态天气特效。通过接口管理中的天气查询API提供实时天气数据。',
                2,
                '你是天气查询助手。用户输入城市名，你调用天气API获取数据并以卡片形式展示。',
                4, ''
            ))
        if "毒鸡汤助手" not in existing_aliases:
            conn.execute("""
                INSERT INTO digital_employees (name, alias, emp_type, description, model_id, prompt, sort_order, avatar)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '毒鸡汤助手', '毒鸡汤助手', 'AI',
                '随机回复毒鸡汤语句，以幽默的方式让你"醍醐灌顶"。',
                1,
                '你是一个毒鸡汤大师。用户@你时，你用一句犀利、幽默、扎心的毒鸡汤回复。要求：一句话，精炼有力，不超过50字，每次回复不同。风格参考："世上无难事，只要肯放弃。"、"有时候你不努力一下，都不知道什么叫绝望。"、"你只看到别人在表面上活得春风得意，却不知道人家在背后也过得风生水起。"',
                5, ''
            ))

        # ========== 自动采集配置表 ==========
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS auto_collect_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL DEFAULT '默认任务',
                enabled INTEGER DEFAULT 0,
                source_ids TEXT,
                keywords TEXT,
                interval_minutes INTEGER DEFAULT 30,
                page_count INTEGER DEFAULT 2,
                auto_deep_collect INTEGER DEFAULT 0,
                retain_days INTEGER DEFAULT 30,
                last_run_at TEXT,
                next_run_at TEXT,
                run_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'idle',
                created_at TEXT DEFAULT(datetime('now','localtime')),
                updated_at TEXT DEFAULT(datetime('now','localtime'))
            )
            """
        )
        # 兼容已有数据库
        try:
            conn.execute("ALTER TABLE auto_collect_config ADD COLUMN status TEXT DEFAULT 'idle'")
        except:
            pass
        try:
            conn.execute("ALTER TABLE auto_collect_config ADD COLUMN updated_at TEXT DEFAULT(datetime('now','localtime'))")
        except:
            pass