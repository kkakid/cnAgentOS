-- 成员D 提交给成员A 的建表 SQL
-- IM核心功能所需的5张表

CREATE TABLE IF NOT EXISTS im_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL DEFAULT 'private',
    name TEXT,
    avatar TEXT,
    created_by INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT(datetime('now','localtime')),
    updated_at TEXT NOT NULL DEFAULT(datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS im_members (
    conversation_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    role TEXT DEFAULT 'member',
    joined_at TEXT NOT NULL DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (conversation_id, user_id)
);

CREATE TABLE IF NOT EXISTS im_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    msg_type TEXT DEFAULT 'text',
    content TEXT,
    file_id INTEGER,
    created_at TEXT NOT NULL DEFAULT(datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS im_contacts (
    user_id INTEGER NOT NULL,
    contact_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending',
    remark TEXT,
    created_at TEXT NOT NULL DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (user_id, contact_id)
);

CREATE TABLE IF NOT EXISTS im_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    md5_hash TEXT,
    uploaded_by INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT(datetime('now','localtime'))
);
