# AI 智能瞭望与智能问数系统

## 项目概述

本项目是一个基于 Tornado 框架的 B/S 架构 Web 应用系统，采用 MVC 设计模式。当前已实现用户登录功能并验证通过，后续将逐步开发完善 AI 智能瞭望与智能问数系统功能。

## 技术栈

| 技术 | 版本/说明 |
|------|-----------|
| Python | 3.11+（当前环境：3.12） |
| Web 框架 | Tornado 6.5.5 |
| 数据库 | SQLite3（内置） |
| 前端 UI | Layui 2.13.6（待提供压缩包） |
| 前端框架 | Bootstrap 5.3.8（已本地化） |
| 图标库 | Font Awesome 5.15.4（已本地化） |
| 前端基础 | HTML5 + CSS + JavaScript |
| 虚拟环境 | venv（Python 3.12） |
| 操作系统 | Windows |

### 前端组件本地化路径

所有前端组件已本地化，不引用互联网资源：

| 组件 | 本地路径 | 说明 |
|------|----------|------|
| Bootstrap | `app/static/dist/bootstrap-5.3.8-dist/` | 响应式框架 |
| Font Awesome | `app/static/dist/fontawesome-free-5.15.4-web/` | 图标库 |
| Layui | 待提供 | UI 组件库 |

## 项目目录结构

```
cnAgentOS/
├── app.py                           # 主入口文件（服务器容器）
├── app.md                           # 项目目录结构说明文档
├── test.py                          # 单元测试/临时测试脚本
├── README.md                        # 项目说明文档（本文件）
│
├── app/                             # 应用核心代码包（MVC架构）
│   ├── __init__.py                  # 标识app为Python包
│   │
│   ├── controllers/                 # 控制层（C - Controller）
│   │   ├── __init__.py              # 标识controllers为Python包
│   │   ├── base.py                  # 基础Handler类（统一登录状态获取逻辑）
│   │   ├── auth.py                  # 认证相关控制器（登录、注册、退出）
│   │   └── home.py                  # 首页控制器
│   │
│   ├── models/                      # 模型层（M - Model）
│   │   ├── __init__.py              # 标识models为Python包
│   │   ├── db.py                    # 数据库连接与建表（DDL/ORM逻辑）
│   │   └── user.py                  # 用户相关数据模型（UserRepository）
│   │
│   ├── templates/                   # 视图层（V - View / 模板）
│   │   ├── base.html                # 基础模板（所有页面继承此模板）
│   │   ├── index.html               # 后台首页模板
│   │   ├── login.html               # 登录页模板
│   │   └── register.html            # 注册页模板（空文件，待开发）
│   │
│   └── static/                      # 静态资源目录
│       ├── css/                     # 样式文件
│       │   └── base.css             # 基础样式表
│       └── js/                      # JavaScript脚本
│           └── base.js              # 基础脚本
│
├── database/                        # SQLite数据库文件目录
│   └── app.db                       # 自动生成的SQLite数据库文件
│
└── venv/                            # Python 虚拟环境（python -m venv venv）
    ├── Scripts/                     # Windows下的脚本和可执行文件
    │   ├── activate.bat             # 激活虚拟环境（CMD）
    │   ├── Activate.ps1             # 激活虚拟环境（PowerShell）
    │   ├── python.exe               # Python解释器
    │   └── deactivate.bat           # 退出虚拟环境
    └── Lib/                         # 第三方库安装位置
        └── site-packages/           # 安装的Python包（tornado, pip等）
```

## 架构设计：MVC 模式

### 架构分层说明

本项目严格遵循 MVC（Model-View-Controller）三层架构：

#### 1. Controller 控制层 (`app/controllers/`)

**职责**：接收 HTTP 请求、处理表单输入、调用 Model 层、渲染 View 层或执行跳转。

**核心类**：

- **`BaseHandler`** (`base.py`)
  - 继承自 `tornado.web.RequestHandler`
  - 提供统一的登录状态认证机制
  - 实现 `get_current_user()` 方法：通过 secure cookie 获取当前登录用户名
  - 配合 `@tornado.web.authenticated` 装饰器使用，未登录自动跳转到登录页

- **`LoginHandler`** (`auth.py`)
  - 路由：`/auth/login`
  - `GET` 方法：渲染登录页面（`login.html`）
  - `POST` 方法：校验用户名和密码，通过后写入 secure cookie 并跳转到首页
  - 错误处理：用户名/密码为空或错误时，渲染登录页并显示错误信息

- **`LogoutHandler`** (`auth.py`)
  - 路由：`/auth/logout`
  - `POST` 方法：清除 cookie 并重定向到登录页

- **`IndexHandler`** (`home.py`)
  - 路由：`/`
  - `GET` 方法：需要登录认证（`@tornado.web.authenticated`）
  - 渲染后台首页模板（`index.html`）

#### 2. Model 模型层 (`app/models/`)

**职责**：数据库连接管理、数据表结构定义、业务逻辑和数据访问。

**核心类**：

- **`db.py`**（数据库模块）
  - `get_connection()`: 获取 SQLite 数据库连接（返回 `sqlite3.Row` 工厂，支持字典式访问）
  - `init_db()`: 初始化数据库，创建 `users` 表（如果不存在）
  - `DB_PATH`: 数据库文件路径（`database/app.db`）
  - `_project_root()`: 获取项目根目录的辅助函数

- **`user.py`**（用户模块）
  - **`UserRepository`** 类：用户数据访问对象
    - `_hash_password(password, salt)`: 使用 PBKDF2-HMAC-SHA256 算法加密密码（100,000 次迭代）
    - `create_user(username, password)`: 创建新用户（自动生成 salt 和 password_hash）
    - `get_user_by_username(username)`: 根据用户名查询用户信息
    - `vertify_user(username, password)`: 验证用户名和密码是否正确

**数据库表结构 - users 表**：
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    create_ata TEXT NOT NULL DEFAULT(datetime('now'))
);
```

> **注意**：`create_ata` 字段名可能存在拼写错误（应为 `create_at`），后续开发时可修正。

#### 3. View 视图层 (`app/templates/` 和 `app/static/`)

**职责**：页面展示、用户交互界面、静态资源管理。

**模板引擎**：Tornado 内置模板引擎（支持继承、变量替换、控制结构）

**核心模板**：

- **`base.html`**（基础模板）
  - HTML5 文档结构
  - 设置 UTF-8 编码和移动端视口
  - 引入基础 CSS（`css/base.css`）和 JS（`js/base.js`）
  - 定义 `{% block body %}` 区块供子模板重写
  - 使用 `{{title}}` 变量设置页面标题

- **`login.html`**（登录页）
  - 继承 `base.html`
  - 包含用户名和密码输入框
  - 表单提交到 `/auth/login`（POST 方法）
  - 包含 XSRF 防护令牌（`{% module xsrf_form_html() %}`）
  - 显示错误信息（如果有）

- **`index.html`**（后台首页）
  - 继承 `base.html`
  - 显示登录用户名
  - 包含退出登录按钮（POST 到 `/auth/logout`）

- **`register.html`**（注册页）
  - 当前为空文件，待开发

**静态资源**：

- **`css/base.css`**：基础样式表（清除默认边距，设置页面高度）
- **`js/base.js`**：基础脚本（当前仅包含 `console.log("加载了js")`）
- **`dist/`**：第三方前端组件库（本地化）
  - `bootstrap-5.3.8-dist/` - Bootstrap 响应式框架
  - `fontawesome-free-5.15.4-web/` - Font Awesome 图标库
  - Layui 2.13.6 - 待提供

### 路由配置

路由定义在 `app.py` 的 `make_app()` 函数中：

| 路由路径 | 处理类 | 方法 | 需要登录 | 说明 |
|----------|--------|------|----------|------|
| `/` | `IndexHandler` | GET | 是 | 后台首页 |
| `/auth/login` | `LoginHandler` | GET, POST | 否 | 登录页/登录提交 |
| `/auth/logout` | `LogoutHandler` | POST | 否 | 退出登录 |

### 应用配置

配置在 `app.py` 的 `settings` 字典中定义：

```python
settings = dict(
    template_path = os.path.join(base_url, "app", "templates"),  # 模板路径
    static_path = os.path.join(base_url, "app", "static"),       # 静态文件路径
    cookie_secret = "demo-cookie-secret-change-me",              # Cookie 加密密钥
    login_url = "/",                                             # 登录页URL
    xsrf_cookies = True,                                         # 启用 XSRF 防护
    debug = True                                                 # 调试模式
)
```

> **安全提示**：`cookie_secret` 当前为演示值，生产环境必须更换为强随机密钥。

## 核心功能详解

### 1. 登录认证流程

```
用户访问 /auth/login (GET)
    ↓
渲染 login.html 模板
    ↓
用户输入用户名和密码并提交 (POST)
    ↓
LoginHandler.post() 接收表单数据
    ↓
检查用户名和密码是否为空
    ↓
UserRepository.vertify_user(username, password)
    ↓ (内部流程)
    ├─ get_user_by_username(username) → 查询用户记录
    ├─ 获取 salt → 转换为 bytes
    └─ _hash_password(password, salt) → 与 password_hash 比较
    ↓
验证成功 → set_secure_cookie("username", username) → redirect("/")
验证失败 → 渲染 login.html 并显示错误信息
```

### 2. 登录状态验证

- Tornado 通过 `@tornado.web.authenticated` 装饰器实现
- 当请求到达需要认证的 Handler 时：
  1. 调用 `BaseHandler.get_current_user()`
  2. 读取 secure cookie 中的 `username`
  3. 如果存在，返回用户名（已登录）
  4. 如果不存在，重定向到 `login_url`（当前配置为 `/`）

### 3. 密码加密机制

- **算法**：PBKDF2-HMAC-SHA256
- **迭代次数**：100,000 次
- **Salt**：16 字节随机值（使用 `secrets.token_bytes(16)` 生成）
- **存储格式**：
  - `salt`：十六进制字符串
  - `password_hash`：十六进制字符串

### 4. XSRF 防护

- Tornado 启用 `xsrf_cookies = True`
- 所有 POST 表单必须包含 `{% module xsrf_form_html() %}`
- 框架自动验证 XSRF 令牌

## 开发环境

### 虚拟环境

```bash
# 创建虚拟环境（已存在）
python -m venv venv

# 激活虚拟环境（PowerShell）
.\venv\Scripts\Activate.ps1

# 激活虚拟环境（CMD）
.\venv\Scripts\activate.bat
```

### 启动服务器

```bash
# 确保在虚拟环境中
python app.py
```

**服务器信息**：
- **端口**：10086
- **进程数**：自动匹配 CPU 核心数
- **访问地址**：http://localhost:10086

### 依赖安装

当前已安装的依赖：
- `tornado==6.5.5`

如需添加新依赖：
```bash
pip install <package_name>
```

建议后续创建 `requirements.txt` 文件管理依赖。

## 测试脚本

`test.py` 用于单元测试和临时测试：

```python
from app.models.db import init_db
from app.models.user import UserRepository

init_db()
print("条件查询：", UserRepository.get_user_by_username())
print("登录验证：", UserRepository.vertify_user("admin", "123456"))
```

**运行测试**：
```bash
python test.py
```

## 已实现功能

| 功能 | 状态 | 说明 |
|------|------|------|
| 用户登录 | 已完成 | 支持用户名密码验证，secure cookie 保存登录态 |
| 登录态认证 | 已完成 | 基于 `@tornado.web.authenticated` 装饰器 |
| 退出登录 | 已完成 | 清除 cookie 并重定向 |
| 密码加密 | 已完成 | PBKDF2-HMAC-SHA256 + 随机 salt |
| XSRF 防护 | 已完成 | 全局启用，表单自动验证 |
| 模板继承 | 已完成 | base.html 基础模板 |
| 数据库初始化 | 已完成 | 自动创建 users 表 |
| 用户注册 | 待开发 | register.html 为空，后端逻辑未实现 |

## 待开发功能（AI 智能瞭望与智能问数系统）

根据项目目标，后续需要开发的功能包括：

### 1. 用户注册功能
- 完善 `register.html` 模板
- 实现 `RegisterHandler`
- 调用 `UserRepository.create_user()` 创建用户

### 2. AI 智能瞭望系统
- 数据采集与监控模块
- 智能分析与预警功能
- 数据可视化展示

### 3. 智能问数系统
- 自然语言查询接口
- SQL 生成与执行引擎
- 查询结果展示与导出

### 4. 其他可能需要开发的功能
- 用户权限管理
- 数据管理后台
- 系统配置管理
- 日志记录与审计

## 开发注意事项

### 1. 代码规范
- 遵循 MVC 架构，不要在各层之间交叉引用
- Controller 只负责接收请求、调用 Model、渲染 View
- Model 处理所有业务逻辑和数据访问
- View 只负责展示，不包含业务逻辑

### 2. 安全注意事项
- **Cookie 密钥**：生产环境必须更换 `cookie_secret`
- **密码安全**：已使用 PBKDF2 加密，不要存储明文密码
- **XSRF 防护**：所有 POST 表单必须包含 XSRF 令牌
- **SQL 注入防护**：使用参数化查询（当前已实现）

### 3. 数据库扩展
- 当前使用 SQLite3，代码结构支持扩展到 MySQL/PostgreSQL
- 扩展时只需修改 `db.py` 中的连接逻辑
- 建议使用 SQLAlchemy 等 ORM 框架进行更复杂的数据库操作

### 4. 静态资源
- 使用 `{{static_url('css/base.css')}}` 引入静态文件
- Tornado 自动为静态文件添加版本缓存控制

### 5. 模板语法
- 变量输出：`{{variable}}`
- 控制结构：`{% if condition %}...{% end %}`
- 循环：`{% for item in items %}...{% end %}`
- 模板继承：`{% extends "base.html" %}`
- 区块定义：`{% block body %}...{% end %}`
- 模块调用：`{% module xsrf_form_html() %}`

## 已知问题/待修复项

| 问题 | 文件 | 说明 |
|------|------|------|
| `create_ata` 字段名拼写错误 | `db.py` | 应为 `create_at` |
| `vertify_user` 方法名拼写错误 | `user.py` | 应为 `verify_user` |
| `IntegityError` 拼写错误 | `user.py` | 应为 `IntegrityError` |
| `register.html` 为空 | 模板文件 | 需要实现注册页面 |
| 注册功能未实现 | `auth.py` | 需要实现 `RegisterHandler` |
| `cookie_secret` 为演示值 | `app.py` | 生产环境需更换 |
| `get_user_by_username()` 无参数调用 | `test.py` | 测试代码不完整 |
| `LoginHandler.post()` 中 401 状态码逻辑错误 | `auth.py` | 验证成功后返回了 401 |

## 快速参考

### 添加新路由
```python
# 1. 在 controllers/ 中创建新的 Handler
# 2. 在 app.py 中导入并添加到路由列表
(r"/new-route", NewHandler),
```

### 添加新模板
```html
<!-- 1. 在 templates/ 中创建 HTML 文件 -->
<!-- 2. 继承 base.html -->
{% extends "base.html" %}
{% block body %}
    <!-- 页面内容 -->
{% end %}
```

### 添加新模型
```python
# 1. 在 models/ 中创建新的 Python 文件
# 2. 定义数据访问类和方法
# 3. 如需新表，在 db.py 的 init_db() 中添加 CREATE TABLE 语句
```

### 添加新静态文件
```
<!-- 1. 在 static/ 对应目录添加文件 -->
<!-- 2. 模板中使用 {{static_url('路径')}} 引用 -->
<link rel="stylesheet" href="{{static_url('css/new-style.css')}}">
```

## 开发流程建议

1. **明确需求**：确认要开发的功能模块
2. **设计数据库**：在 `db.py` 中添加新表结构
3. **编写 Model**：在 `models/` 中实现数据访问逻辑
4. **编写 Controller**：在 `controllers/` 中实现请求处理
5. **编写 View**：在 `templates/` 中实现页面展示
6. **添加路由**：在 `app.py` 中注册新路由
7. **测试验证**：使用 `test.py` 或浏览器测试功能
8. **代码审查**：检查安全性和代码规范

## 联系与支持

本项目为 AI 智能瞭望与智能问数系统的基础框架，后续功能将根据需求文档逐步开发完善。
