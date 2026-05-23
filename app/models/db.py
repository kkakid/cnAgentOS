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
                VALUES ('deepseek-r1-distill-qwen-7b', 'AIToolCore', 'https://aigc-api.aitoolcore.com/api/v1', 'sk-aigc-92d91ded89cec21ac749538ce43ca87377241ac7', 'deepseek-r1-distill-qwen-7b', 1, 'deepseek-r1-distill-qwen-7b')
            """)