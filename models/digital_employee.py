import sqlite3
from app.models.db import get_connection


class DigitalEmployeeRepository:
    @staticmethod
    def get_employees(page=1, limit=20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("SELECT count(*) as cnt FROM digital_employees").fetchone()["cnt"]
            rows = conn.execute(
                """SELECT de.*, am.name as model_name, ac.name as api_config_name
                   FROM digital_employees de
                   LEFT JOIN ai_models am ON de.model_id = am.id
                   LEFT JOIN api_configs ac ON de.api_config_id = ac.id
                   ORDER BY de.sort_order ASC, de.id ASC LIMIT ? OFFSET ?""",
                (limit, offset)
            ).fetchall()
            return total, [dict(row) for row in rows]

    @staticmethod
    def get_all_enabled():
        with get_connection() as conn:
            rows = conn.execute(
                """SELECT de.*, am.name as model_name, ac.name as api_config_name,
                          am.base_url, am.api_key, am.model_name as ai_model_name,
                          ac.url as api_url, ac.request_method as api_method
                   FROM digital_employees de
                   LEFT JOIN ai_models am ON de.model_id = am.id
                   LEFT JOIN api_configs ac ON de.api_config_id = ac.id
                   WHERE de.is_enabled = 1
                   ORDER BY de.sort_order ASC, de.id ASC"""
            ).fetchall()
            return [dict(row) for row in rows]

    @staticmethod
    def get_employee_by_id(employee_id):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT de.*, am.name as model_name, am.base_url, am.api_key,
                          am.model_name as ai_model_name,
                          ac.name as api_config_name, ac.url as api_url,
                          ac.request_method as api_method
                   FROM digital_employees de
                   LEFT JOIN ai_models am ON de.model_id = am.id
                   LEFT JOIN api_configs ac ON de.api_config_id = ac.id
                   WHERE de.id = ?""",
                (employee_id,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def get_employee_by_alias(alias):
        with get_connection() as conn:
            row = conn.execute(
                """SELECT de.*, am.name as model_name, am.base_url, am.api_key,
                          am.model_name as ai_model_name,
                          ac.name as api_config_name, ac.url as api_url,
                          ac.request_method as api_method
                   FROM digital_employees de
                   LEFT JOIN ai_models am ON de.model_id = am.id
                   LEFT JOIN api_configs ac ON de.api_config_id = ac.id
                   WHERE de.alias = ? AND de.is_enabled = 1""",
                (alias,)
            ).fetchone()
            return dict(row) if row else None

    @staticmethod
    def create_employee(name, alias, emp_type, description="", model_id=None,
                        prompt="", api_config_id=None, sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """INSERT INTO digital_employees
                       (name, alias, emp_type, description, model_id, prompt, api_config_id, sort_order)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (name, alias, emp_type, description, model_id, prompt, api_config_id, sort_order)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def update_employee(employee_id, name, alias, emp_type, description="",
                        model_id=None, prompt="", api_config_id=None, sort_order=0):
        try:
            with get_connection() as conn:
                conn.execute(
                    """UPDATE digital_employees SET name=?, alias=?, emp_type=?,
                       description=?, model_id=?, prompt=?, api_config_id=?, sort_order=?
                       WHERE id=?""",
                    (name, alias, emp_type, description, model_id, prompt, api_config_id, sort_order, employee_id)
                )
            return True
        except sqlite3.IntegrityError:
            return False

    @staticmethod
    def toggle_enabled(employee_id):
        with get_connection() as conn:
            row = conn.execute("SELECT is_enabled FROM digital_employees WHERE id=?", (employee_id,)).fetchone()
            new_status = 0 if row["is_enabled"] == 1 else 1
            conn.execute("UPDATE digital_employees SET is_enabled=? WHERE id=?", (new_status, employee_id))
            return new_status

    @staticmethod
    def delete_employee(employee_id):
        with get_connection() as conn:
            conn.execute("DELETE FROM digital_employees WHERE id=?", (employee_id,))
            return True
