# 数据库连接与建表
import os
import sqlite3

def _project_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__),os.pardir,os.pardir))

DB_PATH = os.path.join(_project_root(),"database","app.db")

def get_connection():
    os.makedirs(os.path.dirname(DB_PATH),exist_ok=True)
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
                create_ata TEXT NOT NULL DEFAULT(datetime('now', 'localtime'))
            )
            """
        )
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
        
        # 初始化超级管理员角色
        role = conn.execute("SELECT id FROM roles WHERE name = '超级管理员'").fetchone()
        if not role:
            conn.execute("INSERT INTO roles (name, description, is_system) VALUES ('超级管理员', '系统默认超级管理员，拥有所有权限', 1)")
            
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
        
        # 初始化一个默认采集源（百度新闻）
        source_count = conn.execute("SELECT count(*) as cnt FROM observation_sources").fetchone()["cnt"]
        if source_count == 0:
            import json
            default_headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9",
                "Accept-Encoding": "gzip, deflate, br, zstd",
                "Connection": "keep-alive",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
                "Referer": "https://www.baidu.com/"
            }
            conn.execute("""
                INSERT INTO observation_sources (name, entry_url, entry_url_desc, headers_json, content_selector, title_selector, summary_selector, link_selector, date_selector, author_selector, source_selector)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                '百度新闻',
                'https://www.baidu.com/s?rtt=1&bsst=1&cl=2&tn=news&rsv_dl=ns_pc&word={keyword}&pn={pn}',
                '百度新闻搜索结果页，{keyword}=搜索关键词占位符，{pn}=分页步进(0=第一页,10=第二页,20=第三页...)',
                json.dumps(default_headers, ensure_ascii=False),
                '.result, .result-op, .c-container',
                '.c-title a, h3 a, .news-title a',
                '.c-summary, .c-abstract, .content_abstract',
                '.c-title a, h3 a',
                'span.c-color-gray2, .c-author span, span[class*="time"]',
                '.c-author, span[class*="author"]',
                '.c-source, span[class*="source"]',
            ))