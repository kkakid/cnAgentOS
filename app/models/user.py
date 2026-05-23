import hashlib
import secrets
import sqlite3

from app.models.db import get_connection

# 密码加密方法
def _hash_password(password:str , salt:bytes):
    dk = hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),salt,100_000)
    return dk.hex()

# 用户对象类
class UserRepository:
    # 创建用户方法
    @staticmethod
    def create_user(username:str ,password:str) -> bool:
        salt = secrets.token_bytes(16)
        password_hash = _hash_password(password , salt)
        
        try:
            with get_connection() as conn:
                conn.execute("insert into users(username , password_hash,salt) values(?,?,?)",(username,password_hash,salt.hex()),)
            return True
        except sqlite3.IntegrityError:
            return False
    
    # 通过用户名检索用户信息方法
    @staticmethod
    def get_user_by_username(username : str ):
        with get_connection() as conn:
            row = conn.execute("select id , username ,password_hash,salt from users where username = ? " , (username , )).fetchone()
        return row
   
    # 验证用户名和密码的方法 
    @staticmethod
    def vertify_user(username : str , password : str) -> bool:
        row = UserRepository.get_user_by_username(username)
        if not row:
            return False
        
        salt = bytes.fromhex(row["salt"])
        return _hash_password(password , salt) == row["password_hash"]

    # 获取用户列表（带分页）
    @staticmethod
    def get_users(page: int = 1, limit: int = 20):
        offset = (page - 1) * limit
        with get_connection() as conn:
            total = conn.execute("select count(*) as cnt from users").fetchone()["cnt"]
            rows = conn.execute('''
                select u.id, u.username, u.create_ata, 
                       group_concat(r.name) as role_names,
                       group_concat(r.id) as role_ids
                from users u
                left join user_roles ur on u.id = ur.user_id
                left join roles r on ur.role_id = r.id
                group by u.id
                order by u.id desc
                limit ? offset ?
            ''', (limit, offset)).fetchall()
            result = []
            for row in rows:
                d = dict(row)
                d['role_names'] = d['role_names'] or '无'
                d['role_ids'] = d['role_ids'] or ''
                result.append(d)
            return total, result
            
    # 获取用户角色
    @staticmethod
    def get_user_roles(user_id: int):
        with get_connection() as conn:
            rows = conn.execute("select role_id from user_roles where user_id=?", (user_id,)).fetchall()
            return [row["role_id"] for row in rows]
            
    # 设置用户角色
    @staticmethod
    def set_user_roles(user_id: int, role_ids: list):
        with get_connection() as conn:
            # 检查是否是admin用户
            user = conn.execute("select username from users where id=?", (user_id,)).fetchone()
            if user and user["username"] == "admin":
                return False  # admin用户不能修改角色
            conn.execute("delete from user_roles where user_id=?", (user_id,))
            for role_id in role_ids:
                conn.execute("insert into user_roles (user_id, role_id) values (?, ?)", (user_id, role_id))
            return True
            
    # 删除用户
    @staticmethod
    def delete_user(user_id: int):
        with get_connection() as conn:
            conn.execute("delete from users where id = ?", (user_id,))
            return True
            
    # 批量删除用户
    @staticmethod
    def batch_delete_users(user_ids: list):
        if not user_ids: return True
        placeholders = ','.join(['?'] * len(user_ids))
        with get_connection() as conn:
            conn.execute(f"delete from users where id in ({placeholders})", user_ids)
            return True
            
    # 修改用户
    @staticmethod
    def update_user(user_id: int, username: str, password: str = None):
        try:
            with get_connection() as conn:
                # 检查是否是admin用户
                user = conn.execute("select username from users where id=?", (user_id,)).fetchone()
                if user and user["username"] == "admin":
                    # admin用户只能改密码，不能改用户名
                    if username and username != "admin":
                        return False
                    if not password:
                        return False  # admin用户如果没提供密码，则视为无效操作
                
                if password:
                    salt = secrets.token_bytes(16)
                    password_hash = _hash_password(password, salt)
                    conn.execute("update users set username = ?, password_hash = ?, salt = ? where id = ?", (username, password_hash, salt.hex(), user_id))
                else:
                    conn.execute("update users set username = ? where id = ?", (username, user_id))
            return True
        except sqlite3.IntegrityError:
            return False

    # 检查用户是否可以删除
    @staticmethod
    def is_deletable(user_id: int):
        with get_connection() as conn:
            user = conn.execute("select username from users where id=?", (user_id,)).fetchone()
            if user and user["username"] == "admin":
                return False
            return True