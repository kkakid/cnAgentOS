from app.models.db import get_connection

with get_connection() as conn:
    count = conn.execute("SELECT count(*) as cnt FROM functions").fetchone()["cnt"]
    if count == 0:
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (1, 0, '系统管理', '', 'fas fa-cogs', 10)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (2, 1, '用户管理', '/users', 'fas fa-users', 1)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (3, 1, '角色管理', '/roles', 'fas fa-user-shield', 2)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (4, 1, '功能管理', '/functions', 'fas fa-list', 3)")

        # 智能瞭望模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (5, 0, '智能瞭望', '', 'fas fa-satellite-dish', 20)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (6, 5, '瞭望采集', '/collect', 'fas fa-search', 1)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (7, 5, '数据源管理', '/observation_sources', 'fas fa-cog', 2)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (8, 5, '数据仓库', '/data_warehouse', 'fas fa-database', 3)")

        # AI模型引擎模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (9, 0, '模型引擎', '', 'fas fa-robot', 30)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (10, 9, '模型管理', '/models', 'fas fa-microchip', 1)")

        # 接口管理模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (11, 0, '接口管理', '', 'fas fa-plug', 40)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (12, 11, '接口服务', '/api_configs', 'fas fa-cog', 1)")

        # 数字员工模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (13, 0, '数字员工', '', 'fas fa-user-tie', 50)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (14, 13, '员工管理', '/digital_employees', 'fas fa-users-cog', 1)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (15, 13, '员工对话', '/employee_chat', 'fas fa-comments', 2)")

        # 绑定超级管理员角色到所有功能
        role_row = conn.execute("SELECT id FROM roles WHERE name = '超级管理员'").fetchone()
        if role_row:
            role_id = role_row["id"]
            funcs = conn.execute("SELECT id FROM functions").fetchall()
            for func in funcs:
                conn.execute("INSERT OR IGNORE INTO role_functions (role_id, function_id) VALUES (?, ?)", (role_id, func["id"]))

        print('Default functions inserted with watchtower module')
    else:
        # 增量更新：确保智能瞭望菜单存在
        existing = {row["id"] for row in conn.execute("SELECT id FROM functions").fetchall()}
        if 5 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (5, 0, '智能瞭望', '', 'fas fa-satellite-dish', 20)")
        if 6 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (6, 5, '瞭望采集', '/collect', 'fas fa-search', 1)")
        if 7 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (7, 5, '数据源管理', '/observation_sources', 'fas fa-cog', 2)")
        if 8 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (8, 5, '数据仓库', '/data_warehouse', 'fas fa-database', 3)")
        if 9 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (9, 0, '模型引擎', '', 'fas fa-robot', 30)")
        if 10 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (10, 9, '模型管理', '/models', 'fas fa-microchip', 1)")
        if 11 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (11, 0, '接口管理', '', 'fas fa-plug', 40)")
        if 12 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (12, 11, '接口服务', '/api_configs', 'fas fa-cog', 1)")
        if 13 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (13, 0, '数字员工', '', 'fas fa-user-tie', 50)")
        if 14 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (14, 13, '员工管理', '/digital_employees', 'fas fa-users-cog', 1)")
        if 15 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (15, 13, '员工对话', '/employee_chat', 'fas fa-comments', 2)")

        # 绑定超级管理员角色到所有功能
        role_row = conn.execute("SELECT id FROM roles WHERE name = '超级管理员'").fetchone()
        if role_row:
            role_id = role_row["id"]
            funcs = conn.execute("SELECT id FROM functions").fetchall()
            for func in funcs:
                conn.execute("INSERT OR IGNORE INTO role_functions (role_id, function_id) VALUES (?, ?)", (role_id, func["id"]))

        print('Functions updated with watchtower module')
