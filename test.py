from app.models.db import init_db
from  app.models.user import UserRepository

init_db()
# print()
print("条件查询：" ,UserRepository.get_user_by_username())
print("登录验证：" ,UserRepository.vertify_user("admin" , "123456"))