# Fluent-Toys

![Fluent-Toys Poster](poster.jpg)

基于 **PySide6** 与 **PySide6-Fluent-Widgets** 重构的现代化 Windows 11 Fluent Design 桌面小工具合集，支持 Mica 云母背景、浅色/深色主题无缝切换，内置统一启动器与独立子应用入口。

## 包含应用

1. **Fluent 计算器 (`fluent-calculator`)**
   - **标准计算**：基于 Python `ast` 的安全表达式求值器（杜绝 `eval()` 风险），支持括号、乘方、取模与可点击复用的历史记录
   - **单位换算**：覆盖温度、长度、面积、体积、重量、速度、压力、能量 8 大类，基于基准单位实现任意单位对互转与一键互换
   - **进制转换**：支持二进制、八进制、十进制、十六进制与 Base64 实时转换（支持 `0`、负数及 `0x`/`0b`/`0o` 前缀）与一键复制
   - **AI 经济计算**：使用后台线程异步调用 OpenAI 兼容接口（默认 DeepSeek `deepseek-flash`），结合安全 AST 求值完成自然语言经济计算

2. **Fluent 拼图游戏 (`fluent-puzzle`)**
   - 统一参数化拼图引擎，支持 **3×3（简单）**、**4×4（普通）**、**5×5（困难）**
   - 保证每次打乱数学可解且非已完成态
   - 内置原创无版权关卡图片并支持导入本地图片，提供计时、计步、撤销一步、原图预览、一键还原以及键盘方向键 / `WASD` 操作

3. **Shizuku Editor 多文档文本编辑器 (`fluent-editor`)**
   - 多标签页富文本 / 纯文本编辑（支持 `.txt` / `.md` / `.html` 自动识别与 UTF-8 / GB18030 编码回退）
   - 常用格式工具栏（字体、字号、加粗、颜色、对齐、缩放、撤销/重做）与全文搜索上下匹配导航
   - 集成异步 AI 写作指令（续写、总结、头脑风暴、润色检查）及独立 **AI 写作助手 · 雫** 对话与右侧写作画布（支持一键复制或插入当前文档）

## 环境与依赖

- Python **3.10+**
- 核心依赖：`PySide6`、`PySide6-Fluent-Widgets`、`openai`

推荐使用 [uv](https://docs.astral.sh/uv/) 在项目独立虚拟环境中运行，避免污染系统 Python：

```bash
# 安装依赖（仅创建项目局部 .venv）
uv sync

# 启动统一应用中心
uv run fluent-toys

# 或直接启动指定子应用
uv run fluent-calculator
uv run fluent-puzzle
uv run fluent-editor

# 也可以通过根目录 main.py 启动
uv run python main.py [hub|calculator|puzzle|editor]
```

使用 `pip` 安装（建议在独立 venv 中执行）：

```bash
pip install -e .
fluent-toys
```

## AI 接口配置

所有 AI 功能均采用 OpenAI 兼容协议，默认接入 DeepSeek：

- 默认 `Base URL`：`https://api.deepseek.com`
- 默认模型：`deepseek-flash`

可通过以下任一方式配置 API Key（不会写入代码仓库）：

1. 在任意窗口左侧 **设置 -> AI 接口配置** 中填写并保存（持久化到系统用户配置目录）；
2. 设置环境变量：`FLUENT_TOYS_API_KEY`、`DEEPSEEK_API_KEY` 或 `OPENAI_API_KEY`（可选 `OPENAI_BASE_URL`、`OPENAI_MODEL`）。

## 开发与测试

```bash
uv sync --dev
uv run ruff check src tests main.py
uv run pytest
```

## 打包为可执行文件

```bash
uv sync --extra build
uv run pyinstaller --noconfirm --windowed --name FluentToys --add-data "src/fluent_toys/resources;fluent_toys/resources" main.py
```
