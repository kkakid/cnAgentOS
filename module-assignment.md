# 智能瞭望与智能问数系统 — 模块化协作开发方案

## 一、Git 分支策略

### 1.1 分支模型

```
main (稳定集成分支)
  ├── feature/foundation-db      (成员A: 系统基础 + 多数据库)
  ├── feature/ai-engine-api       (成员B: AI模型引擎 + API配置)
  ├── feature/observation-auto    (成员C: 智能瞭望 + 自动化)
  ├── feature/im-core             (成员D: 即时通信核心)
  ├── feature/digital-admin       (成员E: 数字员工 + 后台管理)
  └── feature/sentiment-visual    (成员F: 智慧舆情 + 视觉语音)
```

### 1.2 协作规则

| 规则 | 说明 |
|------|------|
| **分支命名** | `feature/<模块名>`，如 `feature/im-core` |
| **提交粒度** | 每完成一个子功能提交一次，commit message 使用中文，格式：`feat(模块): 功能描述` |
| **合并前拉取** | 合并到 main 前必须先 `git fetch origin main && git merge origin/main` 解决冲突 |
| **禁止直接推送 main** | 所有代码通过 PR 合入，由成员A（架构负责人）review 后合并 |
| **冲突文件协议** | `app.py`、`models/db.py`、`templates/index.html` 由成员A统一维护，其他人只在自己分支新增导入/路由占位注释，不直接修改 |

### 1.3 冲突避免核心原则

```
冲突热点文件          →  由成员A 独占维护
新增 controller      →  app/controllers/<模块>.py     (每人独立文件)
新增 model           →  app/models/<模块>.py          (每人独立文件)
新增 template        →  app/templates/<模块>.html     (每人独立文件)
新增 static          →  app/static/<模块>/            (每人独立目录)
数据库建表            →  通过成员A在 db.py 统一添加
路由注册              →  通过成员A在 app.py 统一添加
```

---

## 二、模块划分与人员分配（6人）

### 总览

```
成员  模块                      涉及任务          工作量   核心产出文件数
─────────────────────────────────────────────────────────────────────
 A    系统基础架构 + 多数据库     任务1⑧ + 任务5⑩    ★★★★    ~8 个文件
 B    AI模型引擎 + 语音播报       任务1④ + 任务4③    ★★★     ~6 个文件
 C    智能瞭望 + 自动化采集       任务1④ + 任务4②    ★★★     ~6 个文件
 D    即时通信核心               任务2⑮             ★★★★    ~12 个文件(新)
 E    数字员工 + IM后台管理       任务1② + 任务2⑮    ★★★★    ~10 个文件(新)
 F    智慧舆情 + 视觉手势交互     任务3⑳ + 任务4⑤    ★★★★★   ~10 个文件(新)
```

---

### 成员A：系统基础架构与多数据库支持

**负责范围：** 用户/角色/菜单管理 + 登录注册 + 数据库抽象层 + MySQL切换

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 修复现有 Bug | 任务1 | BUG-001~006：登录逻辑、字段拼写、cookie_secret、注册页面 |
| 用户管理完善 | 任务1 | `controllers/user.py` + `models/user.py` + `templates/user_list.html` |
| 角色管理完善 | 任务1 | `controllers/role.py` + `models/role.py` + `templates/role_list.html` |
| 菜单管理完善 | 任务1 | `controllers/function.py` + `models/function.py` + `templates/function_list.html` |
| 注册功能实现 | 任务1 | 完善 `templates/register.html` + 注册接口 |
| 侧边栏菜单动态加载 | 任务1 | `templates/index.html` 菜单树渲染 |
| 数据库抽象层 | 任务5 | 重构 `models/db.py`，抽象为 DBAdapter 接口 |
| SQLite 适配器 | 任务5 | 实现 SQLiteAdapter（保留现有逻辑） |
| MySQL 适配器 | 任务5 | 实现 MySQLAdapter（PyMySQL/mysql-connector） |
| 数据库切换界面 | 任务5 | 后台管理页支持切换数据库类型及连接配置 |
| 路由与集成 | 全部 | 维护 `app.py` 路由表，汇总其他成员的 Handler 注册 |

**独占文件（其他人只读）：**
- `app.py`
- `app/models/db.py`
- `app/templates/index.html`
- `app/templates/base.html`
- `app/templates/login.html`
- `app/templates/register.html`
- `app/templates/dashboard.html`

**Git 分支：** `feature/foundation-db`

---

### 成员B：AI模型引擎与语音播报

**负责范围：** 模型管理 + Token统计 + 聊天测试 + API配置管理 + 语音播报

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 模型引擎管理 | 任务1 | `controllers/model_engine.py` CRUD + 启停 + 设为系统默认 |
| Token 用量统计 | 任务1 | 按日/按模型统计 Token 消耗 |
| 模型聊天测试 | 任务1 | SSE 流式对话测试界面 |
| API 配置管理 | 任务1 | `controllers/api_config.py` 外部接口的 CRUD + 启停 |
| 语音播报工具函数 | 任务4 | 编写 `static/js/voice.js`，封装 Web Speech API / TTS |
| 聊天场景语音播报 | 任务4 | 模型聊天回复 + 数字员工回复的语音朗读 |
| 数据仓库语音摘要 | 任务4 | 采集数据摘要的语音播报入口 |

**独占文件：**
- `app/controllers/model_engine.py`
- `app/controllers/api_config.py`
- `app/models/ai_model.py`
- `app/models/api_config.py`
- `app/templates/model_list.html`
- `app/templates/api_config_list.html`
- `app/static/js/voice.js`

**Git 分支：** `feature/ai-engine-api`

---

### 成员C：智能瞭望与自动化采集

**负责范围：** 观测源管理 + 网页采集 + 深度采集 + 数据仓库 + 定时自动化

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 观测源管理 | 任务1 | `controllers/observation.py` 采集源 CRUD + 启停 |
| 网页数据采集 | 任务1 | `models/collector.py` 异步采集引擎 |
| AI 深度采集 | 任务1 | `models/deep_collector.py` 深度爬取 + AI 摘要/实体识别 |
| 数据仓库 | 任务1 | 采集数据展示、搜索、删除，深度采集进度展示 |
| 定时自动爬取 | 任务4 | 后台定时任务（Tornado PeriodicCallback），按配置周期自动采集 |
| 自动工作流 | 任务4 | 采集 → 深度分析 → 入库的自动化串联流水线 |
| 自动化配置界面 | 任务4 | 在采集页面增加定时配置（频率、关键词轮换等） |

**独占文件：**
- `app/controllers/observation.py`
- `app/models/observation_source.py`
- `app/models/collected_data.py`
- `app/models/collector.py`
- `app/models/deep_collector.py`
- `app/templates/observation_source.html`
- `app/templates/collect.html`
- `app/templates/data_warehouse.html`

**Git 分支：** `feature/observation-auto`

---

### 成员D：即时通信核心功能

**负责范围：** 私聊 + 群聊 + 通讯录 + 好友添加 + 群创建 + 消息类型（文本/表情/文件）

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 系统入口改造 | 任务2 | 用户登录后主界面，可选择进入"智能问数"或"智能聊天" |
| 1v1 私聊 | 任务2 | 实时消息收发（轮询/SSE/WebSocket 选型建议 SSE） |
| 群聊 | 任务2 | 多人群组聊天，消息广播 |
| 通讯录管理 | 任务2 | 好友列表、分组、删除好友 |
| 好友查找添加 | 任务2 | 按用户名搜索，发送/接受好友请求 |
| 群组创建 | 任务2 | 从通讯录勾选好友创建群组 |
| 文本消息 | 任务2 | 基础文字消息收发 |
| Emoji / 表情 | 任务2 | 表情选择器 + 发送（可使用 emoji-mart 或自建表情面板） |
| 文件收发 | 任务2 | 文件上传、存储、下载，消息卡片展示 |
| 聊天界面 UI | 任务2 | 仿微信风格的聊天界面布局 |

**新建文件清单：**
```
app/controllers/chat.py              # 聊天页面 + 消息 API
app/controllers/contact.py           # 通讯录 + 好友请求 API
app/controllers/file_upload.py       # 文件上传 API
app/models/message.py                # 消息 CRUD
app/models/conversation.py           # 会话（私聊/群聊）CRUD
app/models/contact.py                # 好友关系 CRUD
app/models/file_record.py            # 文件记录 CRUD
app/templates/chat_entry.html        # 子系统入口（二选一）
app/templates/chat_main.html         # 聊天主界面（会话列表）
app/templates/chat_private.html      # 私聊窗口
app/templates/chat_group.html        # 群聊窗口
app/templates/contacts.html          # 通讯录页面
app/static/css/chat.css              # 聊天界面样式
app/static/js/chat.js                # 聊天核心 JS（消息收发、滚动、通知）
```

**需要成员A配合：** 在 `db.py` 中新增 4 张表（messages、conversations、conversation_members、contacts、file_records），在 `app.py` 中注册路由

**Git 分支：** `feature/im-core`

---

### 成员E：数字员工集成与IM后台管理

**负责范围：** 现有数字员工 + 3个新员工 + @提及触发 + 群管理/文件管理/服务器管理/工具管理

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 现有数字员工管理 | 任务1 | `controllers/digital_employee.py` 完善 CRUD + 启停 + 对话 |
| @数字员工触发 | 任务2 | 群聊内 @别名 触发数字员工自动回复 |
| 川农小助手 | 任务2 | 限定川农范围问答，重点考察提示词工程 + 多轮对话记忆 |
| 天气小助手 | 任务2 | 输入城市名 → 调用天气API → 返回天气卡片 + 动态天气特效（晴/雨/雪/多云背景联动） |
| 毒鸡汤助手 | 任务2 | 随机返回毒鸡汤语录（预设语料库 + AI 生成） |
| 兼容原有数字员工 | 任务2 | 川小农、天气、音乐三个现有员工升级适配 |
| 群管理（后台） | 任务2 | 查看所有群、解散、封禁、查看成员、发布系统公告 |
| 文件管理（后台） | 任务2 | 集中管理收发文件，MD5 去重存储，统计 |
| 服务器管理（后台） | 任务2 | 多聊天服务器配置，负载均衡/自动切换 |
| 工具管理（后台） | 任务2 | 可视化管理 AI 工具集，工具与数字员工绑定 |

**新建/修改文件清单：**
```
app/controllers/digital_employee.py  # 修改：新增 @提及 路由 + 3个新员工对话逻辑
app/models/digital_employee.py       # 修改：新增员工类型
app/templates/digital_employee_list.html    # 修改
app/templates/digital_employee_chat.html    # 修改

# 新增后台管理
app/controllers/im_admin.py          # 后台：群管理 + 文件管理 + 服务器管理 + 工具管理 API
app/models/im_admin.py               # 后台管理相关数据操作
app/templates/group_manager.html     # 后台：群管理界面
app/templates/file_manager.html      # 后台：文件管理界面
app/templates/server_manager.html    # 后台：服务器管理界面
app/templates/tool_manager.html      # 后台：工具管理界面
app/static/js/im_admin.js            # 后台管理 JS
app/static/css/im_admin.css          # 后台管理样式
```

**需要成员A配合：** 在 `db.py` 中新增表（chat_servers、tools、tool_bindings、group_announcements），在 `app.py` 注册路由

**需要成员D配合：** 群聊消息接口中识别 `@alias` 模式，回调成员E的接口触发数字员工回复

**Git 分支：** `feature/digital-admin`

---

### 成员F：智慧舆情与视觉语音交互

**负责范围：** 3D地球 + 数据可视化大屏 + 词云 + AI舆情分析 + 手势交互 + 视觉特效

| 子任务 | 来源 | 说明 |
|--------|------|------|
| 3D 地球 | 任务3 | Echarts-GL 实现可旋转/缩放的 3D 地球，标记舆情热点地区 |
| 数据可视化大屏 | 任务3 | 实时统计卡片、折线图/柱状图（聊天量、采集量、舆情趋势）、热点排行 |
| 词云 | 任务3 | 基于采集数据 + 聊天数据的关键词词云（wordcloud2.js） |
| AI 舆情分析 | 任务3 | 调用系统模型分析聊天+瞭望数据，输出风险评级、情感倾向、热点话题 |
| 手势交互—导航 | 任务4 | 左右滑动手势切换主要功能模块 |
| 手势交互—返回 | 任务4 | 双指捏合返回上一级 |
| 手势交互—刷新 | 任务4 | 下拉手势触发数据刷新 |
| 手势交互—快捷搜索 | 任务4 | 三指点击唤起全局搜索 |
| 手势交互—语音唤醒 | 任务4 | 特定手势（如画圈）触发语音输入 |
| 天气特效联动 | 任务4 | 配合成员E的天气小助手，实现天气卡片动态背景（晴天光晕/雨滴粒子/雪花飘落） |
| 语音播报接入 | 任务4 | 在舆情分析结果、数据大屏关键数据处触发语音播报（调用成员B的 voice.js） |
| 自动化分析报告 | 任务4 | 定时生成舆情日报/周报（HTML/PDF 格式） |

**新建文件清单：**
```
app/controllers/sentiment.py          # 舆情分析 API
app/models/sentiment.py               # 舆情数据 CRUD + 分析逻辑
app/templates/sentiment_dashboard.html # 数智大屏页面（3D地球+图表+词云）
app/static/css/sentiment.css          # 大屏样式
app/static/js/sentiment_dashboard.js  # 大屏 JS（echarts-gl + 词云初始化）
app/static/js/gesture.js              # 手势识别库（基于 Hammer.js 或原生 Touch API）
app/static/js/weather_effects.js      # 天气粒子特效（雨/雪/晴/多云）
app/static/lib/echarts/               # ECharts + ECharts-GL 本地化
app/static/lib/wordcloud2/            # wordcloud2.js 本地化
```

**需要成员A配合：** 在 `base.html` 中全局引入 `gesture.js`，在 `db.py` 新增舆情分析结果表，在 `app.py` 注册路由

**需要成员D配合：** 提供聊天数据查询接口供舆情分析调用

**需要成员C配合：** 提供采集数据汇总接口供舆情分析调用

**Git 分支：** `feature/sentiment-visual`

---

## 三、数据库表分配（由成员A统一在 db.py 中添加）

| 表名 | 归属模块 | 提交人 |
|------|----------|--------|
| `users`, `roles`, `functions`, `role_functions`, `user_roles` | 系统基础 | 成员A |
| `db_config` | 多数据库 | 成员A |
| `ai_models`, `model_tokens` | AI模型引擎 | 成员B |
| `api_configs` | API配置 | 成员B |
| `observation_sources`, `collected_data`, `collected_data_detail` | 智能瞭望 | 成员C |
| `messages`, `conversations`, `conversation_members`, `contacts`, `file_records` | 即时通信 | 成员D |
| `digital_employees`, `chat_servers`, `tools`, `tool_bindings`, `group_announcements` | 数字员工+后台 | 成员E |
| `sentiment_results`, `sentiment_reports` | 智慧舆情 | 成员F |

**流程：** 各成员在自己的分支编写建表 SQL 片段（放在 `app/models/<模块>_schema.sql`），由成员A统一合并到 `db.py` 的 `init_db()` 中。

---

## 四、路由注册分配

所有路由由成员A在 `app.py` 的 `make_app()` 中统一注册。各成员在自己的 controller 文件中创建 Handler 类，然后在分支中提供需要注册的路由清单。

**示例格式（各成员提交给成员A）：**

```python
# 成员D 提交的路由注册清单 (feature/im-core)
(r"/chat", ChatEntryHandler),
(r"/chat/main", ChatMainHandler),
(r"/chat/private", ChatPrivateHandler),
(r"/chat/group", ChatGroupHandler),
(r"/api/chat/messages", ChatMessageApiHandler),
(r"/api/chat/send", ChatSendApiHandler),
(r"/api/contacts", ContactApiHandler),
(r"/api/contacts/request", ContactRequestApiHandler),
(r"/api/upload/file", FileUploadApiHandler),
(r"/contacts", ContactPageHandler),
```

---

## 五、开发顺序建议

### 第一阶段（第1-2天）：基础对齐
1. **成员A** 完成数据库抽象层 + Bug 修复 + 路由框架
2. **成员B** 完成模型引擎 + API配置模块
3. **成员C** 完成瞭望采集基础功能

### 第二阶段（第3-5天）：核心开发
4. **成员D** 开始 IM 核心（消息/会话/通讯录）
5. **成员E** 开始数字员工 + 3个新员工
6. **成员F** 搭建数智大屏骨架

### 第三阶段（第6-8天）：功能完善

7. **成员A** 完成 MySQL 切换 + 集成其他模块路由
8. **成员D + E** 联调 @数字员工 群聊触发
9. **成员F** 完成手势交互 + 天气特效

### 第四阶段（第9-10天）：集成联调
10. **成员A** 合并所有分支到 main
11. **全员** 集成测试、Bug 修复
12. **全员** 准备 PPT、演示视频、提示词记录

---

## 六、协作检查清单

| 检查项 | 负责人 | 完成标志 |
|--------|--------|----------|
| 每人分支独立，不修改他人文件 | 全员 | `git diff --name-only main` 仅包含自己模块文件 |
| 数据库建表 SQL 已提交给成员A | B/C/D/E/F | schema.sql 文件存在于分支 |
| 路由清单已提交给成员A | B/C/D/E/F | 路由清单文档 |
| base.html 全局 JS/CSS 引用已协调 | A + F | 手势/语音 JS 全局生效 |
| 跨模块接口已对齐 | D↔E, F↔C, F↔D | 接口文档确认 |
| main 分支可运行 | A | `python app.py` 无报错 |

---

## 七、Git 操作速查

```bash
# 1. 克隆项目后，创建自己的功能分支
git checkout -b feature/<模块名>

# 2. 日常开发
git add app/controllers/<你的文件>.py
git commit -m "feat(模块): 功能描述"

# 3. 推送前同步 main 最新代码
git fetch origin main
git merge origin/main
# 解决冲突（如有）→ git add . → git commit

# 4. 推送到远程
git push -u origin feature/<模块名>

# 5. 发起合并请求
# 在 GitHub/Gitee 上创建 PR，目标分支 main，指派成员A review

# ⚠️ 绝对禁止
# git push --force                    # 禁止强制推送
# git push origin main                # 禁止直接推 main
# git merge 时丢弃他人代码             # 解决冲突请沟通
```
