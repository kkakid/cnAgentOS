import sqlite3
from app.models.db import get_connection

class RoleRepository:
    @staticmethod
    def get_roles(page: int = 1, limit: int = 20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM roles").fetchone()["cnt"]
            rows = conn.execute("SELECT * FROM roles ORDER BY id ASC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def get_all_roles():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM roles ORDER BY id ASC").fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def create_role(name: str, description: str = ""):
        try:
            with get_connection() as conn:
                conn.execute(
                    "INSERT INTO roles (name, description, is_system) VALUES (?, ?, 0)",
                    (name, description)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_role(role_id: int, name: str, description: str = ""):
        try:
            with get_connection() as conn:
                # 检查是否是系统角色
                role = conn.execute("SELECT is_system FROM roles WHERE id=?", (role_id,)).fetchone()
                if role and role["is_system"] == 1:
                    return False # 不能修改超级管理员
                conn.execute(
                    "UPDATE roles SET name=?, description=? WHERE id=?",
                    (name, description, role_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def delete_role(role_id: int):
        with get_connection() as conn:
            role = conn.execute("SELECT is_system FROM roles WHERE id=?", (role_id,)).fetchone()
            if role and role["is_system"] == 1:
                return False # 不能删除超级管理员
            conn.execute("DELETE FROM roles WHERE id=?", (role_id,))
            conn.execute("DELETE FROM role_functions WHERE role_id=?", (role_id,))
            conn.execute("DELETE FROM user_roles WHERE role_id=?", (role_id,))
            return True

    @staticmethod
    def get_role_functions(role_id: int):
        with get_connection() as conn:
            rows = conn.execute("SELECT function_id FROM role_functions WHERE role_id=?", (role_id,)).fetchall()
            return [row["function_id"] for row in rows]

    @staticmethod
    def update_role_functions(role_id: int, function_ids: list):
        with get_connection() as conn:
            role = conn.execute("SELECT is_system FROM roles WHERE id=?", (role_id,)).fetchone()
            if role and role["is_system"] == 1:
                return False # 超级管理员拥有所有权限，不需要修改
            
            # 清除旧权限
            conn.execute("DELETE FROM role_functions WHERE role_id=?", (role_id,))
            # 插入新权限
            for func_id in function_ids:
                conn.execute("INSERT INTO role_functions (role_id, function_id) VALUES (?, ?)", (role_id, func_id))
            return True
