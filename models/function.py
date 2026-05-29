import sqlite3
from app.models.db import get_connection

class FunctionRepository:
    @staticmethod
    def get_all_functions():
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM functions ORDER BY sort_order ASC, id ASC").fetchall()
            return [dict(row) for row in rows]
            
    @staticmethod
    def create_function(name: str, parent_id: int = 0, url: str = "", icon: str = "", sort_order: int = 0):
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO functions (name, parent_id, url, icon, sort_order) VALUES (?, ?, ?, ?, ?)",
                (name, parent_id, url, icon, sort_order)
            )
            return True

    @staticmethod
    def update_function(func_id: int, name: str, parent_id: int = 0, url: str = "", icon: str = "", sort_order: int = 0):
        with get_connection() as conn:
            conn.execute(
                "UPDATE functions SET name=?, parent_id=?, url=?, icon=?, sort_order=? WHERE id=?",
                (name, parent_id, url, icon, sort_order, func_id)
            )
            return True

    @staticmethod
    def delete_function(func_id: int):
        with get_connection() as conn:
            # 删除本身
            conn.execute("DELETE FROM functions WHERE id=?", (func_id,))
            # 删除子菜单
            conn.execute("DELETE FROM functions WHERE parent_id=?", (func_id,))
            # 删除关联权限
            conn.execute("DELETE FROM role_functions WHERE function_id=?", (func_id,))
            return True
