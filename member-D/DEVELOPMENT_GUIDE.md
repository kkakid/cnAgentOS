# 智能瞭望与智能问数系统 — 模块开发任务指导书

> **文档性质**：可直接落地执行的系统模块开发任务指导书
> **适用对象**：开发团队全体成员
> **最后更新**：2026-05-28
> **前置阅读**：[task.md](./task.md) | [module-assignment.md](./module-assignment.md)

---

## 一、项目概述

### 1.1 项目背景

本项目为"基于AI的智能瞭望与智能问数系统"，以 Tornado + SQLite + Layui 技术栈构建。系统已具备用户认证（登录/注册/退出）、RBAC权限管理（用户/角色/菜单）、AI模型引擎（模型配置/Token统计/流式对话）、智能瞭望（数据源管理/百度新闻采集/AI深度分析）、数字员工（AI型/API型对话）、智能问数（流式AI对话/会话管理/多轮记忆）等基础功能。

在此基础上，本次迭代需完成5个团队任务：基础系统功能复刻、仿微信智能即时通信子系统、智慧舆情功能、视觉/语音功能增强、多数据库支持与切换。

### 1.2 现有系统架构速览

| 维度 | 现状 |
|------|------|
| **Web框架** | Tornado 6.5.5，端口 10086 |
| **数据库** | SQLite（`database/app.db`），原始 SQL（无 ORM），`sqlite3.Row` 行工厂 |
| **数据访问** | 仓库模式（Repository），各 Model 文件内静态方法 |
| **认证** | Secure Cookie（`set_secure_cookie` / `get_secure_cookie`） |
| **前端管理后台** | Layui 2.x（表格/表单/弹窗/分页/导航树），iframe 布局 |
| **前端用户侧** | 自定义 CSS + 原生 JS（SSE 流式解析、Markdown 渲染） |
| **AI调用** | `httpx` 异步 HTTP → OpenAI 兼容 API → SSE 流式响应 |
| **密码安全** | PBKDF2-HMAC-SHA256，100,000轮迭代 + 16字节随机盐 |
| **XSRF防护** | 全局启用 `xsrf_cookies = True` |
| **控制器继承链** | `tornado.web.RequestHandler` → `BaseHandler`（认证） → 业务 Handler |

### 1.3 技术约束（必须遵守）

1. **不得引入 ORM 框架** —— 所有数据库操作继续使用原始 SQL，保持与现有代码风格一致
2. **不得更换前端框架** —— 管理后台继续使用 Layui，用户侧可自定义 CSS/JS
3. **不得改变认证机制** —— 继续使用 Tornado Secure Cookie，不引入 JWT/OAuth
4. **不得改变路由注册方式** —— 所有路由在 `app.py` 的 `make_app()` 中集中注册
5. **不得改变数据库初始化模式** —— 所有建表 DDL 在 `app/models/db.py` 的 `init_db()` 中统一管理
6. **新增控制器继承 `BaseHandler`** —— 需要登录保护的使用 `@tornado.web.authenticated`
7. **API 响应格式统一** —— Layui 表格数据返回 `{code: 0, msg: "", count: N, data: [...]}`

### 1.4 冲突热点文件管理

以下文件由**架构负责人（成员A）独占维护**，其他成员只提交变更清单：

| 冲突热点文件 | 原因 |
|-------------|------|
| `app.py` | 路由注册中心 |
| `app/models/db.py` | 数据库建表中心 |
| `app/templates/index.html` | 侧边栏菜单 |
| `app/templates/base.html` | 全局布局 + 公共 JS/CSS |

---

## 二、任务分解总表

### 2.1 任务-分值-工期矩阵

| 团队任务 | 分值 | 预估总工时（人天） | 优先级 | 难度 |
|---------|------|-------------------|--------|------|
| 任务1：基础系统功能复刻 | 20分 | 6-8 | P0（最高） | ★★☆ |
| 任务2：仿微信智能即时通信子系统 | 30分 | 18-22 | P0（最高） | ★★★★ |
| 任务3：智慧舆情功能实现 | 20分 | 10-12 | P1（高） | ★★★ |
| 任务4：视觉/语音功能增强 | 20分 | 8-10 | P1（高） | ★★★ |
| 任务5：多数据库支持与切换 | 10分 | 4-6 | P2（中） | ★★★ |

### 2.2 模块依赖关系图

```
任务1（基础复刻/Bug修复）
  └──→ 任务2（IM通信子系统）
  │     ├──→ 任务3（舆情分析 ─ 依赖IM聊天数据 + 瞭望数据）
  │     └──→ 任务4（语音播报/天气特效 ─ 依赖IM消息通道 + 天气助手）
  └──→ 任务5（多数据库 ─ 依赖任务1中db.py重构）
```

### 2.3 全局开发阶段

| 阶段 | 时间 | 核心目标 | 里程碑 |
|------|------|---------|--------|
| **Phase 0：基础对齐** | 第1-2天 | Bug修复、建表SQL汇总、接口约定 | 所有表创建完毕，app.py 路由集成完毕 |
| **Phase 1：核心开发** | 第3-6天 | IM核心、数字员工、数据库适配器 | IM私聊/群聊消息可收发 |
| **Phase 2：高级功能** | 第7-9天 | 舆情大屏、手势/语音、自动化 | 所有功能模块开发完毕 |
| **Phase 3：集成联调** | 第10-11天 | 跨模块联调、Bug修复、风格去AI化 | 全部接口调通 |
| **Phase 4：测试交付** | 第12-13天 | 集成测试、文档、演示准备 | 系统可演示 |

---

## 三、任务1：基础系统功能复刻（20分）

### 3.1 任务目标

确保现有所有功能模块完整、稳定、安全，达到产品化交付标准。修复已知 Bug，补齐缺失功能（注册页面），完善系统安全配置。

### 3.2 子任务分解

#### 1-A：已知 Bug 修复（预估2人天）

| # | 子任务 | 文件 | 描述 | 验收标准 | 预估工时 |
|---|--------|------|------|---------|---------|
| 1.1 | 修复登录401状态码 | `app/controllers/auth.py` | `LoginHandler.post()` 验证成功后返回401而非重定向 | 登录成功后正确跳转到首页 | 0.5h |
| 1.2 | 修复字段拼写错误 | `app/models/db.py`, `app/models/user.py` | `create_ata` → `create_at`，`vertify_user` → `verify_user`，`IntegityError` → `IntegrityError` | 全局搜索无残留拼写错误 | 0.5h |
| 1.3 | 更换 cookie_secret | `app.py` | 将演示密钥替换为 `secrets.token_hex(32)` 生成的随机密钥，写入配置文件 | cookie_secret 为非演示值，用户登录态在服务重启后不丢失（可选保留） | 0.5h |
| 1.4 | 注册页面完善 | `app/templates/register.html` | 实现完整注册表单（用户名、密码、确认密码），前后端双重校验 | 注册成功跳转登录页，用户名重复提示错误 | 2h |

#### 1-B：安全加固（预估1人天）

| # | 子任务 | 文件 | 描述 | 验收标准 | 预估工时 |
|---|--------|------|------|---------|---------|
| 1.5 | SSRF防护 | `app/models/collector.py` | 对采集URL做白名单/黑名单校验，禁止访问内网地址（127.0.0.1, 10.x, 172.16-31.x, 192.168.x） | 尝试采集内网地址时返回错误提示 | 1.5h |
| 1.6 | API密钥脱敏增强 | `app/controllers/model_engine.py` | API Key 返回时统一做 `sk-****{后4位}` 脱敏，仅在服务端调用时使用明文 | 前端任何接口返回的 api_key 均为脱敏格式 | 1h |
| 1.7 | 登录失败锁定 | `app/controllers/auth.py` | 同一IP 5分钟内连续失败5次，锁定15分钟 | 暴力破解测试用例通过 | 1.5h |

#### 1-C：功能完善与产品化（预估2人天）

| # | 子任务 | 文件 | 描述 | 验收标准 | 预估工时 |
|---|--------|------|------|---------|---------|
| 1.8 | 侧边栏动态菜单渲染 | `app/templates/index.html` | 根据当前用户角色权限，动态渲染侧边栏菜单树（`role_functions` 表关联查询） | 不同角色登录看到不同菜单 | 2h |
| 1.9 | 控制台看板数据 | `app/templates/dashboard.html` | 展示系统概览统计卡片：用户总数、今日对话数、采集数据量、活跃模型数 | 控制台卡片数据实时刷新 | 2h |
| 1.10 | 操作日志审计 | `app/models/db.py`（建表）, `app/controllers/base.py`（中间件） | 新增 `audit_logs` 表，在 BaseHandler 中记录敏感操作（删除/修改/登录） | 后台可查看操作日志列表 | 3h |
| 1.11 | 全局异常处理 | `app.py` | 添加 `write_error` 重写，统一返回 JSON 格式错误信息，区分 403/404/500 | 所有异常返回统一 JSON 格式 | 1h |

#### 1-D：代码风格去AI化与产品化（预估1人天）

| # | 子任务 | 描述 | 验收标准 | 预估工时 |
|---|--------|------|---------|---------|
| 1.12 | UI文案去AI化 | 将"AI智能助手"等文案替换为更自然的业务表述（如"智能问答"、"数据助手"），减少"AI"标签的过度使用 | 审核5个以上关键页面 | 1.5h |
| 1.13 | Logo与品牌定制 | 替换默认 favicon，设计系统名称与品牌标识 | 浏览器标签页显示自定义图标 | 1h |
| 1.14 | 前端交互打磨 | 为关键操作添加 loading 态、成功/失败 toast 提示、空数据占位图 | 10个以上操作有交互反馈 | 2h |

### 3.3 交付物清单

- [ ] 所有 Bug（BUG-001 ~ BUG-006）修复的代码提交
- [ ] `register.html` 完整注册页面
- [ ] 安全加固代码（SSRF防护 + 密钥脱敏 + 登录锁定）
- [ ] `audit_logs` 表 DDL 及审计中间件
- [ ] 控制台看板页面
- [ ] 品牌定制后的静态资源

---

## 四、任务2：仿微信智能即时通信子系统（30分）

### 4.1 任务目标

在现有系统用户侧新增一个完整的仿微信即时通信子系统，包含私聊/群聊、通讯录、文件收发、数字员工群聊集成，并在管理侧新增群管理/文件管理/服务器管理/工具管理。

### 4.2 模块架构总览

```
用户侧（仿微信UI）
  ├── 子系统入口（im_entry.html）── 智能问数 / 智能聊天 二选一
  ├── 聊天主界面（im_main.html）── 左侧会话列表 + 右侧聊天窗口
  │     ├── 消息气泡（文本/emoji/文件卡片）
  │     ├── 输入区域（文本输入/表情面板/文件上传）
  │     └── 群聊 @ 触发（@数字员工 → 自动回复）
  └── 通讯录（im_contacts.html）── 好友列表/搜索添加/创建群组

管理侧（Layui后台）
  ├── 群管理（im_group_manager.html）
  ├── 文件管理（im_file_manager.html）
  ├── 服务器管理（im_server_manager.html）
  └── 工具管理（im_tool_manager.html）
```

### 4.3 数据模型设计

#### 新建表 DDL（提交给架构负责人统一创建）

```sql
-- IM会话表（私聊/群聊统一）
CREATE TABLE im_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL DEFAULT 'private',  -- 'private' | 'group'
    name TEXT,                              -- 群聊名称，私聊可为NULL
    avatar TEXT,                            -- 群头像URL
    created_by INTEGER NOT NULL,
    status TEXT DEFAULT 'active',           -- 'active' | 'banned' | 'dissolved'
    created_at TEXT DEFAULT(datetime('now','localtime')),
    updated_at TEXT DEFAULT(datetime('now','localtime')),
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- IM会话成员表
CREATE TABLE im_members (
    conversation_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    role TEXT DEFAULT 'member',             -- 'owner' | 'admin' | 'member'
    nickname TEXT,                          -- 群内昵称
    joined_at TEXT DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (conversation_id, user_id),
    FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- IM消息表
CREATE TABLE im_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    msg_type TEXT DEFAULT 'text',           -- 'text' | 'emoji' | 'file' | 'system' | 'weather_card'
    content TEXT,
    file_id INTEGER,
    reply_to_id INTEGER,                    -- 引用回复的消息ID
    created_at TEXT DEFAULT(datetime('now','localtime')),
    FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id),
    FOREIGN KEY (file_id) REFERENCES im_files(id)
);

-- IM好友关系表
CREATE TABLE im_contacts (
    user_id INTEGER NOT NULL,
    contact_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending',          -- 'pending' | 'accepted' | 'blocked'
    remark TEXT,                            -- 备注名
    created_at TEXT DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (user_id, contact_id),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (contact_id) REFERENCES users(id)
);

-- IM文件表（支持MD5去重）
CREATE TABLE im_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    md5_hash TEXT NOT NULL,
    ref_count INTEGER DEFAULT 1,            -- 引用计数，实现去重
    uploaded_by INTEGER NOT NULL,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    FOREIGN KEY (uploaded_by) REFERENCES users(id)
);

-- 群公告表
CREATE TABLE im_announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    is_pinned INTEGER DEFAULT 0,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    FOREIGN KEY (conversation_id) REFERENCES im_conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- 聊天服务器表
CREATE TABLE im_servers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    host TEXT NOT NULL,
    port INTEGER NOT NULL,
    status TEXT DEFAULT 'offline',          -- 'online' | 'offline' | 'maintenance'
    max_connections INTEGER DEFAULT 1000,
    current_connections INTEGER DEFAULT 0,
    priority INTEGER DEFAULT 0,             -- 优先级，高优先级的优先分配
    created_at TEXT DEFAULT(datetime('now','localtime'))
);

-- AI工具集表
CREATE TABLE im_tools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    tool_type TEXT NOT NULL,                -- 'function' | 'api' | 'mcp'
    config_json TEXT,                       -- 工具配置JSON（API URL、参数schema等）
    is_enabled INTEGER DEFAULT 1,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);

-- 工具-数字员工绑定表
CREATE TABLE im_tool_bindings (
    tool_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    PRIMARY KEY (tool_id, employee_id),
    FOREIGN KEY (tool_id) REFERENCES im_tools(id) ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES digital_employees(id) ON DELETE CASCADE
);

-- 数字员工扩展字段（ALTER现有表）
ALTER TABLE digital_employees ADD COLUMN avatar TEXT;
ALTER TABLE digital_employees ADD COLUMN trigger_words TEXT;
```

### 4.4 子任务分解

#### 2-A：IM核心基础设施（预估3人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.1 | 子系统入口 | `app/templates/im_entry.html` | 登录后主界面二选一（智能问数 / 智能聊天），居中卡片式选择 | 2h |
| 2.2 | 聊天主界面骨架 | `app/templates/im_main.html` | 仿微信布局：左侧会话列表（300px）+ 右侧聊天窗口（flex:1），响应式适配 | 4h |
| 2.3 | 消息轮询机制 | `app/controllers/im_chat.py` | SSE 长轮询获取新消息，每2秒检查一次，支持增量拉取（`since_id` 参数） | 3h |
| 2.4 | IM路由注册 | `app.py`（提交清单） | 所有IM相关 Handler 的路由注册 | 0.5h |

#### 2-B：1v1私聊功能（预估2.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.5 | 私聊会话创建 | `app/models/im_conversation.py` | 检查双方是否已有私聊会话，无则创建；`type='private'` | 2h |
| 2.6 | 文本消息收发 | `app/controllers/im_chat.py` | POST 发送 → 写入 `im_messages` → SSE 推送给接收方 | 3h |
| 2.7 | 消息气泡UI | `app/static/css/im.css` | 微信风格气泡（己方绿色右侧/对方白色左侧），时间戳显示（今天/HH:mm，昨天/HH:mm，日期+HH:mm） | 3h |
| 2.8 | 会话列表排序 | `app/controllers/im_chat.py` | 按最新消息时间倒序，显示未读计数红点 | 2h |

#### 2-C：群聊功能（预估3人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.9 | 群聊创建 | `app/controllers/im_chat.py` | 从通讯录勾选好友 → 填写群名称 → 创建 `type='group'` 会话，创建者为 owner | 2h |
| 2.10 | 群消息广播 | `app/controllers/im_chat.py` | 发送消息 → 写入 `im_messages` → 所有群成员 SSE 拉取可见 | 2h |
| 2.11 | 群成员管理 | `app/controllers/im_chat.py` | 查看成员列表、邀请入群（owner/admin）、移出成员、退出群聊 | 3h |
| 2.12 | 群聊UI适配 | `app/templates/im_chat.html` | 群聊显示发送者昵称+头像，系统消息（"XXX加入群聊"）居中灰色展示 | 3h |

#### 2-D：通讯录与好友管理（预估2.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.13 | 通讯录页面 | `app/templates/im_contacts.html` | 好友列表（按字母排序/分组）、在线状态指示 | 3h |
| 2.14 | 好友搜索添加 | `app/controllers/im_contact.py` | 按用户名模糊搜索 → 发送好友请求 → 写入 `im_contacts`（status='pending'） | 2.5h |
| 2.15 | 好友请求处理 | `app/controllers/im_contact.py` | 待处理请求列表、接受（status='accepted'）/拒绝（删除记录） | 2h |
| 2.16 | 好友删除/拉黑 | `app/controllers/im_contact.py` | 删除好友（双向删除关系）、拉黑（status='blocked'，禁止再次添加） | 1.5h |

#### 2-E：Emoji与文件消息（预估2.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.17 | Emoji选择器 | `app/static/js/im_emoji.js` | 底部弹出 emoji 面板（8列网格），支持常用分类（表情/手势/动物/食物），点击插入输入框 | 3h |
| 2.18 | Emoji发送与渲染 | `app/controllers/im_chat.py`, `app/static/js/im_chat.js` | msg_type='emoji'，前端将 emoji 字符渲染为 28px 大小 | 1.5h |
| 2.19 | 文件上传 | `app/controllers/im_file.py` | POST multipart/form-data → 计算 MD5 → 检查去重 → 保存至 `app/static/uploads/` → 写入 `im_files` | 3h |
| 2.20 | 文件消息卡片 | `app/static/js/im_chat.js` | msg_type='file' 渲染为文件卡片（图标+文件名+大小），点击下载 | 2h |
| 2.21 | 文件MD5去重 | `app/models/im_file_record.py` | 上传时查询已有相同 MD5 → 直接 ref_count+1 复用，不重复存储 | 1.5h |

#### 2-F：数字员工群聊集成（预估3.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.22 | @数字员工触发 | `app/controllers/im_chat.py` | 群聊消息正则匹配 `@别名\s*(.*)` → 转发给数字员工接口 → 等待AI回复 → 以系统消息写入群聊 | 3h |
| 2.23 | 川农小助手 | `app/models/digital_employee.py` | 限定川农范围的系统提示词设计（校园导航/教务查询/图书馆/社团/食堂等），支持多轮对话上下文 | 3h |
| 2.24 | 天气小助手 | `app/controllers/digital_employee.py` | 输入城市名 → 调用天气API → 返回结构化天气数据 + 触发前端天气特效（联动任务4） | 2.5h |
| 2.25 | 毒鸡汤助手 | `app/controllers/digital_employee.py` | 内置100+条毒鸡汤语料库 + AI随机生成补充，每次 @ 随机返回一条 | 2h |
| 2.26 | 兼容原有3个员工 | `app/controllers/digital_employee.py` | 川小农/天气/音乐 升级适配IM场景，@触发与直接对话两种模式均可用 | 2h |

**川农小助手提示词设计要点：**
- 角色定位：四川农业大学的校园智能助手
- 限定范围：校园导航、学院专业介绍、教务系统使用指南、图书馆资源、社团活动、食堂/宿舍信息、新生入学指南、校园历史文化
- 拒答策略：超出校园范围的问题礼貌拒绝（"这是关于川农校园的问题吗？我只能回答川农相关的内容哦~"）
- 多轮记忆：保留最近10轮对话上下文，支持追问（如"那第二个食堂呢？"）

#### 2-G：IM后台管理（预估3人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 2.27 | 群管理页面 | `app/templates/im_group_manager.html` | Layui表格展示所有群（名称/创建者/成员数/状态/创建时间），操作列：查看成员/解散/封禁/解封/发布公告 | 3h |
| 2.28 | 群公告功能 | `app/controllers/im_admin.py` | 发布/编辑/置顶群公告，写入 `im_announcements`，群成员进入聊天时顶部横幅展示 | 2h |
| 2.29 | 文件管理页面 | `app/templates/im_file_manager.html` | Layui表格展示全量文件（文件名/大小/类型/上传者/MD5/引用计数/上传时间），支持删除/去重检测/清理孤立文件 | 2.5h |
| 2.30 | 服务器管理页面 | `app/templates/im_server_manager.html` | 多聊天服务器CRUD（名称/地址/端口/优先级/状态），支持手动切换、健康检查（定时Ping） | 3h |
| 2.31 | 工具管理页面 | `app/templates/im_tool_manager.html` | 工具集CRUD（名称/描述/类型/配置JSON），支持将工具绑定/解绑到数字员工 | 3h |

### 4.5 跨模块协作接口

#### D ← → E：@数字员工触发接口

```
POST /api/im/employee_trigger
请求: {
    "alias": "天气小助手",
    "message": "@天气小助手 成都天气",
    "conversation_id": 123,
    "sender_id": 5
}
响应: {
    "code": 0,
    "reply": "成都市今日天气：晴，25°C~32°C...",
    "msg_type": "weather_card",     // 'text' | 'weather_card' | 'system'
    "extra_data": { ... }           // 天气数据JSON（联动前端特效）
}
```

#### E → F：天气特效联动

```
天气小助手返回 msg_type="weather_card" 时，前端调用:
window.CNAgentOS.weatherEffects.setWeather(weather_code)
// weather_code: 'sunny' | 'cloudy' | 'rain' | 'snow' | 'fog' | 'thunder'
```

### 4.6 交付物清单

- [ ] IM子系统入口页面及主界面
- [ ] 私聊/群聊消息收发功能
- [ ] 通讯录管理（好友添加/删除/搜索）
- [ ] Emoji选择器 + 文件上传下载
- [ ] 3个新增数字员工（川农小助手/天气小助手/毒鸡汤助手）
- [ ] @数字员工群聊触发机制
- [ ] 群管理后台（解散/封禁/公告）
- [ ] 文件管理后台（去重/清理）
- [ ] 服务器管理后台（多服务器CRUD）
- [ ] 工具管理后台（工具绑定到数字员工）

---

## 五、任务3：智慧舆情功能实现（20分）

### 5.1 任务目标

实现一个独立的数据可视化大屏（数智大屏），包含3D地球、ECharts图表、词云等可视化组件；实现基于AI模型的舆情分析引擎，对IM聊天数据和瞭望采集数据进行情感分析与风险评估。

### 5.2 数据模型设计

```sql
-- 舆情分析结果表
CREATE TABLE sentiment_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,              -- 'im_message' | 'observation_data'
    source_id INTEGER,
    content TEXT,
    sentiment TEXT,                         -- 'positive' | 'negative' | 'neutral'
    risk_level TEXT,                        -- 'low' | 'medium' | 'high' | 'critical'
    confidence REAL DEFAULT 0.0,            -- 置信度 0.0~1.0
    keywords TEXT,                          -- JSON数组：提取的关键词
    entities TEXT,                          -- JSON：命名实体
    summary TEXT,                           -- AI生成的摘要
    analyzed_at TEXT DEFAULT(datetime('now','localtime'))
);

-- 舆情统计快照表（按日汇总）
CREATE TABLE sentiment_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_date TEXT NOT NULL,
    total_analyzed INTEGER DEFAULT 0,
    positive_count INTEGER DEFAULT 0,
    negative_count INTEGER DEFAULT 0,
    neutral_count INTEGER DEFAULT 0,
    high_risk_count INTEGER DEFAULT 0,
    critical_risk_count INTEGER DEFAULT 0,
    hot_keywords TEXT,                      -- JSON数组：当日热词TOP10
    created_at TEXT DEFAULT(datetime('now','localtime'))
);

-- 舆情报告表
CREATE TABLE sentiment_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    report_type TEXT DEFAULT 'daily',       -- 'daily' | 'weekly' | 'ad_hoc'
    date_from TEXT,
    date_to TEXT,
    content_html TEXT,                      -- AI生成的报告HTML
    risk_summary TEXT,                      -- 风险摘要
    chart_data_json TEXT,                   -- 图表数据JSON快照
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
```

### 5.3 子任务分解

#### 3-A：数智大屏页面（预估4人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 3.1 | ECharts库本地化 | `app/static/lib/echarts/` | 下载 ECharts 5.x + ECharts-GL + ECharts WordCloud 插件，放置到静态资源目录 | 0.5h |
| 3.2 | 3D地球组件 | `app/static/js/sentiment_dashboard.js` | ECharts-GL 实现可旋转/缩放的3D地球，标注舆情热点城市（散点图），支持飞线动画（数据流向） | 5h |
| 3.3 | 实时统计卡片 | `app/templates/sentiment_dashboard.html` | 顶部4-6个指标卡片（今日舆情总量/正面占比/负面占比/高风险数/活跃话题数），CSS动画数字跳动效果 | 2h |
| 3.4 | 趋势折线图 | `app/static/js/sentiment_dashboard.js` | 近7天/30天舆情趋势（正面/负面/中性三条线），ECharts 折线图，支持切换时间范围 | 2h |
| 3.5 | 热点柱状图/排行 | `app/static/js/sentiment_dashboard.js` | TOP10热点话题柱状图，横向排行展示 | 1.5h |
| 3.6 | 词云组件 | `app/static/js/sentiment_dashboard.js` | 基于 ECharts WordCloud 插件，展示舆情高频词，支持点击词云词条钻取详情 | 2h |
| 3.7 | 大屏样式 | `app/static/css/sentiment.css` | 深色科技风大屏样式（深蓝/青色渐变背景、毛玻璃卡片、霓虹边框、粒子网格背景） | 3h |

#### 3-B：AI舆情分析引擎（预估3.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 3.8 | 分析引擎核心 | `app/models/sentiment.py` | 调用系统默认AI模型，构建情感分析/风险评级 Prompt，解析AI返回的结构化JSON结果 | 4h |
| 3.9 | IM聊天数据分析 | `app/controllers/sentiment.py` | 读取 `im_messages` 表内容，批量送入分析引擎，写入 `sentiment_results` | 2h |
| 3.10 | 瞭望数据分析 | `app/controllers/sentiment.py` | 读取 `collected_data` 表内容，批量送入分析引擎，写入 `sentiment_results` | 2h |
| 3.11 | 风险告警机制 | `app/controllers/sentiment.py` | 当 risk_level='critical' 时，在大屏顶部横幅告警 + 记录到 `sentiment_snapshots` | 2h |
| 3.12 | 每日舆情快照 | `app/controllers/sentiment.py` | 定时任务（Tornado PeriodicCallback）：每日凌晨汇总前一天数据写入 `sentiment_snapshots` | 2h |
| 3.13 | AI报告生成 | `app/controllers/sentiment.py` | 基于分析结果调用AI模型生成HTML格式的日报/周报，写入 `sentiment_reports` | 2h |

**AI舆情分析Prompt设计建议：**
```
你是一个舆情分析专家。请分析以下文本的情感倾向和风险等级。

文本内容：{content}

请以JSON格式返回分析结果：
{
  "sentiment": "positive|negative|neutral",
  "risk_level": "low|medium|high|critical",
  "confidence": 0.0~1.0,
  "keywords": ["关键词1", "关键词2"],
  "entities": {"person": [], "org": [], "location": []},
  "summary": "一句话摘要"
}

风险判定标准：
- low: 普通日常交流
- medium: 包含轻微负面情绪
- high: 包含明显负面言论或敏感话题
- critical: 涉及安全威胁、违法行为、严重敏感事件
```

#### 3-C：数据统计接口（预估1.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 3.14 | 舆情统计API | `app/controllers/sentiment.py` | `GET /api/sentiment/stats` 返回各项统计指标（总量/趋势/排行/词云数据） | 2h |
| 3.15 | 报告CRUD API | `app/controllers/sentiment.py` | 报告列表/查看/生成/删除，支持按日期范围和类型筛选 | 1.5h |
| 3.16 | 大屏数据刷新 | `app/static/js/sentiment_dashboard.js` | 前端定时（每30秒）AJAX拉取最新统计数据，平滑更新图表 | 1.5h |

### 5.4 跨模块依赖

| 依赖项 | 提供方 | 接口 | 用途 |
|--------|--------|------|------|
| IM聊天数据 | 任务2（成员D） | `GET /api/im/stats?date_from=X&date_to=Y` | 舆情分析的聊天数据源 |
| 瞭望采集数据 | 任务1（成员C） | `GET /api/data_warehouse?date_from=X&date_to=Y` | 舆情分析的采集数据源 |

### 5.5 交付物清单

- [ ] 数智大屏页面（3D地球 + 图表 + 词云）
- [ ] AI舆情分析引擎（情感分析 + 风险评级）
- [ ] 舆情统计API
- [ ] 每日舆情快照定时任务
- [ ] AI生成的舆情日报/周报
- [ ] 大屏实时数据刷新

---

## 六、任务4：基于视觉/语音的功能增强（20分）

### 6.1 任务目标

实现5个以上手势快捷操作、语音播报功能自然融入业务流程、自动化采集与分析工作流。

### 6.2 子任务分解

#### 4-A：手势交互系统（预估3人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 4.1 | 手势识别核心库 | `app/static/js/gesture.js` | 基于原生 Touch Events（touchstart/touchmove/touchend）或 Hammer.js 封装，支持：swipe（滑动）、pinch（捏合）、rotate（旋转）、tap（单/双/三指点击）、press（长按）、circle（画圈） | 4h |
| 4.2 | 手势1：左右滑动切换 | `app/static/js/gesture.js` | 双指左右滑动切换功能模块（如智能问数 ↔ 智能聊天），视觉过渡动画（slide过渡） | 2h |
| 4.3 | 手势2：双指捏合返回 | `app/static/js/gesture.js` | 双指捏合手势触发返回上一级页面（`history.back()`），配合缩放动画 | 1.5h |
| 4.4 | 手势3：下拉刷新 | `app/static/js/gesture.js` | 在列表页面（数据仓库/通讯录/会话列表）顶部下拉触发数据刷新，下拉超过阈值释放触发，带刷新指示器动画 | 2h |
| 4.5 | 手势4：三指全局搜索 | `app/static/js/gesture.js` | 三指同时点击唤起全局搜索弹窗（居中模态框），支持搜索用户/群组/采集数据 | 2h |
| 4.6 | 手势5：画圈语音输入 | `app/static/js/gesture.js` | 在聊天输入框区域画圈手势触发语音输入（调用浏览器 Web Speech API 语音识别），识别结果填入输入框 | 2h |
| 4.7 | 手势配置UI | `app/templates/dashboard.html`（新增tab） | 在控制台增加"手势设置"面板：开启/关闭各手势、调整灵敏度、查看手势教学动画 | 2h |
| 4.8 | 全局手势注册 | `app/templates/base.html` | 在 `base.html` 中全局引入 `gesture.js`，`DOMContentLoaded` 后自动初始化手势监听 | 1h |

#### 4-B：语音播报功能（预估2.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 4.9 | TTS核心封装 | `app/static/js/voice.js` | 封装浏览器 Web Speech API（`SpeechSynthesisUtterance`），支持：语速/音量/音色调节、播放/暂停/停止控制、队列管理（多个播报排队） | 3h |
| 4.10 | AI回复语音播报 | `app/templates/chat_assistant.html` | AI问数和数字员工回复气泡旁增加扬声器图标按钮，点击播报该条回复内容 | 2h |
| 4.11 | IM消息语音播报 | `app/templates/im_chat.html` | IM聊天新消息到达时（当前窗口未聚焦时）自动语音播报："XXX发来一条新消息"，收到@消息时特殊提示音 | 2h |
| 4.12 | 舆情告警语音 | `app/templates/sentiment_dashboard.html` | 当检测到 critical 级别舆情风险时，自动播报告警语音："检测到高风险舆情，请及时处理" | 1.5h |
| 4.13 | 语音控制面板 | `app/templates/base.html`（全局组件） | 页面底部固定语音控制条：开关语音播报、调节音量/语速、查看播报队列 | 2h |

#### 4-C：自动化功能（预估2.5人天）

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 4.14 | 定时采集任务 | `app/controllers/observation.py` | Tornado `PeriodicCallback` 实现定时自动采集（默认每30分钟执行一次），支持后台配置频率/关键词轮换/数据保留天数 | 3h |
| 4.15 | 采集→分析工作流 | `app/models/deep_collector.py` | 自动工作流：采集完成 → 自动触发AI深度分析 → 结果入库。通过状态机管理（pending → collecting → collected → analyzing → analyzed → failed） | 3h |
| 4.16 | 自动化配置页面 | `app/templates/collect.html`（新增配置面板） | 在采集页面增加"自动采集设置"面板：启用/禁用、执行间隔（分钟）、关键词列表（轮换采集）、数据保留策略（N天后自动清理）、下次执行倒计时 | 3h |
| 4.17 | 舆情定时分析 | `app/controllers/sentiment.py` | 每日凌晨2点自动执行舆情分析（针对前一天的聊天+采集数据），生成日报存入 `sentiment_reports` | 1.5h |

### 6.3 交付物清单

- [ ] 手势识别核心库 `gesture.js`（5+种手势支持）
- [ ] 手势配置UI
- [ ] TTS语音播报封装 `voice.js`
- [ ] 4个场景的语音播报集成（AI回复/IM消息/舆情告警/全局播报控制）
- [ ] 定时自动采集任务
- [ ] 采集→分析自动工作流
- [ ] 自动化配置页面

---

## 七、任务5：多数据库支持与切换功能（10分）

### 7.1 任务目标

系统同时支持 SQLite 和 MySQL 两种数据库，默认使用 SQLite，管理员可在后台一键切换到 MySQL 并配置连接参数。

### 7.2 技术方案

#### 数据库抽象层设计

```
app/models/db.py 重构为：

DBAdapter (抽象基类)
  ├── SQLiteAdapter  —— 封装现有 sqlite3 逻辑
  └── MySQLAdapter   —— 新增 PyMySQL 实现

关键方法：
  - get_connection() → 返回数据库连接
  - execute(sql, params) → 执行SQL
  - fetchone(sql, params) → 查询单行
  - fetchall(sql, params) → 查询多行
  - insert(table, data) → 插入并返回ID
  - update(table, data, where) → 更新
  - init_tables() → 建表（适配方言差异）
```

#### 切换配置存储

```sql
-- 数据库配置表
CREATE TABLE db_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    db_type TEXT NOT NULL DEFAULT 'sqlite',   -- 'sqlite' | 'mysql'
    host TEXT,                                -- MySQL 主机
    port INTEGER DEFAULT 3306,                -- MySQL 端口
    database_name TEXT,                       -- MySQL 数据库名
    username TEXT,                            -- MySQL 用户名
    password TEXT,                            -- MySQL 密码（加密存储）
    charset TEXT DEFAULT 'utf8mb4',
    is_active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    updated_at TEXT DEFAULT(datetime('now','localtime'))
);
```

### 7.3 子任务分解

| # | 子任务 | 产出文件 | 描述 | 预估工时 |
|---|--------|---------|------|---------|
| 5.1 | 数据库抽象接口 | `app/models/db.py` | 定义 `DBAdapter` 抽象基类，声明所有数据库操作方法的接口签名 | 2h |
| 5.2 | SQLite适配器重构 | `app/models/db.py` | 将现有 `get_connection()` / `init_db()` 逻辑封装为 `SQLiteAdapter` 类，保持100%向后兼容 | 3h |
| 5.3 | MySQL适配器实现 | `app/models/db.py` | 基于 `pymysql` 实现 `MySQLAdapter`，注意：占位符差异（`?` vs `%s`）、自增主键获取方式（`lastrowid` 兼容）、日期函数差异（`datetime('now','localtime')` vs `NOW()`）、建表DDL差异 | 5h |
| 5.4 | 建表SQL方言适配 | `app/models/db.py` | 抽象建表语句，确保所有 `CREATE TABLE` 在 MySQL 下语法兼容（`AUTOINCREMENT` → `AUTO_INCREMENT`、`TEXT DEFAULT(datetime(...))` → `DATETIME DEFAULT CURRENT_TIMESTAMP` 等） | 3h |
| 5.5 | 数据库切换机制 | `app/models/db.py` | 全局单例 `get_db()` 函数，根据 `db_config` 表的 active 记录返回对应适配器实例，支持运行时热切换（重新创建连接池） | 2h |
| 5.6 | 数据库配置管理API | `app/controllers/system.py`（新文件） | CRUD API：获取当前配置、测试连接、保存配置、切换数据库。测试连接功能需验证 MySQL 可连通性 | 2h |
| 5.7 | 数据库切换管理页面 | `app/templates/db_config.html`（新文件） | Layui表单：选择数据库类型（SQLite/MySQL）、填写MySQL连接参数（主机/端口/库名/用户名/密码）、测试连接按钮、保存并切换按钮、当前连接状态指示 | 2.5h |
| 5.8 | 数据迁移工具 | `app/models/db.py` | 提供 SQLite → MySQL 数据迁移功能（导出SQLite所有表数据 → 插入MySQL），支持分步执行和进度反馈 | 3h |

### 7.4 技术要点

**SQLite 与 MySQL 关键差异适配清单：**

| 差异项 | SQLite | MySQL（PyMySQL） | 适配方案 |
|--------|--------|------------------|---------|
| 参数占位符 | `?` | `%s` | 适配器内部统一为 `?`，MySQL适配器执行前替换 |
| 自增主键 | `INTEGER PRIMARY KEY AUTOINCREMENT` | `INT AUTO_INCREMENT PRIMARY KEY` | 建表SQL按方言分支 |
| 默认日期时间 | `datetime('now','localtime')` | `CURRENT_TIMESTAMP` | 建表SQL按方言分支 |
| 布尔值 | `INTEGER` (0/1) | `TINYINT(1)` | 统一使用 INTEGER 存 0/1 |
| 行工厂 | `sqlite3.Row` | `pymysql.cursors.DictCursor` | 统一返回字典访问接口 |
| 数据迁移 | — | — | 导出为通用 INSERT 语句批量执行 |

### 7.5 交付物清单

- [ ] `DBAdapter` 抽象基类
- [ ] `SQLiteAdapter` 完整实现（向后兼容）
- [ ] `MySQLAdapter` 完整实现
- [ ] 建表SQL方言适配
- [ ] 数据库热切换机制
- [ ] 数据库配置管理API
- [ ] 数据库切换管理页面
- [ ] SQLite → MySQL 数据迁移工具

---

## 八、关键技术实现指南

### 8.1 SSE 流式响应的标准模式

所有需要流式输出的场景（AI对话、数字员工、IM消息推送）统一使用以下模式：

```python
# Controller 端（以 chat_assistant 为例）
import httpx
import json

class StreamHandler(BaseHandler):
    async def post(self):
        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")
        self.set_header("Connection", "keep-alive")

        async with httpx.AsyncClient(timeout=60.0) as client:
            async with client.stream("POST", api_url, json=payload, headers=headers) as response:
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            self.write("data: [DONE]\n\n")
                            await self.flush()
                            break
                        self.write(f"data: {data}\n\n")
                        await self.flush()
```

```javascript
// 前端端（原生 JS + XHR，与现有 chat_assistant.html 保持一致）
function streamChat(url, payload, onChunk, onDone, onError) {
    var xhr = new XMLHttpRequest();
    xhr.open("POST", url, true);
    xhr.setRequestHeader("Content-Type", "application/json");
    xhr.setRequestHeader("X-XSRFToken", getXsrfToken());

    var lastIndex = 0;
    xhr.onreadystatechange = function() {
        if (xhr.readyState >= 3) {
            var newData = xhr.responseText.substring(lastIndex);
            lastIndex = xhr.responseText.length;
            // 解析 SSE 数据块
            var lines = newData.split("\n");
            for (var i = 0; i < lines.length; i++) {
                if (lines[i].startsWith("data: ")) {
                    var jsonStr = lines[i].substring(6);
                    if (jsonStr === "[DONE]") { onDone(); return; }
                    try { onChunk(JSON.parse(jsonStr)); } catch(e) {}
                }
            }
        }
    };
    xhr.onerror = onError;
    xhr.send(JSON.stringify(payload));
}
```

### 8.2 IM消息轮询机制

考虑到 Tornado 同步特性，IM 消息实时性通过 SSE 长轮询实现：

```python
class ImMessagePollHandler(BaseHandler):
    """SSE 长轮询：获取新消息"""
    async def get(self):
        conversation_id = self.get_argument("conversation_id")
        since_id = self.get_argument("since_id", "0")

        self.set_header("Content-Type", "text/event-stream")
        self.set_header("Cache-Control", "no-cache")

        # 最多保持连接30秒
        timeout = 30
        start = time.time()

        while time.time() - start < timeout:
            msgs = ImMessageRepo.get_since(conversation_id, since_id)
            if msgs:
                for msg in msgs:
                    self.write(f"data: {json.dumps(msg)}\n\n")
                await self.flush()
                return
            await asyncio.sleep(1)

        # 超时发送空心跳
        self.write("data: {\"type\": \"heartbeat\"}\n\n")
        await self.flush()
```

### 8.3 文件MD5去重方案

```python
import hashlib

def save_file_with_dedup(uploaded_file, uploaded_by):
    # 1. 读取文件内容并计算MD5
    content = uploaded_file["body"]
    md5_hash = hashlib.md5(content).hexdigest()

    # 2. 检查是否已存在
    existing = conn.execute(
        "SELECT id, stored_path, ref_count FROM im_files WHERE md5_hash = ?",
        (md5_hash,)
    ).fetchone()

    if existing:
        # 去重：只增加引用计数
        conn.execute(
            "UPDATE im_files SET ref_count = ref_count + 1 WHERE id = ?",
            (existing["id"],)
        )
        return existing["id"]

    # 3. 新文件：保存到磁盘 + 写入数据库
    ext = os.path.splitext(uploaded_file["filename"])[1]
    stored_name = f"{md5_hash}{ext}"
    stored_path = os.path.join("uploads", stored_name)

    with open(os.path.join("app/static", stored_path), "wb") as f:
        f.write(content)

    cursor = conn.execute(
        """INSERT INTO im_files (original_name, stored_path, file_size, mime_type, md5_hash, uploaded_by)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (uploaded_file["filename"], stored_path, len(content),
         uploaded_file.get("content_type", "application/octet-stream"),
         md5_hash, uploaded_by)
    )
    return cursor.lastrowid
```

### 8.4 @数字员工触发流程

```
用户发送 "@天气小助手 北京天气"
        │
        ▼
┌──────────────────────────────────────┐
│  im_chat.py: 消息发送前拦截           │
│  正则: ^@(\S+)\s*(.*)                │
│  匹配结果: alias="天气小助手",         │
│           message="北京天气"          │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│  查找 digital_employees WHERE         │
│  alias = '天气小助手' AND is_enabled=1│
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│  判断 emp_type:                       │
│  - 'AI': 调用模型引擎 + prompt        │
│  - 'api': 调用外部API配置              │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│  生成回复 → 写入 im_messages           │
│  msg_type = 'system' 或 'weather_card'│
│  sender_id = 0 (系统消息)             │
└──────────────────────────────────────┘
```

### 8.5 ECharts 集成方案

```
文件放置：
app/static/lib/echarts/
  ├── echarts.min.js          # ECharts 核心（~1MB）
  ├── echarts-gl.min.js       # ECharts GL（3D地球）
  └── echarts-wordcloud.min.js # 词云插件

模板引入（在 sentiment_dashboard.html 中）：
<script src="{{ static_url('lib/echarts/echarts.min.js') }}"></script>
<script src="{{ static_url('lib/echarts/echarts-gl.min.js') }}"></script>
<script src="{{ static_url('lib/echarts/echarts-wordcloud.min.js') }}"></script>

数据获取模式（前端主动拉取）：
setInterval(function() {
    fetch('/api/sentiment/stats')
        .then(r => r.json())
        .then(data => updateCharts(data));
}, 30000); // 每30秒刷新
```

### 8.6 手势识别实现建议

```javascript
// gesture.js 核心结构
(function() {
    'use strict';

    var config = {
        swipeThreshold: 50,       // 滑动最小距离(px)
        pinchThreshold: 0.3,      // 捏合缩放阈值
        longPressTime: 800,       // 长按时间(ms)
        doubleTapTime: 300,       // 双击间隔(ms)
        enabled: true
    };

    // 单例管理器
    var GestureManager = {
        init: function(customConfig) { /* 合并配置，绑定全局事件 */ },
        onSwipeLeft: function(callback) { /* 注册左滑回调 */ },
        onSwipeRight: function(callback) { /* 注册右滑回调 */ },
        onPinch: function(callback) { /* 注册捏合回调 */ },
        onPullDown: function(callback) { /* 注册下拉回调 */ },
        onTripleTap: function(callback) { /* 注册三指点击回调 */ },
        onCircle: function(callback) { /* 注册画圈回调 */ },
        enable: function() { /* 启用手势 */ },
        disable: function() { /* 禁用手势 */ },
        destroy: function() { /* 移除所有事件监听 */ }
    };

    window.CNAgentOS = window.CNAgentOS || {};
    window.CNAgentOS.gesture = GestureManager;
})();
```

### 8.7 语音播报实现建议

```javascript
// voice.js 核心结构
(function() {
    'use strict';

    var synth = window.speechSynthesis;
    var queue = [];
    var config = {
        rate: 1.0,      // 语速 0.1~10
        pitch: 1.0,     // 音调 0~2
        volume: 0.8,    // 音量 0~1
        lang: 'zh-CN',
        enabled: true
    };

    var VoiceEngine = {
        speak: function(text, options) { /* 添加到播报队列并开始播放 */ },
        stop: function() { synth.cancel(); queue = []; },
        pause: function() { synth.pause(); },
        resume: function() { synth.resume(); },
        setConfig: function(cfg) { Object.assign(config, cfg); },
        getVoices: function() { return synth.getVoices(); }
    };

    window.CNAgentOS = window.CNAgentOS || {};
    window.CNAgentOS.voice = VoiceEngine;
})();
```

---

## 九、前端页面路由与菜单规划

### 9.1 路由注册汇总（需添加到 app.py）

```python
# === 任务2：IM通信子系统 ===
(r"/im", ImEntryHandler),                        # 子系统入口（二选一）
(r"/im/main", ImMainHandler),                    # 聊天主界面
(r"/im/contacts", ImContactPageHandler),         # 通讯录页面
(r"/api/im/conversations", ImConversationApiHandler),  # 会话CRUD
(r"/api/im/messages", ImMessageApiHandler),      # 消息收发/轮询
(r"/api/im/contacts", ImContactApiHandler),      # 好友CRUD
(r"/api/im/files", ImFileApiHandler),            # 文件上传/下载
(r"/api/im/employee_trigger", ImEmployeeTriggerHandler),  # @数字员工触发
(r"/api/im/unread", ImUnreadApiHandler),         # 未读消息计数

# === 任务2：IM后台管理（管理侧） ===
(r"/admin/im/groups", ImGroupManagerHandler),     # 群管理页面
(r"/api/admin/im/groups", ImGroupApiHandler),     # 群管理API
(r"/api/admin/im/announcements", ImAnnouncementApiHandler),  # 公告API
(r"/admin/im/files", ImFileManagerHandler),       # 文件管理页面
(r"/api/admin/im/files", ImFileAdminApiHandler),  # 文件管理API
(r"/admin/im/servers", ImServerManagerHandler),   # 服务器管理页面
(r"/api/admin/im/servers", ImServerApiHandler),   # 服务器管理API
(r"/admin/im/tools", ImToolManagerHandler),       # 工具管理页面
(r"/api/admin/im/tools", ImToolApiHandler),       # 工具管理API

# === 任务3：智慧舆情 ===
(r"/sentiment", SentimentDashboardHandler),       # 数智大屏页面
(r"/api/sentiment/stats", SentimentStatsApiHandler),      # 统计API
(r"/api/sentiment/analyze", SentimentAnalyzeApiHandler),  # 手动触发分析
(r"/api/sentiment/reports", SentimentReportApiHandler),   # 报告CRUD

# === 任务5：多数据库 ===
(r"/admin/db_config", DbConfigPageHandler),       # 数据库配置页面
(r"/api/admin/db_config", DbConfigApiHandler),     # 数据库配置API
```

### 9.2 管理后台菜单扩展（functions 表新增菜单项）

```sql
-- 在 functions 表新增菜单项（parent_id=0为顶级菜单）

-- 即时通信管理（顶级菜单）
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES (0, '即时通信管理', '', 'fa-comments', 40);

-- 子菜单（parent_id 需要在实际插入后查询）
-- 群管理
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES ({{im_parent_id}}, '群聊管理', '/admin/im/groups', 'fa-users', 1);

-- 文件管理
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES ({{im_parent_id}}, '文件管理', '/admin/im/files', 'fa-file', 2);

-- 服务器管理
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES ({{im_parent_id}}, '服务器管理', '/admin/im/servers', 'fa-server', 3);

-- 工具管理
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES ({{im_parent_id}}, '工具管理', '/admin/im/tools', 'fa-wrench', 4);

-- 智慧舆情（顶级菜单）
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES (0, '智慧舆情', '/sentiment', 'fa-globe', 50);

-- 系统设置扩展
INSERT INTO functions (parent_id, name, url, icon, sort_order)
VALUES ({{sys_parent_id}}, '数据库配置', '/admin/db_config', 'fa-database', 99);
```

---

## 十、测试验收标准

### 10.1 通用验收标准（所有模块适用）

| 维度 | 标准 | 检查方法 |
|------|------|---------|
| **功能完整性** | 所有需求点均有对应实现，无遗漏 | 对照需求清单逐项验收 |
| **代码规范** | 遵循现有代码风格（命名/缩进/注释），Controller继承BaseHandler，使用参数化查询 | Code Review |
| **安全性** | XSRF Token 传递正确，SQL 无注入风险，密码/密钥无明文泄露 | 安全测试 + 代码审查 |
| **异常处理** | 所有 API 有 try/except 兜底，返回统一 JSON 错误格式 | 异常场景测试 |
| **文件隔离** | 新增代码仅在自有模块文件中，不修改他人独占文件 | git diff --name-only 检查 |

### 10.2 任务1专项验收

- [ ] BUG-001~006 全部修复，回归测试通过
- [ ] 注册页面可正常注册新用户并登录
- [ ] SSRF 防护：尝试采集 `http://127.0.0.1:10086/` 返回错误
- [ ] API Key 在接口返回中为脱敏格式 `sk-****XXXX`
- [ ] 连续5次输错密码后账户/IP 锁定15分钟
- [ ] 不同角色登录看到不同侧边栏菜单
- [ ] 控制台看板统计数据正确
- [ ] 操作日志记录敏感操作

### 10.3 任务2专项验收

- [ ] 用户登录后可进入IM子系统入口，看到"智能问数"和"智能聊天"两个选项
- [ ] 可搜索用户名并发送好友请求，对方收到通知后可接受/拒绝
- [ ] 私聊：两人可正常收发文本/emoji/文件消息，消息实时显示
- [ ] 群聊：可从通讯录勾选好友创建群，群内多人消息广播正常
- [ ] @数字员工：群内 @天气小助手 城市名，返回天气卡片 + 触发天气特效
- [ ] @川农小助手：仅在川农相关问题时回答，超出范围拒绝
- [ ] @毒鸡汤助手：每次返回不同的毒鸡汤语句
- [ ] 文件上传后MD5去重生效（同一文件上传两次，存储中只有一份）
- [ ] 后台可查看群列表、解散群、封禁群、发布公告
- [ ] 后台可查看文件列表、检测重复文件
- [ ] 后台可配置多聊天服务器

### 10.4 任务3专项验收

- [ ] 数智大屏3D地球可旋转缩放，热点标注正常
- [ ] 折线图/柱状图/词云数据正确渲染
- [ ] AI舆情分析可正确识别正面/负面/中性情感
- [ ] 风险等级 critical 时大屏出现告警横幅
- [ ] 每日舆情快照自动生成
- [ ] 可查看AI生成的舆情日报

### 10.5 任务4专项验收

- [ ] 左右滑动可切换功能模块
- [ ] 双指捏合可返回上一页
- [ ] 下拉可刷新列表数据
- [ ] 三指点击唤起全局搜索弹窗
- [ ] 画圈手势触发语音输入
- [ ] AI回复/IM消息均可语音播报
- [ ] 采集定时任务按配置频率自动执行
- [ ] 采集→深度分析→入库全流程自动完成

### 10.6 任务5专项验收

- [ ] 默认使用SQLite，系统正常运行
- [ ] 后台可配置MySQL连接参数
- [ ] 可测试MySQL连接连通性
- [ ] 切换到MySQL后系统功能正常（所有CRUD/对话/采集）
- [ ] 支持从SQLite迁移数据到MySQL
- [ ] 切换回SQLite后可正常运行

---

## 十一、风险管理

| 风险项 | 影响 | 概率 | 缓解措施 |
|--------|------|------|---------|
| **IM消息实时性不足** | 高 | 中 | 使用SSE长轮询而非短轮询；消息轮询间隔设置合理（2s）；关键操作增加loading态 |
| **AI模型调用延迟** | 中 | 高 | 数字员工回复设置超时（30s）；@触发后先显示"对方正在输入..."；缓存常见问题回复 |
| **前端库版本冲突** | 中 | 低 | ECharts/wordcloud2等库本地化放置，不依赖CDN；在独立页面中引入，不影响其他页面 |
| **MySQL兼容性不完整** | 中 | 中 | 建表DDL充分测试方言差异；提供完整的差异适配表；保留SQLite作为降级方案 |
| **文件存储空间不足** | 中 | 中 | MD5去重减少重复存储；后台提供文件清理功能；设置单文件大小限制（建议50MB） |
| **手势与其他交互冲突** | 低 | 中 | 手势仅在特定区域生效（如内容区）；提供手势开关；与原生滚动/缩放行为协调 |
| **分支合并冲突** | 高 | 高 | 严格遵循独占文件规则；每日合并main分支；冲突文件由架构负责人统一处理 |
| **团队协作沟通不畅** | 高 | 中 | 跨模块接口提前约定并文档化；每日站会同步进度；接口变更需及时通知依赖方 |

---

## 十二、附录

### A. 新建文件清单（按任务）

```
任务1（基础复刻）:
  （主要为现有文件修改，无大量新增）

任务2（IM通信）:
  app/controllers/im_chat.py           # IM聊天核心控制器
  app/controllers/im_contact.py        # IM通讯录控制器
  app/controllers/im_file.py           # IM文件控制器
  app/controllers/im_admin.py          # IM后台管理控制器
  app/models/im_conversation.py        # IM会话数据访问
  app/models/im_message.py             # IM消息数据访问
  app/models/im_contact.py             # IM好友关系数据访问
  app/models/im_file_record.py         # IM文件记录数据访问
  app/templates/im_entry.html          # 子系统入口页
  app/templates/im_main.html           # 聊天主界面
  app/templates/im_chat.html           # 聊天窗口（可嵌入im_main）
  app/templates/im_contacts.html       # 通讯录页
  app/templates/im_group_manager.html  # 群管理后台
  app/templates/im_file_manager.html   # 文件管理后台
  app/templates/im_server_manager.html # 服务器管理后台
  app/templates/im_tool_manager.html   # 工具管理后台
  app/static/css/im.css                # IM样式
  app/static/js/im_chat.js             # IM聊天JS
  app/static/js/im_emoji.js            # Emoji选择器JS
  app/static/js/im_admin.js            # 后台管理JS

任务3（智慧舆情）:
  app/controllers/sentiment.py         # 舆情控制器
  app/models/sentiment.py              # 舆情数据访问
  app/templates/sentiment_dashboard.html  # 数智大屏页
  app/static/css/sentiment.css         # 大屏样式
  app/static/js/sentiment_dashboard.js # 大屏JS
  app/static/lib/echarts/              # ECharts本地化（3个文件）

任务4（视觉/语音）:
  app/static/js/gesture.js             # 手势识别库
  app/static/js/voice.js               # 语音播报库
  app/static/js/weather_effects.js     # 天气特效库

任务5（多数据库）:
  app/controllers/system.py            # 系统配置控制器
  app/templates/db_config.html         # 数据库配置页面
```

### B. 第三方依赖补充（requirements.txt 新增）

```
# 任务2：IM文件上传
# （无需额外依赖，Tornado 原生支持 multipart/form-data）

# 任务5：MySQL支持
pymysql==1.1.1

# 任务4：语音（使用浏览器原生 Web Speech API，无需后端依赖）
```

### C. 参考资源

| 资源 | URL | 用途 |
|------|-----|------|
| Tornado 文档 | https://www.tornadoweb.org/en/stable/ | Web框架参考 |
| Layui 文档 | https://layui.dev/ | 管理后台UI组件 |
| ECharts 文档 | https://echarts.apache.org/zh/index.html | 数据可视化图表 |
| ECharts-GL | https://github.com/ecomfe/echarts-gl | 3D地球组件 |
| PyMySQL 文档 | https://pymysql.readthedocs.io/ | MySQL数据库驱动 |
| Web Speech API | https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API | 浏览器语音合成/识别 |
| Touch Events | https://developer.mozilla.org/en-US/docs/Web/API/Touch_events | 手势识别基础 |

---

> **文档维护说明**：本文档为开发任务指导书，随项目进展持续更新。各模块负责人在实际开发中如发现技术方案需要调整，应及时与架构负责人沟通并更新本文档相关章节。任务完成后，本文档将作为验收依据之一。
