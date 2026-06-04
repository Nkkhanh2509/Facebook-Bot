# 🤖 FBChat-V2 Python Bot

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg?style=for-the-badge&logo=python&logoColor=white" alt="Python Version" />
  <img src="https://img.shields.io/badge/Platform-Facebook-blue.svg?style=for-the-badge&logo=facebook&logoColor=white" alt="Platform" />
  <img src="https://img.shields.io/badge/Protocol-MQTT-orange.svg?style=for-the-badge&logo=mqtt&logoColor=white" alt="Protocol" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" alt="License" />
</p>

---

## 🌍 Language Options / Chọn Ngôn Ngữ / 选择语言
- [🇻🇳 Tiếng Việt](#-tiếng-việt)
- [🇺🇸 English](#-english)
- [🇨🇳 简体中文](#-简体中文)

---

# 🇻🇳 Tiếng Việt

Hệ thống chatbot Facebook tối ưu viết bằng ngôn ngữ Python với kiến trúc module hoá cao cấp, tự động quản lý đăng nhập và tích hợp nhiều tính năng giải trí lẫn quản trị nhóm chuyên nghiệp.

## 📁 Cấu Trúc Thư Mục Dự Án
```text
├── config.json             # Cấu hình bot chính (Tên, Prefix, Owner ID)
├── cookie.json             # Lưu trữ Session Cookie đăng nhập
├── autologin.json          # Thông tin tài khoản để tự động lấy cookie & giải mã 2FA
├── cookies.txt             # Định dạng cookies phụ trợ nếu có
├── main.py                 # File khởi chạy chính của hệ thống bot
├── requirements.txt        # Các thư viện Python cần thiết
├── _core/                  # Lõi hệ thống (Quản lý đăng nhập, vẽ ảnh, session)
├── _events/                # Lắng nghe các sự kiện nhóm (Tham gia, rời nhóm, v.v.)
├── _features/              # Các chức năng cốt lõi tương tác với Facebook API
├── _messaging/             # API xử lý gửi nhận tin nhắn, tệp đính kèm, reaction
└── _modules/               # Các module chức năng và lệnh (Commands)
```

## 🛠️ Hướng Dẫn Setup & Chạy Bot

### Bước 1: Cài đặt thư viện yêu cầu
Mở Command Prompt / Terminal tại thư mục bot và cài đặt các dependencies:
```bash
pip install -r requirements.txt
```

### Bước 2: Điền thông tin cấu hình đăng nhập
Bạn chọn 1 trong 2 cách sau:
*   **Cách 1:** Điền cookie Facebook của tài khoản bot vào `cookie.json`.
*   **Cách 2:** Điền email, mật khẩu Facebook và mã khóa 2FA bảo mật vào `autologin.json` để bot tự động đăng nhập và cập nhật cookie.

### Bước 3: Khởi chạy bot
Chạy lệnh sau để khởi chạy bot Facebook:
```bash
python main.py
```

## 📦 Cấu Trúc Viết Module Mới (Tạo Lệnh)
Để tạo thêm câu lệnh mới, bạn chỉ cần tạo một file Python (ví dụ: `ghep.py`) bên trong thư mục `_modules/`. Dưới đây là khung mẫu code chuẩn:

```python
from typing import Any
from _modules._common import safe_send

def cmd_test(bot: Any, snap: Any, arg: str) -> None:
    # bot: đối tượng bot chứa các phương thức tương tác
    # snap: dữ liệu sự kiện tin nhắn thời gian thực
    # arg: phần nội dung văn bản sau tên lệnh
    safe_send(bot, snap, f"Phản hồi: {arg}")

# Đóng gói và đăng ký câu lệnh vào bot
COMMANDS = {"test": cmd_test}
ALIASES = {"checktest": "test"}

# Thông tin trợ giúp hiển thị trong bảng điều khiển /menu
HELP_INFO = {
    "test": {
        "desc": "Mô tả ngắn gọn tính năng của lệnh.",
        "usage": "{p}test <nội dung>",
        "example": "{p}test Hello world",
    }
}
```

## ⚙️ Chi Tiết Cấu Hình Hệ Thống

### 1. File Đăng Nhập Cookie (`cookie.json`)
```json
{
  "cookies": "c_user=...; xs=...; datr=...;"
}
```

### 2. File Đăng Nhập Tự Động (`autologin.json`)
```json
{
  "fb_email": "tài_khoản_facebook@gmail.com",
  "fb_password": "mật_khẩu_của_bạn",
  "fb_2fa": "mã_khóa_bí_mật_2fa_totp",
  "save_cookies": true
}
```

### 3. File Cấu Hình Bot (`config.json`)
```json
{
  "botName": "Minato👽",
  "prefix": "/",
  "ownerID": [
    "61574596121645"
  ],
  "version": "0.0.1",
  "youtube_cookiefile": ""
}
```

## 🚀 Danh Sách Lệnh & Tính Năng (`_modules/`)

| Lệnh | Chức năng | Phân Quyền |
| :--- | :--- | :--- |
| `/kick` | Trục xuất thành viên khỏi nhóm chat (Hỗ trợ tag, reply, UID) | Admin / QTV Nhóm |
| `/kick all` | Trục xuất toàn bộ thành viên trong nhóm | Owner |
| `/pending` | Xem và duyệt danh sách tin nhắn chờ | Owner / Admin |
| `/out` | Lệnh rời nhóm chat hiện tại hoặc nhóm chat chỉ định theo ID | Owner / Admin |
| `/note` | Quản lý ghi chú bot trên Facebook | Owner / Admin |
| `/qtvonly` | Bật/tắt chế độ chỉ Quản trị viên mới được sử dụng bot | Admin / QTV Nhóm |
| `/reload` | Tải lại toàn bộ cấu trúc module lập tức không cần restart bot | Owner / Admin |
| `/rnbot` | Thay đổi biệt danh (nickname) của bot trong nhóm chat | Admin / QTV Nhóm |
| `/system` | Xem chi tiết phần cứng hệ thống (CPU, RAM, Uptime, Ping) | Mọi người |
| `/ghep` | Ghép đôi Tinder VIP (giao diện gradient, bóng mờ mịn, heart gif) | Mọi người |
| `/tarot` | Bói bài Tarot hàng ngày ngẫu nhiên | Mọi người |
| `/tiktok` | Tìm kiếm hoặc tải video từ TikTok | Mọi người |
| `/menu` | Hiển thị bảng danh sách các lệnh đang có kèm hướng dẫn | Mọi người |
| `/help` | Hướng dẫn chi tiết cách dùng từng lệnh cụ thể | Mọi người |
| `/listqtv` | Liệt kê danh sách tất cả các Quản trị viên của nhóm chat | Mọi người |
| `/unsend` | Gỡ tin nhắn của bot | Mọi người |
| `/uid` | Lấy UID Facebook của người dùng (tag, reply) | Mọi người |
| `/ping` | Tag tất cả thành viên trong nhóm kèm thông điệp | Mọi người |
| `/say` | Bot trả lời lại thông tin vừa nhập hoặc chuyển text -> giọng nói | Mọi người |
| `/echo` | Phản hồi lại tin nhắn theo yêu cầu | Mọi người |

## 🛠️ Nguyên Lý Hoạt Động
- **Luồng Khởi Chạy:** `main.py` nạp cấu hình và cookies từ `cookie.json`. Nếu hết hạn, bot dùng `autologin.json` tự động đăng nhập & cập nhật cookie.
- **Thread Listener:** Tạo một thread chạy song song kết nối MQTT thời gian thực của Facebook.
- **Xử lý sự kiện:** Luồng chính liên tục thăm dò các sự kiện tin nhắn qua hàm `_poll_once`.
- **Nạp Động Module:** Tự động quét và đăng ký các lệnh từ thư mục `_modules/` khi khởi động hoặc gọi `/reload`.

---

# 🇺🇸 English

A highly optimized Facebook chatbot system written in Python, featuring a premium modular architecture, automatic login management, entertainment commands, and professional group administration features.

## 📁 Directory Structure
```text
├── config.json             # Main configuration (Bot Name, Prefix, Owner ID)
├── cookie.json             # Stores login session cookies
├── autologin.json          # Account credentials for auto-login & 2FA resolution
├── cookies.txt             # Auxiliary cookies format if any
├── main.py                 # Bot startup script
├── requirements.txt        # Required Python libraries
├── _core/                  # Engine core (Authentication, image rendering, session)
├── _events/                # Group events listeners (Member join, leave, etc.)
├── _features/              # Core functions interacting with Facebook API
├── _messaging/             # API for sending/receiving messages, attachments, reactions
└── _modules/               # Commands and features modules
```

## 🛠️ Setup & Running Instructions

### Step 1: Install Dependencies
Open your Command Prompt / Terminal in the project root and install the required modules:
```bash
pip install -r requirements.txt
```

### Step 2: Configure Authentication credentials
Choose one of the following methods:
*   **Method 1:** Insert your Facebook cookies string into `cookie.json`.
*   **Method 2:** Fill your Facebook account credentials & 2FA secret key in `autologin.json` for automatic session generation.

### Step 3: Run the Bot
Execute the main script to start listening for events:
```bash
python main.py
```

## 📦 Creating Custom Commands (Module Structure)
To create a new custom command, add a Python script (e.g. `ghep.py`) in `_modules/`. Use the following programming structure:

```python
from typing import Any
from _modules._common import safe_send

def cmd_test(bot: Any, snap: Any, arg: str) -> None:
    # bot: SimpleBot instance with FB helpers
    # snap: Dictionary containing live chat message event
    # arg: Text arguments following the command prefix
    safe_send(bot, snap, f"Response: {arg}")

COMMANDS = {"test": cmd_test}
ALIASES = {"checktest": "test"}

HELP_INFO = {
    "test": {
        "desc": "Short description of what the command does.",
        "usage": "{p}test <arguments>",
        "example": "{p}test Hello world",
    }
}
```

## ⚙️ Authentication Setup

### 1. Manual Login via Cookie (`cookie.json`)
```json
{
  "cookies": "c_user=...; xs=...; datr=...;"
}
```

### 2. Auto Login (`autologin.json`)
```json
{
  "fb_email": "your_email@gmail.com",
  "fb_password": "your_password",
  "fb_2fa": "2fa_totp_secret_key",
  "save_cookies": true
}
```

## 🚀 Command List (`_modules/`)

| Command | Description | Permission |
| :--- | :--- | :--- |
| `/kick` | Kick members from group chat (Supports tag, reply, UID) | Admin / Group Admin |
| `/kick all` | Kick all members in the group chat | Owner |
| `/pending` | Review and approve message requests | Owner / Admin |
| `/out` | Leave the current group or a specific thread by ID | Owner / Admin |
| `/note` | Manage bot notes on Facebook | Owner / Admin |
| `/qtvonly` | Toggle admin-only command execution mode | Admin / Group Admin |
| `/reload` | Reload all modules immediately without restarting | Owner / Admin |
| `/rnbot` | Change the bot's nickname in the group | Admin / Group Admin |
| `/system` | View system status (CPU, RAM, Uptime, Ping) | Everyone |
| `/ghep` | Tinder VIP Matchmaking (Beautiful gradient card, blur shadows) | Everyone |
| `/tarot` | Daily Tarot reading | Everyone |
| `/tiktok` | Search and download TikTok videos | Everyone |
| `/menu` | Display list of commands with usage | Everyone |
| `/help` | Detailed usage instructions for a specific command | Everyone |
| `/listqtv` | List all Administrators of the current group chat | Everyone |
| `/unsend` | Unsend bot messages | Everyone |
| `/uid` | Get the user's Facebook UID (tag, reply) | Everyone |
| `/ping` | Tag all members in the group with a custom message | Everyone |
| `/say` | Text-to-Speech or echo input message | Everyone |

---

# 🇨🇳 简体中文

基于 Python 编写的 Facebook 聊天机器人系统。支持高级模块化架构、自动登录管理、娱乐互动命令以及专业的群组管理功能。

## 📁 目录结构
```text
├── config.json             # 主配置文件（Bot 名称、前缀、所有者 ID）
├── cookie.json             # 存储登录会话 Cookie
├── autologin.json          # 账户凭据，用于自动登录和 2FA 双重认证
├── cookies.txt             # 辅助 Cookie 格式（可选）
├── main.py                 # Bot 启动主程序
├── requirements.txt        # 依赖库列表
├── _core/                  # 核心模块（登录、图片渲染、会话管理）
├── _events/                # 群组事件监听（成员加入、退出等）
├── _features/              # Facebook API 交互功能
├── _messaging/             # 消息发送/接收、附件及反应 API
└── _modules/               # 命令和功能模块
```

## 🛠️ 安装与运行指南

### 第一步：安装依赖库
在机器人主目录下打开终端/命令行，并运行以下安装指令：
```bash
pip install -r requirements.txt
```

### 第二步：配置登录信息
可任选以下其中一种方式：
*   **方法一：** 直接将 Facebook 网页版 Cookie 粘贴到 `cookie.json`。
*   **方法二：** 在 `autologin.json` 填入您的 Facebook 账号、密码及双重验证 2FA 密匙以实现自动登录。

### 第三步：运行机器人
执行以下指令启动机器人系统：
```bash
python main.py
```

## 📦 编写自定义命令（模块结构）
如果想要新增指令，只需在 `_modules/` 目录下创建一个新的 Python 文件（例如 `ghep.py`）。框架代码如下：

```python
from typing import Any
from _modules._common import safe_send

def cmd_test(bot: Any, snap: Any, arg: str) -> None:
    # bot: SimpleBot 对象，包含各种 Facebook API 接口
    # snap: 字典，包含实时接收的聊天信息事件
    # arg: 指令前缀后面的文本参数
    safe_send(bot, snap, f"回复内容: {arg}")

COMMANDS = {"test": cmd_test}
ALIASES = {"checktest": "test"}

HELP_INFO = {
    "test": {
        "desc": "指令功能简短描述。",
        "usage": "{p}test <参数>",
        "example": "{p}test Hello world",
    }
}
```

## ⚙️ 登录配置说明

### 1. 手动 Cookie 登录 (`cookie.json`)
```json
{
  "cookies": "c_user=...; xs=...; datr=...;"
}
```

### 2. 自动登录 & 获取 Cookie (`autologin.json`)
```json
{
  "fb_email": "your_account@gmail.com",
  "fb_password": "your_password",
  "fb_2fa": "2fa_totp_secret_key",
  "save_cookies": true
}
```

## 🚀 命令列表 (`_modules/`)

| 命令 | 功能说明 | 权限要求 |
| :--- | :--- | :--- |
| `/kick` | 将成员移出群组（支持艾特、回复、UID） | 管理员 / 群管理员 |
| `/kick all` | 清空群组（移出所有群成员） | 所有者 (Owner) |
| `/pending` | 查看并同意待处理的消息请求 | 所有者 / 管理员 |
| `/out` | 退出当前群组或指定群组 ID | 所有者 / 管理员 |
| `/note` | 管理 Facebook 上的 Bot 备忘录 | 所有者 / 管理员 |
| `/qtvonly` | 开启/关闭仅管理员可用 Bot 模式 | 管理员 / 群管理员 |
| `/reload` | 立即重载所有功能模块（无需重启） | 所有者 / 管理员 |
| `/rnbot` | 更改 Bot 在群组中的群昵称 | 管理员 / 群管理员 |
| `/system` | 查看服务器系统硬件状态 (CPU, RAM, 运行时间) | 所有人 |
| `/ghep` | Tinder VIP 极速匹配（炫酷渐变卡片、高清模糊阴影） | 所有人 |
| `/tarot` | 每日塔罗牌占卜测试 | 所有人 |
| `/tiktok` | 搜索并下载抖音/TikTok无水印视频 | 所有人 |
| `/menu` | 显示指令菜单和用法说明 | 所有人 |
| `/help` | 查询具体命令的详细帮助说明 | 所有人 |
| `/listqtv` | 列出当前群组的所有管理员列表 | 所有人 |
| `/unsend` | 撤回 Bot 发送的消息 | 所有人 |
| `/uid` | 获取用户的 Facebook 唯一识别码 (UID) | 所有人 |
| `/ping` | 艾特群内全体成员并附加自定义内容 | 所有人 |
| `/say` | 文字转语音 (TTS) 或直接复读输入内容 | 所有人 |

---

## 📞 Contact & Credits / Liên Hệ / 联系方式

- **Developer / Owner:** Vũ Tài
- **Facebook Profile:** [Vũ Tài (Staw01)](https://web.facebook.com/Staw01)
