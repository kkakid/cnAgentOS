from app.models.db import get_connection

with get_connection() as conn:
    count = conn.execute("SELECT count(*) as cnt FROM functions WHERE name = '模型引擎'").fetchone()["cnt"]
    if count == 0:
        parent = conn.execute("SELECT id FROM functions WHERE name = '系统管理'").fetchone()
        if parent:
            conn.execute("INSERT INTO functions (parent_id, name, url, icon, sort_order) VALUES (?, '模型引擎', '/models', 'fas fa-brain', 4)", (parent["id"],))
            print("Model engine function added")
        else:
            print("Parent function not found")
    else:
        print("Model engine function already exists")
