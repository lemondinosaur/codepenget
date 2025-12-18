# CodePenGet

一个用于批量下载CodePen项目的Python工具，支持并发下载和断点续传。

## 功能特性

- 🔥 **批量下载**：支持从JSON文件批量下载多个CodePen项目
- ⚡ **并发处理**：最多支持10个并发任务（可视化模式限制为6个）
- 📦 **自动解压**：自动解压下载的ZIP文件并按pen_id重命名文件夹
- 🔄 **断点续传**：已存在的项目会自动跳过
- 🔐 **登录状态保存**：只需登录一次，后续自动使用保存的登录状态
- 📊 **进度显示**：使用Rich库显示实时进度和结果统计
- 🎯 **多线程支持**：异步处理提高下载效率

## 安装

### 前置要求
- Python 3.11+
- pip
- Chrome浏览器（推荐）

### 创建虚拟环境（推荐）

```bash
# 创建虚拟环境
python -m venv codepenget-env

# 激活虚拟环境
# Windows:
codepenget-env\Scripts\activate
# Linux/Mac:
source codepenget-env/bin/activate
```

### 安装依赖

```bash
# 安装项目
pip install -e .

# 安装Playwright浏览器
playwright install chromium
```

## 使用方法

### 基本用法

```bash
# 下载单个CodePen项目
codepenget "https://codepen.io/cbolson/pen/JoXQJNq"

# 批量下载（从JSON文件）
codepenget pen_urls.json

# 显示帮助
codepenget --help
```

### JSON文件格式

创建一个包含CodePen URL列表的JSON文件：

```json
[
  "https://codepen.io/Raed-Ennab/pen/XJdZrXO",
  "https://codepen.io/thisanimus/pen/qEZvNMj",
  "https://codepen.io/cbolson/pen/JoXQJNq"
]
```

### 命令选项

```bash
--dir <路径>      指定下载目录（默认为当前目录的codepen_exports文件夹）
--show           显示浏览器窗口（无头模式会失败，建议使用此选项）
--concurrent N   设置并发数（1-10，默认10，show模式限制为6）
```

### 使用示例

```bash
# 下载单个项目到指定目录
codepenget "https://codepen.io/cbolson/pen/JoXQJNq" --dir ./my_pens --show

# 批量下载，限制并发数为8
codepenget pen_urls.json --concurrent 8

# 批量下载，指定目录和并发数
codepenget urls.json --dir ./downloads --concurrent 6 --show
```

## 项目结构

```
codepenget/
├── codepenget/           # Python包目录
│   ├── __init__.py      # 包初始化文件
│   ├── endpoints.py     # 命令行入口和主要逻辑
│   └── utils.py         # 工具函数（登录、导出、解压等）
├── setup.py            # 安装配置文件
└── README.md           # 项目说明文档
```

## 工作原理

1. **登录验证**：首次使用时，工具会打开浏览器要求登录CodePen账户
2. **状态保存**：登录状态会保存在 `~/.codepenget_auth.json`
3. **项目下载**：每个项目通过点击"Export"按钮下载为ZIP文件
4. **自动解压**：下载后自动解压并重命名文件夹为pen_id
5. **进度跟踪**：实时显示下载进度和结果统计

## 注意事项

⚠️ **重要**：由于CodePen网站的限制，无头模式（headless）通常无法成功下载。建议始终使用 `--show` 参数。

⚠️ **并发限制**：为了避免被封禁和减少资源占用：
- 默认最大并发数为10
- 使用 `--show` 时自动限制为6个并发

⚠️ **登录要求**：需要CodePen账户才能下载项目（包括公开项目）

## 输出目录结构

下载完成后，文件将按以下结构组织：

```
codepen_exports/
├── XJdZrXO/
│   ├── dist/
│   │   ├── index.html
│   │   ├── style.css
│   │   └── script.js
│   └── src/
│       ├── index.html
│       ├── style.css
│       └── script.js
├── qEZvNMj/
│   ├── dist/
│   └── src/
└── JoXQJNq/
    ├── dist/
    └── src/
```

## 故障排除

### 常见问题

1. **登录失败**
   - 确保CodePen账户有效
   - 检查网络连接
   - 重新运行命令，工具会提示重新登录

2. **下载失败**
   - 确保URL正确且项目是公开的
   - 使用 `--show` 参数查看浏览器操作过程
   - 检查是否有足够的磁盘空间

3. **并发数过高**
   - 如果遇到请求限制，降低并发数
   - 使用 `--concurrent 3` 等较低数值

### 调试信息

工具会在遇到错误时输出调试信息，包括：
- 当前活动任务状态
- 最近完成的任务结果
- 详细的错误信息

## 许可证

本项目仅供学习和个人使用。请遵守CodePen的使用条款和条件。

## 贡献

欢迎提交Issue和Pull Request来改进这个工具。

## 支持

如果遇到问题，请：
1. 检查README中的故障排除部分
2. 在GitHub上创建Issue
3. 提供详细的错误信息和复现步骤