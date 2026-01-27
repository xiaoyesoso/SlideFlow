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
- **实时日志与预览流**：支持通过 Flask Stream 实时输出 LLM Prompt、节点运行日志以及**HTML 幻灯片预览**，提供即时的可视化反馈。
- **即时任务控制**：内置“停止”按钮，可立即中断后端生成流程，防止不必要的资源消耗。
- **动态素材收集**：实时展示搜索过程中获取的高清图片素材，并内置链接错误处理机制。
- **响应式仪表盘 UI**：重构的 12 列网格布局，优先展示生成内容与预览，并配备粘性日志控制台以便持续监控。

## 🎨 前端特性与交互

系统采用现代化的响应式仪表盘设计，通过 SSE (Server-Sent Events) 技术实现与后端的实时同步，提供了极佳的用户体验：

- **可视化生成流程 (Journey Timeline)**：实时追踪从“初始化”到“最终导出”的 7 个核心阶段。支持**并行节点状态显示**，清晰展示后台正在同时执行的任务。
- **章节级并行处理可视化**：前端能够实时展示各个章节并行生成的进度，以及每页幻灯片具体的“图片搜索”与“HTML 生成”状态。
- **实时幻灯片预览**：集成高度缩放的 Iframe 预览系统，支持在生成过程中实时翻阅已完成的 HTML 页面。
- **智能素材库展示**：按页面顺序分组展示搜索到的高清图片素材，方便用户在生成过程中预览视觉风格。
- **任务持久化与恢复**：基于 `localStorage` 的任务锁定机制。即使页面刷新或意外关闭，系统也能自动恢复之前的生成进度与日志。
- **动态下载管理**：导出完成后，系统会生成指向后端绝对路径的下载链接，并内置基于主题匹配的路径容错机制，确保文件获取的可靠性。
- **实时技术日志流**：右侧配备粘性日志控制台，实时输出 LLM 的思考过程与系统运行状态，让生成过程不再是“黑盒”。

## 🏗️ 架构设计

系统主要分为以下几个核心模块：

### 1. 流程编排 ([core/ppt_graph.py](core/ppt_graph.py))
使用 LangGraph 定义了核心节点：
- `search_outline`: 生成初步大纲。
- `chapter_content`: 对章节进行深度搜索并生成详细页面内容。
- `page_generation`: 调度每页的并行图片搜索与 HTML 生成。
- `pdf_synthesis`: 使用 Playwright 将 HTML 转换为高精度 PDF。
- `html_to_pptx`: 将网页元素直接转换为最终的 PPTX。

### 2. HTML 到 PPTX 转换 ([core/utils/html_to_ppt.py](core/utils/html_to_ppt.py))
这是系统的核心技术点之一，实现了：
- **元素提取**：区分背景、图片和文本块。
- **图标合并**：解决 PDF/HTML 中图标字符被拆分的问题。
- **背景擦除**：在生成背景图时自动擦除文本和前景图，防止 PPT 中出现重影。
- **字体匹配**：自动将 Web 字体映射到合适的本地字体（如 Noto Sans SC）。

### 3. 服务端 ([main.py](main.py))
基于 Flask 的 API 服务，支持：
- `generate_full_ppt_stream`: 流式生成接口。
- 动态模板加载。
- 统一的任务文件夹管理。

### 4. 前端交互层 ([web/static/js/app.js](web/static/js/app.js))
系统前端采用原生 JavaScript 构建，无需复杂的框架安装，核心技术栈包括：
- **SSE 通信**：通过 `EventSource` 实现单向流式数据传输，实时接收后端的生成进度、图片 URL 和 HTML 内容。
- **状态机同步**：前端维护一套与后端 LangGraph 对应的状态机，确保 UI 上的时间轴与后台执行节点完全同步。
- **动态 DOM 渲染**：利用 Tailwind CSS 进行实时样式更新，支持大规模并行生成的页面进度实时反馈。
- **响应式预览**：采用 CSS Transform Scale 技术，在不同分辨率下实现幻灯片预览的完美缩放适配。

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

### 启动服务
```bash
# 启动 Web 服务 (默认端口 5001)
python main.py

# 启动 MCP 服务 (Model Context Protocol)
python mcp_server.py
```

### 核心原子工具 (MCP)
通过 `mcp_server.py` 暴露的原子能力工具，可供 LLM (如 Claude Desktop) 直接调用。这些工具设计为无状态且原子的，允许外部 Agent 编排整个工作流。

#### 可用工具列表：

1.  **`initialize_task_workspace(task_id: str) -> str`**
    *   为新的演示文稿任务创建一个工作区目录。
    *   返回任务目录的绝对路径。

2.  **`read_pdf_text(pdf_path: str) -> str`**
    *   从本地 PDF 文件中提取原始内容文本。
    *   用于 RAG (检索增强生成) 上下文注入。

3.  **`search_vector_db(query: str, pdf_paths: List[str] = None, top_k: int = 5) -> List[Dict]`**
    *   对 PDF 内容执行语义搜索。
    *   可选择在搜索前即时索引新的 PDF 文件。

4.  **`search_images(query: str, count: int = 5) -> List[Dict]`**
    *   搜索高清背景图片 (Unsplash/Pexels)。
    *   返回针对 PPT 幻灯片优化的图片 URL 和元数据。

5.  **`save_html_to_workspace(html_content: str, file_name: str, task_id: str) -> str`**
    *   将生成的 HTML 内容 (幻灯片) 保存到任务的 `html` 子目录中。
    *   确保一致的文件命名和存储。

6.  **`synthesize_final_documents(task_id: str) -> Dict[str, str]`**
    *   将任务工作区中所有保存的 HTML 文件编译为最终的 PDF 和 PPTX 文档。
    *   返回生成文件的路径。

#### 工作流示例 (由 Agent 编排)：
1.  **选择**: Agent 调用 `list_available_templates()` 查看可用风格。
2.  **初始化**: Agent 调用 `initialize_task_workspace("任务名称")`。
3.  **调研**: Agent 读取 PDF 或通过向量库搜索内容。
4.  **规划**: Agent 调用 `get_generation_guidelines("outline")` 制定 PPT 大纲。
5.  **生成 (循环)**:
    *   Agent 调用 `get_template_reference(模板, 类型)` 获取标准 HTML 结构。
    *   Agent 调用 `search_images(关键词)` 获取高清背景。
    *   Agent 生成 HTML 并调用 `save_html_to_workspace` 保存。
6.  **验证**: Agent 调用 `list_workspace_files` 确认所有页面已就绪。
7.  **合成**: Agent 调用 `synthesize_final_documents` 生成最终 PPTX。

### 推荐 Agent 提示词 (System Prompt)
> "你是一个专业的 PPT 制作助手。你可以调用工具来搜索内容、查找高清图片，并将 HTML 设计转换为真实的 PPTX 文件。你的目标是通过编排以下工作流，帮助用户制作高质量、视觉精美的演示文稿：调研内容 -> 规划大纲 -> 基于模板设计每一页 -> 最后合成文档。"

服务启动后，在浏览器中访问：`http://localhost:5001`

## 📂 项目结构

```text
├── assets/
│   ├── templates/      # PPT 模板库（HTML/CSS），支持多模板扩展
│   └── prompts/        # 各个工作流节点的 LLM 提示词
├── core/
│   ├── nodes/          # LangGraph 工作流节点实现
│   ├── utils/          # 核心工具函数（PDF、PPT、向量搜索等）
│   ├── ppt_graph.py    # LangGraph 工作流定义核心逻辑
│   └── state.py        # 状态管理与 AsyncOpenAI 客户端
├── routes/             # Flask 路由蓝图
├── web/
│   ├── static/         # 前端静态资源（CSS、JS）
│   └── templates/      # 前端 HTML 模板
├── tests/              # 单元测试与集成测试脚本
├── config/
│   └── config.json     # API 配置文件
├── output/             # 生成的 PPT/PDF 文件存放目录
├── uploads/            # 上传的 PDF 临时存储目录
├── main.py             # Flask API 入口服务
└── requirements.txt    # Python 依赖列表
```

## 🌍 多语言支持
前端界面支持**中英文切换**。点击页面右上角的语言切换按钮，即可在中文和英文界面之间无缝切换。生成过程中的 Prompt 也会根据所选语言进行调整，确保生成内容符合语言偏好。

## 🎨 视觉增强逻辑
- **长宽比适配**：根据搜索到的图片比例，智能选择 HTML 布局，避免图片拉伸。
- **无重叠布局**：优化 Prompt，确保文字内容与插图在页面上布局合理，不产生重叠覆盖。
- **高分图标提取**：以 6 倍缩放渲染图标，确保在 PPT 中无限放大依然清晰。
