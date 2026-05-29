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

        # 数字员工管理模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (13, 0, '数字员工', '', 'fas fa-user-astronaut', 50)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (14, 13, '员工列表', '/digital_employees', 'fas fa-list', 1)")

        # 即时通信管理模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (15, 0, '即时通信管理', '', 'fas fa-comments', 60)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (16, 15, '群聊管理', '/admin/im/groups', 'fas fa-users', 1)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (17, 15, '文件管理', '/admin/im/files', 'fas fa-file', 2)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (18, 15, '服务器管理', '/admin/im/servers', 'fas fa-server', 3)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (19, 15, '工具管理', '/admin/im/tools', 'fas fa-wrench', 4)")

        # 智慧舆情模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (20, 0, '智慧舆情', '/sentiment', 'fas fa-globe', 70)")

        # 手势控制模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (23, 0, '手势控制', '/gesture', 'fas fa-hand-paper', 80)")

        # 天气特效模块
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (24, 0, '天气特效', '/weather_effect', 'fas fa-cloud-sun', 90)")

        # 自动采集模块（智能瞭望子菜单）
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (25, 5, '自动采集', '/auto_collect', 'fas fa-robot', 4)")

        # 系统设置扩展
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (21, 1, '数据库配置', '/admin/db_config', 'fas fa-database', 90)")
        conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (22, 1, '操作日志', '/admin/audit_logs', 'fas fa-history', 91)")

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
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (13, 0, '数字员工', '', 'fas fa-user-astronaut', 50)")
        if 14 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (14, 13, '员工列表', '/digital_employees', 'fas fa-list', 1)")
        if 15 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (15, 0, '即时通信管理', '', 'fas fa-comments', 60)")
        if 16 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (16, 15, '群聊管理', '/admin/im/groups', 'fas fa-users', 1)")
        if 17 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (17, 15, '文件管理', '/admin/im/files', 'fas fa-file', 2)")
        if 18 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (18, 15, '服务器管理', '/admin/im/servers', 'fas fa-server', 3)")
        if 19 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (19, 15, '工具管理', '/admin/im/tools', 'fas fa-wrench', 4)")
        if 20 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (20, 0, '智慧舆情', '/sentiment', 'fas fa-globe', 70)")
        if 21 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (21, 1, '数据库配置', '/admin/db_config', 'fas fa-database', 90)")
        if 22 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (22, 1, '操作日志', '/admin/audit_logs', 'fas fa-history', 91)")
        if 23 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (23, 0, '手势控制', '/gesture', 'fas fa-hand-paper', 80)")
        if 24 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (24, 0, '天气特效', '/weather_effect', 'fas fa-cloud-sun', 90)")
        if 25 not in existing:
            conn.execute("INSERT INTO functions (id, parent_id, name, url, icon, sort_order) VALUES (25, 5, '自动采集', '/auto_collect', 'fas fa-robot', 4)")
        else:
            conn.execute("UPDATE functions SET parent_id=5, url='/auto_collect', sort_order=4 WHERE id=25")

        # 绑定超级管理员角色到所有功能
        role_row = conn.execute("SELECT id FROM roles WHERE name = '超级管理员'").fetchone()
        if role_row:
            role_id = role_row["id"]
            funcs = conn.execute("SELECT id FROM functions").fetchall()
            for func in funcs:
                conn.execute("INSERT OR IGNORE INTO role_functions (role_id, function_id) VALUES (?, ?)", (role_id, func["id"]))

        print('Functions updated with watchtower module')
