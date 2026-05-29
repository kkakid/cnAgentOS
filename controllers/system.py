import json
import tornado.web
from app.controllers.base import BaseHandler
from app.models.db import get_connection


class DbConfigPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("db_config.html")


class DbConfigApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        with get_connection() as conn:
            row = conn.execute(
                "SELECT * FROM db_config WHERE is_active=1 ORDER BY id DESC LIMIT 1"
            ).fetchone()
            config = dict(row) if row else {"db_type": "sqlite"}
            if "password" in config and config["password"]:
                config["password"] = "****" + config["password"][-4:] if len(config["password"]) > 4 else "****"
        self.write({"code": 0, "data": config})

    @tornado.web.authenticated
    def post(self):
        action = self.get_argument("action", "save")
        if action == "test":
            db_type = self.get_argument("db_type", "mysql")
            host = self.get_argument("host", "").strip() or "127.0.0.1"
            port = int(self.get_argument("port", 3306))
            username = self.get_argument("username", "").strip() or "root"
            password = self.get_argument("password", "")
            database_name = self.get_argument("database_name", "").strip() or "cnagentos"
            charset = self.get_argument("charset", "").strip() or "utf8mb4"

            if db_type == "sqlite":
                self.write({"code": 0, "msg": "SQLite 连接正常（本地文件数据库）"})
                return

            try:
                import pymysql
                conn = pymysql.connect(
                    host=host, port=port, user=username,
                    password=password, database=database_name,
                    charset=charset, connect_timeout=5
                )
                conn.close()
                self.write({"code": 0, "msg": "MySQL 连接测试成功"})
            except ImportError:
                self.write({"code": 1, "msg": "pymysql 未安装，请执行: pip install pymysql"})
            except Exception as e:
                self.write({"code": 1, "msg": f"MySQL 连接失败: {str(e)}"})
            return

        if action == "switch":
            db_type = self.get_argument("db_type", "sqlite")
            with get_connection() as conn:
                conn.execute("UPDATE db_config SET is_active=0")
                conn.execute(
                    "INSERT INTO db_config (db_type, is_active) VALUES (?, 1)",
                    (db_type,)
                )
            self.write({"code": 0, "msg": f"已切换到 {db_type.upper()}，请重启服务生效"})
            return

        if action == "save":
            db_type = self.get_argument("db_type", "sqlite")
            host = self.get_argument("host", "")
            port = int(self.get_argument("port", 3306))
            database_name = self.get_argument("database_name", "")
            username = self.get_argument("username", "")
            password = self.get_argument("password", "")
            charset = self.get_argument("charset", "utf8mb4")

            with get_connection() as conn:
                conn.execute("UPDATE db_config SET is_active=0")
                conn.execute(
                    """INSERT INTO db_config
                       (db_type, host, port, database_name, username, password, charset, is_active)
                       VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                    (db_type, host, port, database_name, username, password, charset)
                )
            self.write({"code": 0, "msg": "配置保存成功"})
            return

        if action == "migrate":
            self._migrate_sqlite_to_mysql()

    def _migrate_sqlite_to_mysql(self):
        host = self.get_argument("host", "127.0.0.1")
        port = int(self.get_argument("port", 3306))
        username = self.get_argument("username", "root")
        password = self.get_argument("password", "")
        database_name = self.get_argument("database_name", "cnagentos")
        charset = self.get_argument("charset", "utf8mb4")

        try:
            import pymysql
            mysql_conn = pymysql.connect(
                host=host, port=port, user=username,
                password=password, database=database_name,
                charset=charset
            )
        except ImportError:
            self.write({"code": 1, "msg": "pymysql 未安装，请执行: pip install pymysql"})
            return
        except Exception as e:
            self.write({"code": 1, "msg": f"MySQL 连接失败: {str(e)}"})
            return

        try:
            tables = [
                "users", "roles", "functions", "role_functions", "user_roles",
                "ai_models", "model_tokens", "observation_sources", "collected_data",
                "collected_data_detail", "api_configs", "digital_employees",
                "conversations", "messages", "audit_logs", "db_config",
                "im_conversations", "im_members", "im_messages", "im_contacts",
                "im_files", "im_announcements", "im_servers", "im_tools",
                "im_tool_bindings", "sentiment_results", "sentiment_snapshots",
                "sentiment_reports"
            ]
            total_rows = 0
            with get_connection() as sqlite_conn:
                with mysql_conn.cursor() as mysql_cursor:
                    for table in tables:
                        try:
                            rows = sqlite_conn.execute(
                                f"SELECT * FROM {table}"
                            ).fetchall()
                        except Exception:
                            continue
                        if not rows:
                            continue
                        columns = [desc[0] for desc in sqlite_conn.execute(
                            f"SELECT * FROM {table} LIMIT 0"
                        ).description]
                        col_str = ", ".join([f"`{c}`" for c in columns])
                        placeholders = ", ".join(["%s"] * len(columns))
                        insert_sql = f"REPLACE INTO `{table}` ({col_str}) VALUES ({placeholders})"
                        for row in rows:
                            values = [
                                int(v) if isinstance(v, bool) else
                                None if v is None else
                                str(v) if not isinstance(v, (int, float)) else v
                                for v in row
                            ]
                            try:
                                mysql_cursor.execute(insert_sql, values)
                                total_rows += 1
                            except Exception:
                                pass
                    mysql_conn.commit()
            mysql_conn.close()
            self.write({"code": 0, "msg": f"迁移完成，共迁移 {total_rows} 条数据"})
        except Exception as e:
            self.write({"code": 1, "msg": f"迁移失败: {str(e)}"})


class AuditLogPageHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        self.render("audit_log.html")


class AuditLogApiHandler(BaseHandler):
    @tornado.web.authenticated
    def get(self):
        page = int(self.get_argument("page", 1))
        limit = int(self.get_argument("limit", 20))
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM audit_logs").fetchone()["cnt"]
            rows = conn.execute(
                "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ? OFFSET ?",
                (limit, offset)
            ).fetchall()
        self.write({"code": 0, "msg": "", "count": total, "data": [dict(r) for r in rows]})


def log_audit(username, action, target_type=None, target_id=None, detail=None, ip_address=None):
    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO audit_logs (username, action, target_type, target_id, detail, ip_address)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, action, target_type, target_id, detail, ip_address)
            )
    except Exception:
        pass
