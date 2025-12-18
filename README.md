# Codepenget

一个使用 Python 3.11 开发的命令行工具，用于从 CodePen 下载完整的项目 ZIP 包。

## ✨ 特性

- 一键导出 CodePen 项目
- 下载原始 ZIP 文件，保持文件结构
- 交互式登录管理
- 使用 Playwright 绕过反爬检测
- 大窗口操作界面

## 🛠️ 安装

### 环境要求
- Python 3.11
- Chrome 或 Chromium 浏览器

### 安装步骤
```bash
# 创建虚拟环境
python3.11 -m venv codepenget-env

# 激活虚拟环境 (macOS/Linux)
source codepenget-env/bin/activate

# 激活虚拟环境 (Windows)
# codepenget-env\Scripts\activate

# 安装依赖
pip install playwright
playwright install chromium

# 安装 codepenget
pip install -e .
```

## 🚀 使用方法

### 基本命令
```bash
codepenget "https://codepen.io/用户名/pen/PEN_ID"
```

### 示例
```bash
codepenget "https://codepen.io/cbolson/pen/JoXQJNq"
```

### 指定下载目录
```bash
codepenget "https://codepen.io/用户名/pen/PEN_ID" --dir /自定义/下载/路径
```

## 📖 首次使用流程

1. 运行命令后，浏览器窗口自动打开
2. 在浏览器中登录 CodePen 账号
3. 登录成功后，右上角显示头像
4. 切换回终端窗口
5. 输入 `y` 并按回车继续
6. 工具自动完成导出和下载

首次登录后，会话信息会保存在 `~/.codepenget_auth.json` 文件中，后续使用无需重复登录。

## 📁 项目结构

```
codepenget/
├── setup.py                 # 项目安装配置
├── README.md               # 本文档
├── .gitignore             # Git忽略文件
└── codepenget/            # 主包目录
    ├── __init__.py
    ├── utils.py           # 核心逻辑
    └── endpoints.py       # 命令行接口
```

## 🔧 技术细节

- **Python 3.11**: 使用最新稳定版 Python
- **Playwright**: 浏览器自动化，避免反爬检测
- **异步编程**: 使用 asyncio 提高效率
- **登录状态管理**: 安全的会话保存机制

## ❓ 常见问题

### 找不到 Export 按钮？
- 确保已成功登录（右上角显示头像）
- 确认 Pen 是公开可访问的

### 如何重新登录？
```bash
# 删除登录状态文件
rm ~/.codepenget_auth.json
# 重新运行工具
```

### 下载的文件在哪里？
默认下载到 `./codepen_exports/` 目录

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request