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