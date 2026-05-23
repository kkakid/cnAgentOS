from app.models.db import get_connection

with get_connection() as conn:
    count = conn.execute("SELECT count(*) as cnt FROM functions").fetchone()["cnt"]
    if count == 0:
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (1, 0, '系统管理', '', 'fas fa-cogs', 10)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (2, 1, '用户管理', '/users', 'fas fa-users', 1)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (3, 1, '角色管理', '/roles', 'fas fa-user-shield', 2)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (4, 1, '功能管理', '/functions', 'fas fa-list', 3)")
        print('Default functions inserted')
    else:
        print('Functions already exist')
