from app.models.db import init_db, get_connection
from app.models.user import UserRepository

init_db()

# 检查admin用户是否已存在
existing = UserRepository.get_user_by_username("admin")
if existing:
    print("admin用户已存在，更新密码为 admin123")
    UserRepository.update_user(existing["id"], "admin", "admin123")
else:
    success = UserRepository.create_user("admin", "admin123")
    if success:
        print("admin用户创建成功，密码: admin123")
    else:
        print("admin用户创建失败")

# 验证结果
print("用户信息:", UserRepository.get_user_by_username("admin"))
print("登录验证:", UserRepository.vertify_user("admin", "admin123"))
