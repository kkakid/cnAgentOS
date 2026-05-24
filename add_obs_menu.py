from app.models.db import get_connection

with get_connection() as conn:
    # 检查是否已有瞭望管理菜单
    obs = conn.execute("SELECT id FROM functions WHERE name='瞭望管理'").fetchone()
    if obs:
        obs_id = obs['id']
        # 确保瞭望管理是顶级菜单
        conn.execute("UPDATE functions SET parent_id=0 WHERE id=?", (obs_id,))
        print(f"瞭望管理已存在, ID={obs_id}, 已确保为顶级菜单")
    else:
        # 作为顶级菜单
        conn.execute(
            "INSERT INTO functions (parent_id, name, url, icon, sort_order) VALUES (0, '瞭望管理', '', 'fas fa-satellite', 5)"
        )
        obs_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        print(f"已添加瞭望管理菜单, ID={obs_id}, 顶级菜单")

    # 检查并添加子菜单
    sub_menus = [
        ('采集控制台', '/collect', 'fas fa-search', 1),
        ('数据源管理', '/observation_sources', 'fas fa-sliders-h', 2),
        ('数据仓库', '/data_warehouse', 'fas fa-database', 3),
    ]
    
    for name, url, icon, sort in sub_menus:
        exists = conn.execute("SELECT id FROM functions WHERE name=?", (name,)).fetchone()
        if not exists:
            conn.execute(
                "INSERT INTO functions (parent_id, name, url, icon, sort_order) VALUES (?, ?, ?, ?, ?)",
                (obs_id, name, url, icon, sort)
            )
            print(f"  已添加子菜单: {name} -> {url}")
        else:
            print(f"  子菜单已存在: {name}")

    print("\n菜单添加完成！请刷新页面查看。")
