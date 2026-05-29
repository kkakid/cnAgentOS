# 智能瞭望与智能问数系统 — 模块化协作开发方案（修订版）

## 一、项目现状分析

### 1.1 已有模块（12个controller + 12个model + 16个template）

| 模块 | Controller | Model | Template | 状态 |
|------|-----------|-------|----------|------|
| 认证 | `auth.py` | `user.py` | `login.html`, `register.html` | login有BUG-001，register为空 |
| 首页 | `home.py` | — | `index.html`, `dashboard.html` | 基本完成 |
| 用户管理 | `user.py` | `user.py` | `user_list.html` | 基本完成 |
| 角色管理 | `role.py` | `role.py` | `role_list.html` | 基本完成 |
| 菜单管理 | `function.py` | `function.py` | `function_list.html` | 基本完成 |
| AI模型引擎 | `model_engine.py` | `ai_model.py` | `model_list.html` | 基本完成 |
| API配置 | `api_config.py` | `api_config.py` | `api_config_list.html` | 基本完成 |
| 智能瞭望 | `observation.py` | `observation_source.py`, `collected_data.py`, `collector.py`, `deep_collector.py` | `observation_source.html`, `collect.html`, `data_warehouse.html` | 基本完成 |
| 数字员工 | `digital_employee.py` | `digital_employee.py` | `digital_employee_list.html`, `digital_employee_chat.html` | 基本完成 |
| **AI智能问数** | `chat_assistant.py` | `conversation.py` | `chat_assistant.html` | **新增模块，部分完成** |

### 1.2 已知问题

- `db.py` 缺少 `conversations` 和 `messages` 表的建表语句
- `chat_assistant.py` 路由未注册到 `app.py`
- BUG-001~006（登录逻辑、拼写错误、cookie_secret 等）

---

## 二、Git 分支策略

```
main (稳定集成分支)
  ├── feature/foundation-db      → 成员A: 系统核心 + 多数据库
  ├── feature/ai-chat-voice      → 成员B: 智能问数 + 语音播报
  ├── feature/observation-auto   → 成员C: 智能瞭望 + 自动化
  ├── feature/im-core            → 成员D: 即时通信核心
  ├── feature/im-digital-admin   → 成员E: 数字员工 + IM后台
  └── feature/sentiment-visual   → 成员F: 智慧舆情 + 手势交互
```

### 2.1 冲突避免核心原则

```
冲突热点文件          →  成员A 独占维护，其他人只提变更需求
  - app.py            （路由注册）
  - models/db.py      （数据库建表）
  - templates/index.html （侧边栏菜单）
  - templates/base.html  （全局布局 + 公共JS/CSS引用）

新增 controller      →  app/controllers/<模块名>.py   每人独立文件
新增 model           →  app/models/<模块名>.py        每人独立文件
新增 template        →  app/templates/<模块名>.html   每人独立文件
新增 static          →  app/static/<模块名>/          每人独立目录
```

### 2.2 协作规则

| 规则 | 说明 |
|------|------|
| 分支命名 | `feature/<模块名>` |
| 提交格式 | `feat(模块): 中文描述` |
| 合并流程 | PR → 成员A review → 合并到 main |
| **冲突文件** | 各成员只在自己分支提供 SQL 片段文件和路由清单，由成员A统一合并 |
| **禁止操作** | `git push --force`、直接推 `main`、修改他人模块文件 |

---

## 三、模块划分与人员分配

### 总览

```
成员  分值      模块                       核心产出
──────────────────────────────────────────────────────────
 A    ~18    系统核心 + 多数据库            基础设施 + DB抽象层 + 集成
 B    ~14    智能问数 + 语音播报            AI对话 + TTS语音
 C    ~14    智能瞭望 + 自动化采集          采集引擎 + 定时任务
 D    ~17    即时通信核心                  私聊/群聊/通讯录/文件
 E    ~17    数字员工 + IM后台管理          3个新员工 + 群/文件/服务器/工具管理
 F    ~20    智慧舆情 + 手势视觉交互        3D大屏 + 舆情分析 + 手势 + 天气特效
```

---

### 成员A：系统核心架构 + 多数据库支持（Task 1⑧ + Task 5⑩）

**角色定位：** 架构负责人，统一管理基础设施，协调各模块集成。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 修复 BUG-001~006 | Task 1 | 登录逻辑、字段拼写、cookie_secret、注册页面 |
| 2 | 用户管理完善 | Task 1 | 修复 `controllers/user.py` + `models/user.py` |
| 3 | 角色管理完善 | Task 1 | 修复 `controllers/role.py` + `models/role.py` |
| 4 | 菜单管理完善 | Task 1 | 修复 `controllers/function.py` + `models/function.py` |
| 5 | 注册功能实现 | Task 1 | 完善 `templates/register.html` + 注册API |
| 6 | 侧边栏动态菜单 | Task 1 | `templates/index.html` 根据权限渲染菜单 |
| 7 | 数据库抽象层 | Task 5 | `models/db.py` 重构为 DBAdapter 接口 |
| 8 | SQLite 适配器 | Task 5 | 保留现有逻辑，封装为适配器 |
| 9 | MySQL 适配器 | Task 5 | PyMySQL 实现，兼容所有现有SQL |
| 10 | 数据库切换UI | Task 5 | 后台配置页：切换类型 + 连接参数 |
| 11 | 路由与建表集成 | 全部 | 汇总所有成员的 Handler 注册 + 建表 SQL |
| 12 | 基础模板维护 | 全部 | `base.html` 全局JS/CSS引入协调 |

**独占文件：**
- `app.py`
- `app/models/db.py`
- `app/templates/index.html`
- `app/templates/base.html`
- `app/templates/login.html`
- `app/templates/register.html`
- `app/templates/dashboard.html`
- `app/controllers/auth.py`
- `app/controllers/home.py`
- `app/controllers/user.py`
- `app/controllers/role.py`
- `app/controllers/function.py`
- `app/models/user.py`
- `app/models/role.py`
- `app/models/function.py`
- `app/templates/user_list.html`
- `app/templates/role_list.html`
- `app/templates/function_list.html`

**分支：** `feature/foundation-db`

---

### 成员B：智能问数完善 + 语音播报（Task 1③ + Task 4③ + Task 3②）

**角色定位：** AI对话体验负责人，语音交互能力建设。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 补全 conversations/messages 建表 | Task 1 | 在 `db.py` 中添加建表 SQL（提交给A） |
| 2 | chat_assistant 路由注册 | Task 1 | 提交路由清单给A |
| 3 | 智能问数功能完善 | Task 1 | 多轮对话记忆、上下文管理、对话历史管理 |
| 4 | AI模型引擎维护 | Task 1 | `model_engine.py` CRUD + 系统模型 + Token统计 |
| 5 | API配置管理维护 | Task 1 | `api_config.py` CRUD + 启停 |
| 6 | 语音播报核心 | Task 4 | `static/js/voice.js`：Web Speech API / TTS 封装 |
| 7 | 对话语音朗读 | Task 4 | AI回复 + 数字员工回复的语音播报按钮 |
| 8 | 数据统计词云 | Task 3 | 基于采集数据的词云图（wordcloud2.js），集成到数据仓库页 |

**独占文件：**
- `app/controllers/chat_assistant.py`
- `app/controllers/model_engine.py`
- `app/controllers/api_config.py`
- `app/models/conversation.py`
- `app/models/ai_model.py`
- `app/models/api_config.py`
- `app/templates/chat_assistant.html`
- `app/templates/model_list.html`
- `app/templates/api_config_list.html`
- `app/static/js/voice.js`

**给成员A的建表需求：**
```sql
CREATE TABLE conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT DEFAULT '新对话',
    model_id INTEGER,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    updated_at TEXT DEFAULT(datetime('now','localtime'))
);
CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    role TEXT NOT NULL,
    content TEXT,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
```

**分支：** `feature/ai-chat-voice`

---

### 成员C：智能瞭望 + 自动化采集（Task 1⑤ + Task 4⑦）

**角色定位：** 数据采集管道负责人，自动化工作流建设。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 观测源管理维护 | Task 1 | `observation.py` CRUD + 启停 |
| 2 | 网页采集引擎 | Task 1 | `collector.py` 异步采集 |
| 3 | AI深度采集 | Task 1 | `deep_collector.py` 深度爬取 + AI摘要 |
| 4 | 数据仓库维护 | Task 1 | `data_warehouse.html` 展示/搜索/删除 |
| 5 | 定时自动爬取 | Task 4 | Tornado PeriodicCallback 周期采集 |
| 6 | 自动工作流 | Task 4 | 采集 → 深度分析 → 入库全自动串联 |
| 7 | 自动化配置UI | Task 4 | 采集页面增加定时配置面板（频率、关键词轮换、数据保留策略） |

**独占文件：**
- `app/controllers/observation.py`
- `app/models/observation_source.py`
- `app/models/collected_data.py`
- `app/models/collector.py`
- `app/models/deep_collector.py`
- `app/templates/observation_source.html`
- `app/templates/collect.html`
- `app/templates/data_warehouse.html`

**分支：** `feature/observation-auto`

---

### 成员D：即时通信核心（Task 2⑰）

**角色定位：** IM系统核心开发者，负责聊天引擎、通讯录、文件消息。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 系统入口改造 | Task 2 | 登录后主界面"智能问数 / 智能聊天"二选一入口 |
| 2 | 1v1 私聊 | Task 2 | 消息收发（SSE 轮询），实时对话 |
| 3 | 群聊 | Task 2 | 多人消息广播，群成员管理 |
| 4 | 通讯录管理 | Task 2 | 好友列表、分组、删除 |
| 5 | 好友查找添加 | Task 2 | 按用户名搜索 → 发送好友请求 → 接受/拒绝 |
| 6 | 群组创建 | Task 2 | 从通讯录勾选好友创建群聊 |
| 7 | 文本消息 | Task 2 | 文字消息发送与展示 |
| 8 | Emoji/表情 | Task 2 | 表情选择面板 + 发送渲染 |
| 9 | 文件收发 | Task 2 | 上传/存储/下载，消息卡片展示文件 |
| 10 | 聊天UI | Task 2 | 仿微信风格：会话列表 + 聊天窗口 + 消息气泡 |

**新建文件：**
```
app/controllers/im_chat.py            # 聊天页面 + 消息收发 API
app/controllers/im_contact.py         # 通讯录 + 好友请求 API
app/controllers/im_file.py            # 文件上传/下载 API
app/models/im_message.py              # 消息 CRUD
app/models/im_conversation.py         # 会话 CRUD（私聊/群聊）
app/models/im_contact.py              # 好友关系 CRUD
app/models/im_file_record.py          # 文件记录 + MD5去重
app/templates/im_entry.html           # 子系统入口（二选一）
app/templates/im_main.html            # 聊天主界面（会话列表）
app/templates/im_chat.html            # 聊天窗口（私聊/群聊复用）
app/templates/im_contacts.html        # 通讯录页面
app/static/css/im.css                 # IM 整体样式
app/static/js/im_chat.js              # 聊天核心 JS
app/static/js/im_emoji.js             # 表情选择器
```

**给成员A的建表需求：**
```sql
CREATE TABLE im_conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL DEFAULT 'private',  -- 'private' | 'group'
    name TEXT,
    avatar TEXT,
    created_by INTEGER NOT NULL,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    updated_at TEXT DEFAULT(datetime('now','localtime'))
);
CREATE TABLE im_members (
    conversation_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    role TEXT DEFAULT 'member',  -- 'owner' | 'admin' | 'member'
    joined_at TEXT DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (conversation_id, user_id)
);
CREATE TABLE im_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    msg_type TEXT DEFAULT 'text',  -- 'text' | 'emoji' | 'file' | 'system'
    content TEXT,
    file_id INTEGER,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
CREATE TABLE im_contacts (
    user_id INTEGER NOT NULL,
    contact_id INTEGER NOT NULL,
    status TEXT DEFAULT 'pending',  -- 'pending' | 'accepted' | 'blocked'
    remark TEXT,
    created_at TEXT DEFAULT(datetime('now','localtime')),
    PRIMARY KEY (user_id, contact_id)
);
CREATE TABLE im_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_name TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    file_size INTEGER,
    mime_type TEXT,
    md5_hash TEXT,
    uploaded_by INTEGER NOT NULL,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
```

**分支：** `feature/im-core`

---

### 成员E：数字员工 + IM后台管理（Task 2⑬ + Task 1②）

**角色定位：** 数字员工体系 + IM管理后台，对接成员D的消息接口实现@触发。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 数字员工管理维护 | Task 1 | `digital_employee.py` CRUD + 启停 + 对话 |
| 2 | 川农小助手 | Task 2 | 限定川农范围问答，提示词工程 + 多轮记忆 |
| 3 | 天气小助手 | Task 2 | 城市名 → 天气API → 天气卡片HTML + 触发前端天气特效 |
| 4 | 毒鸡汤助手 | Task 2 | 预设语料库 + AI生成毒鸡汤，随机返回 |
| 5 | 兼容原有3个员工 | Task 2 | 川小农/天气/音乐升级适配IM场景 |
| 6 | @数字员工群聊触发 | Task 2 | 群内 `@别名` 解析 → 回调数字员工接口 → 自动回复 |
| 7 | 群管理后台 | Task 2 | 群列表/解散/封禁/查看成员/发布系统公告 |
| 8 | 文件管理后台 | Task 2 | 全量文件列表/MD5去重检测/重复文件清理 |
| 9 | 服务器管理后台 | Task 2 | 多聊天服务器CRUD/状态监控/自动切换策略 |
| 10 | 工具管理后台 | Task 2 | 工具集CRUD/工具绑定到数字员工 |

**新建/修改文件：**
```
app/controllers/digital_employee.py   # 修改：新增3个员工逻辑 + @触发路由
app/models/digital_employee.py        # 修改：新增员工类型字段
app/templates/digital_employee_list.html     # 修改：新增员工配置UI
app/templates/digital_employee_chat.html     # 修改：IM风格适配

# 新增后台管理
app/controllers/im_admin.py           # 群/文件/服务器/工具管理 API
app/models/im_admin.py                # 后台数据操作
app/templates/im_group_manager.html   # 群管理界面
app/templates/im_file_manager.html    # 文件管理界面
app/templates/im_server_manager.html  # 服务器管理界面
app/templates/im_tool_manager.html    # 工具管理界面
app/static/js/im_admin.js             # 后台管理 JS
app/static/css/im_admin.css           # 后台管理样式
```

**给成员A的建表需求：**
```sql
-- 数字员工扩展字段
ALTER TABLE digital_employees ADD COLUMN avatar TEXT;
ALTER TABLE digital_employees ADD COLUMN trigger_words TEXT;

-- 服务器管理
CREATE TABLE im_servers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    host TEXT NOT NULL,
    port INTEGER NOT NULL,
    status TEXT DEFAULT 'online',
    max_connections INTEGER DEFAULT 1000,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);

-- 工具集
CREATE TABLE im_tools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    tool_type TEXT NOT NULL,
    config_json TEXT,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);

-- 工具-员工绑定
CREATE TABLE im_tool_bindings (
    tool_id INTEGER NOT NULL,
    employee_id INTEGER NOT NULL,
    PRIMARY KEY (tool_id, employee_id)
);

-- 群公告
CREATE TABLE im_announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
```

**需要成员D配合：** 群聊消息接口在持久化前检查 `@alias` 模式，若匹配则转发给成员E的接口

**分支：** `feature/im-digital-admin`

---

### 成员F：智慧舆情 + 手势视觉交互（Task 3⑳ + Task 4⑤）

**角色定位：** 数据可视化与交互体验负责人。

| # | 子任务 | 来源 | 产出 |
|---|--------|------|------|
| 1 | 3D地球大屏 | Task 3 | Echarts-GL Globe 实现可旋转缩放3D地球，标注舆情热点 |
| 2 | 数据可视化 | Task 3 | 实时统计卡片/趋势折线图/柱状图/热点排行 |
| 3 | 舆情数据统计 | Task 3 | 聊天量/采集量/舆情趋势等统计指标计算 |
| 4 | AI舆情分析 | Task 3 | 调用系统模型分析聊天+瞭望数据 → 风险评级/情感倾向/热点话题 |
| 5 | 手势—左右滑动 | Task 4 | 左右滑动手势切换功能模块（基于 Hammer.js 或原生 Touch） |
| 6 | 手势—双指捏合 | Task 4 | 捏合返回上一级页面 |
| 7 | 手势—下拉刷新 | Task 4 | 下拉手势触发数据列表刷新 |
| 8 | 手势—三指搜索 | Task 4 | 三指点击唤起全局搜索弹窗 |
| 9 | 手势—画圈语音 | Task 4 | 画圈手势触发语音输入（调用B的 voice.js） |
| 10 | 天气特效联动 | Task 4 | 晴/雨/雪/多云粒子特效，配合天气小助手动态切换背景 |

**新建文件：**
```
app/controllers/sentiment.py              # 舆情分析 API
app/models/sentiment.py                   # 舆情数据 + 分析结果 CRUD
app/templates/sentiment_dashboard.html    # 数智大屏（3D地球+图表+词云）
app/static/css/sentiment.css              # 大屏专用样式
app/static/js/sentiment_dashboard.js      # Echarts-GL + 图表初始化
app/static/js/gesture.js                  # 手势识别（Hammer.js 封装）
app/static/js/weather_effects.js          # 天气粒子特效
app/static/lib/echarts/                   # ECharts + ECharts-GL 本地化
app/static/lib/wordcloud2/                # wordcloud2.js 本地化
```

**给成员A的建表需求：**
```sql
CREATE TABLE sentiment_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,  -- 'chat' | 'observation'
    source_id INTEGER,
    sentiment TEXT,             -- 'positive' | 'negative' | 'neutral'
    risk_level TEXT,            -- 'low' | 'medium' | 'high' | 'critical'
    keywords TEXT,
    summary TEXT,
    analyzed_at TEXT DEFAULT(datetime('now','localtime'))
);
CREATE TABLE sentiment_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    report_type TEXT DEFAULT 'daily',  -- 'daily' | 'weekly'
    content_html TEXT,
    risk_summary TEXT,
    created_at TEXT DEFAULT(datetime('now','localtime'))
);
```

**需要成员A配合：** `base.html` 中全局引入 `gesture.js` 和 `weather_effects.js`

**需要成员C配合：** 提供采集数据汇总接口（供舆情分析调用）

**需要成员D配合：** 提供聊天数据统计接口（供舆情分析调用）

**分支：** `feature/sentiment-visual`

---

## 四、接口约定（跨模块协作）

### 4.1 D ↔ E：群聊 @数字员工 触发

```
成员D（im_chat.py）发送消息时：
  1. 用正则 /^@(\S+)/ 匹配消息开头
  2. 若匹配，POST 到成员E的接口：
     POST /api/im/employee_trigger
     Body: { "alias": "天气小助手", "message": "@天气小助手 成都天气",
             "conversation_id": 123, "sender_id": 5 }
  3. 成员E返回 { "code": 0, "reply": "..." }
  4. 成员D将回复作为系统消息写入群聊
```

### 4.2 C → F：采集数据供舆情分析

```
成员C 提供：
  GET /api/data_warehouse/summary?date_from=2024-01-01&date_to=2024-01-07
  返回: { "code": 0, "data": [{ "title": "...", "summary": "...", "keywords": "...", ... }] }
```

### 4.3 D → F：聊天数据供舆情分析

```
成员D 提供：
  GET /api/im/stats?date_from=2024-01-01&date_to=2024-01-07
  返回: { "code": 0, "data": { "total_messages": 1234, "active_users": 56, "hot_keywords": [...] } }
```

### 4.4 E → F：天气特效联动

```
天气小助手 返回消息时附带 msg_type: "weather_card"，包含天气数据 JSON
成员D 渲染消息时检测 msg_type == "weather_card" → 调用 F 的 weather_effects.js
window.CNAgentOS.weatherEffects.setWeather(data.weather)  // 'sunny' | 'rain' | 'snow' | 'cloudy'
```

---

## 五、数据库表汇总（成员A在 db.py 中统一创建）

| 表名 | 来源 | 用途 |
|------|------|------|
| `users` | A（已有） | 用户账号 |
| `roles` | A（已有） | 角色 |
| `functions` | A（已有） | 菜单/功能 |
| `role_functions` | A（已有） | 角色-功能关联 |
| `user_roles` | A（已有） | 用户-角色关联 |
| `ai_models` | A（已有） | AI模型配置 |
| `model_tokens` | A（已有） | Token用量 |
| `observation_sources` | A（已有） | 观测源 |
| `collected_data` | A（已有） | 采集数据 |
| `collected_data_detail` | A（已有） | 深度采集详情 |
| `api_configs` | A（已有） | API配置 |
| `digital_employees` | A（已有） | 数字员工 |
| `conversations` | **B 新增** | AI对话会话 |
| `messages` | **B 新增** | AI对话消息 |
| `db_config` | **A 新增** | 数据库连接配置 |
| `im_conversations` | **D 新增** | IM会话（私聊/群聊） |
| `im_members` | **D 新增** | IM会话成员 |
| `im_messages` | **D 新增** | IM消息 |
| `im_contacts` | **D 新增** | IM好友关系 |
| `im_files` | **D 新增** | IM文件记录 |
| `im_servers` | **E 新增** | 聊天服务器 |
| `im_tools` | **E 新增** | AI工具集 |
| `im_tool_bindings` | **E 新增** | 工具-员工绑定 |
| `im_announcements` | **E 新增** | 群公告 |
| `sentiment_results` | **F 新增** | 舆情分析结果 |
| `sentiment_reports` | **F 新增** | 舆情报告 |

---

## 六、路由注册清单（成员A在 app.py 中统一注册）

各成员在自己的控制器中写好 Handler 类后，将以下格式的路由列表提交给成员A：

**B 提交：**
```python
(r"/chat_assistant", ChatAssistantPageHandler),
(r"/api/chat_assistant", ChatAssistantApiHandler),
(r"/api/conversations", ConversationApiHandler),
(r"/api/messages", MessageApiHandler),
```

**D 提交：**
```python
(r"/im", ImEntryHandler),
(r"/im/main", ImMainHandler),
(r"/im/chat", ImChatHandler),
(r"/im/contacts", ImContactPageHandler),
(r"/api/im/messages", ImMessageApiHandler),
(r"/api/im/conversations", ImConversationApiHandler),
(r"/api/im/contacts", ImContactApiHandler),
(r"/api/im/files", ImFileApiHandler),
```

**E 提交：**
```python
(r"/api/im/employee_trigger", ImEmployeeTriggerHandler),
(r"/admin/im/groups", ImGroupManagerHandler),
(r"/admin/im/files", ImFileManagerHandler),
(r"/admin/im/servers", ImServerManagerHandler),
(r"/admin/im/tools", ImToolManagerHandler),
```

**F 提交：**
```python
(r"/sentiment", SentimentDashboardHandler),
(r"/api/sentiment/analyze", SentimentAnalyzeApiHandler),
(r"/api/sentiment/stats", SentimentStatsApiHandler),
(r"/api/sentiment/reports", SentimentReportApiHandler),
```

---

## 七、开发阶段规划

### 第一阶段（第1-2天）：基础对齐 + 接口约定

| 成员 | 任务 |
|------|------|
| A | 修复BUG-001~006、注册页面、数据库抽象层设计 |
| B | 补全 conversations/messages 建表SQL、提交路由、完善智能问数 |
| C | 观测源/采集功能回归测试，确认现有功能正常 |
| D | IM 数据模型设计、建表SQL提交、入口页面骨架 |
| E | 数字员工模块回归、3个新员工提示词设计 |
| F | ECharts-GL 环境搭建、3D地球Demo |

**里程碑：** 所有人完成建表SQL提交，A完成 db.py 集成

### 第二阶段（第3-5天）：核心开发

| 成员 | 任务 |
|------|------|
| A | 数据库抽象层编码、MySQL适配器 |
| B | 语音播报 voice.js 开发、对话历史管理 |
| C | 定时爬取 PeriodicCallback、自动工作流 |
| D | 1v1私聊 + 群聊 + 通讯录 + 表情/文件消息 |
| E | 3个新数字员工 + @触发接口 + IM后台管理 |
| F | 3D地球 + 数据可视化图表 + 手势识别 |

**里程碑：** D和E完成IM基础消息收发

### 第三阶段（第6-8天）：功能完善 + 联调

| 成员 | 任务 |
|------|------|
| A | MySQL切换UI、集成所有模块路由 |
| B | 词云集成到数据仓库、语音播报接入各场景 |
| C | 自动化配置UI完善、暴露数据汇总接口 |
| D + E | @数字员工群聊联调 |
| D + F | 聊天统计数据接口联调 |
| C + F | 采集数据接口联调 |

**里程碑：** 所有跨模块接口调通

### 第四阶段（第9-10天）：集成测试 + 交付

| 成员 | 任务 |
|------|------|
| A | 合并所有分支到 main、集成测试 |
| 全员 | 功能测试、Bug修复、风格去AI化 |
| 全员 | PPT制作、演示视频录制、提示词记录整理 |

---

## 八、Git 操作速查

```bash
# === 初始化（每人执行一次）===
git checkout main
git pull origin main
git checkout -b feature/<你的分支名>

# === 日常开发 ===
git add <你的文件>
git commit -m "feat(模块): 功能描述"

# === 提交前同步 main（每天至少一次）===
git fetch origin main
git merge origin/main          # 如有冲突，解决后 git add . && git commit

# === 推送到远程 ===
git push -u origin feature/<你的分支名>

# === 在 GitHub 上创建 PR ===
# 目标分支: main
# Reviewer: 成员A
# 标题格式: feat(模块): 简要描述

# ⚠️ 绝对禁止
# git push --force origin main
# git push --force
# git push origin main
```

---

## 九、提交物检查清单

| 检查项 | 负责人 | 截止 |
|--------|--------|------|
| [ ] main 分支 `python app.py` 可运行 | A | 每日 |
| [ ] 每人分支 `git diff --name-only main` 仅含自己模块文件 | 全员 | 提PR前 |
| [ ] 建表SQL已提交给A并集成 | B/D/E/F | 第2天 |
| [ ] 路由清单已提交给A并注册 | B/D/E/F | 第3天 |
| [ ] 跨模块接口文档确认 | D↔E, F↔C, F↔D | 第4天 |
| [ ] 功能演示视频录制 | 全员 | 第10天 |
| [ ] 个人报告（每人独立1份） | 全员 | 第10天 |
| [ ] 小组PPT | 全员 | 第10天 |
| [ ] 提示词记录文件 | 全员 | 第10天 |
