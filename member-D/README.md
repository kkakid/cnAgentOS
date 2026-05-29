# 成员D — 即时通信核心

**分支：** `feature/im-core`
**角色：** IM系统核心开发者，负责聊天引擎、通讯录、文件消息。

## 快速开始

```bash
cd member-D
pip install -r requirements.txt
python app.py
# 浏览器打开 http://localhost:10086/im
```

## 你拥有的文件（全部新建）

```
app/controllers/im_chat.py          # 聊天页面 + 消息收发 API
app/controllers/im_contact.py       # 通讯录 + 好友请求 API
app/controllers/im_file.py          # 文件上传/下载 API
app/models/im_message.py            # 消息 CRUD
app/models/im_conversation.py       # 会话 CRUD（私聊/群聊）
app/models/im_contact.py            # 好友关系 CRUD
app/models/im_file_record.py        # 文件记录 + MD5去重
app/templates/im_entry.html         # 子系统入口
app/templates/im_main.html          # 聊天主界面（会话列表）
app/templates/im_chat.html          # 聊天窗口
app/templates/im_contacts.html      # 通讯录页面
app/static/css/im.css               # IM 整体样式
app/static/js/im_chat.js            # 聊天核心 JS
app/static/js/im_emoji.js           # 表情选择器
```

## 核心任务清单

- [ ] 系统入口（智能问数 / 智能聊天 二选一）
- [ ] 1v1 私聊（SSE轮询）
- [ ] 群聊（多人消息广播）
- [ ] 通讯录管理（好友列表/搜索/添加/删除）
- [ ] 群组创建（从通讯录勾选好友）
- [ ] 文本消息 + Emoji表情 + 文件收发
- [ ] 仿微信聊天UI布局
- [ ] 创建 `schema_d.sql` 和 `routes_d.txt` 提交给成员A
- [ ] 提供 `GET /api/im/stats` 接口供成员F调用

## 跨模块接口

```
→ 调用E: POST /api/im/employee_trigger  (群聊@数字员工触发)
← 提供给F: GET /api/im/stats             (聊天统计数据)
```

**详细操作指南：** `../git-guide.md`
