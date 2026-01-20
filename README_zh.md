# SlideFlow - 高质量自动化 PPT 生成系统

[English](README.md) | 简体中文

SlideFlow 是一个基于 LangGraph 工作流驱动的自动化 PPT 生成系统。它能够根据用户提供的主题，通过互联网深度搜索获取实时内容，结合预设 HTML 模板，最终生成具有高度视觉表现力且**元素可编辑**的 PPTX 文件。

## 🚀 核心特性

- **LangGraph 工作流编排**：采用状态机模式管理 PPT 生成的各个阶段（大纲生成、深度搜索、图片检索、HTML 渲染、PDF 合成、PPT 转换）。
- **互联网深度搜索**：不仅生成大纲，还会针对每个章节进行互联网深度搜索，确保内容丰富且具有时效性。
- **高保真可编辑 PPTX**：
    - **文字可编辑**：生成的 PPT 中的文字均为文本框，支持直接修改字体、大小 and 内容。
    - **图片可编辑**：所有图片（包括插图和背景）均为独立的图片形状，支持移动、缩放和替换。
    - **图标矢量化处理**：自动识别 PDF 中的图标字体（如 MaterialIcons），将其提取为高分辨率透明图像，确保样式与网页完全一致。
- **多模板支持 (Few-shot)**：支持通过 `few_shot` 目录快速扩展不同的设计风格。
- **实时日志流**：支持通过 Flask Stream 实时输出 LLM Prompt 和节点运行日志，方便调试和监控。

## 🏗️ 架构设计

系统主要分为以下几个核心模块：

### 1. 流程编排 ([core/ppt_graph.py](core/ppt_graph.py))
使用 LangGraph 定义了六个核心节点：
- `search_outline`: 生成初步大纲。
- `chapter_content`: 对章节进行深度搜索并生成详细页面内容。
- `image_search`: 自动匹配高清插图并获取比例信息。
- `html_generation`: 基于 Tailwind CSS 模板生成幻灯片网页。
- `pdf_synthesis`: 使用 Playwright 将 HTML 转换为高精度 PDF。
- `html_to_pptx`: 将网页元素直接转换为最终的 PPTX。

### 2. HTML 到 PPTX 转换 ([utils/html_to_ppt.py](utils/html_to_ppt.py))
这是系统的核心技术点之一，实现了：
- **元素提取**：区分背景、图片和文本块。
- **图标合并**：解决 PDF/HTML 中图标字符被拆分的问题。
- **背景擦除**：在生成背景图时自动擦除文本和前景图，防止 PPT 中出现重影。
- **字体匹配**：自动将 Web 字体映射到合适的本地字体（如 Noto Sans SC）。

### 3. 服务端 ([ppt_generator_service.py](ppt_generator_service.py))
基于 Flask 的 API 服务，支持：
- `generate_full_ppt_stream`: 流式生成接口。
- 动态模板加载。
- 统一的任务文件夹管理。

## 🛠️ 安装与运行

### 1. 环境准备
确保您的系统中已安装 Python 3.10 或更高版本。

```bash
# 克隆仓库（如果尚未克隆）
git clone <repository-url>
cd SlideFlow

# 安装依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器核心
playwright install chromium
```

### 2. 配置 API 密钥
系统需要 LLM 接口支持。请参考 `config/config.json.example` 创建 `config/config.json` 文件，并填入您的 API 信息：

```bash
cp config/config.json.example config/config.json
```

然后编辑 `config/config.json`：

```json
{
    "api_key": "您的_API_KEY",
    "base_url": "您的_BASE_URL",
    "model": "您的_MODEL_ID"
}
```

> **注意**：`config/config.json` 包含敏感信息，已被加入 `.gitignore`，不会被提交到 Git 仓库。

### 3. 启动应用
运行 Flask 服务：

```bash
python ppt_generator_service.py
```

服务启动后，在浏览器中访问：`http://localhost:5001`

## 📂 项目结构

```text
├── few_shot/          # PPT 模板库（HTML/CSS），支持多模板扩展
│   ├── traffic_rules/     # 交规模板
│   ├── company_report/    # 公司报告模板
│   ├── academic_report/   # 学术报告模板
│   └── work_summary/      # 述职报告模板
├── prompts/           # 各个工作流节点的 LLM 提示词
├── core/
│   └── ppt_graph.py   # LangGraph 工作流定义核心逻辑
├── utils/
│   ├── html_to_pdf.py # 网页转 PDF 工具
│   ├── html_to_ppt.py # HTML 转 PPTX 核心转换逻辑
│   └── pdf_utils.py   # PDF 文本提取工具
├── config/
│   └── config.json    # API 配置文件
├── templates/
│   └── index.html     # 前端 Web 界面
└── ppt_generator_service.py # Flask API 入口服务
```

## 🌍 多语言支持
前端界面支持**中英文切换**。点击页面右上角的语言切换按钮，即可在中文和英文界面之间无缝切换。生成过程中的 Prompt 也会根据所选语言进行调整，确保生成内容符合语言偏好。

## 🎨 视觉增强逻辑
- **长宽比适配**：根据搜索到的图片比例，智能选择 HTML 布局，避免图片拉伸。
- **无重叠布局**：优化 Prompt，确保文字内容与插图在页面上布局合理，不产生重叠覆盖。
- **高分图标提取**：以 6 倍缩放渲染图标，确保在 PPT 中无限放大依然清晰。
