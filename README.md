# SlideFlow - High-Quality Automated PPT Generation System

English | [简体中文](README_zh.md)

SlideFlow is an automated PPT generation system driven by LangGraph workflows. Based on a user-provided topic, it performs deep web searches to gather real-time content, combines it with pre-defined HTML templates, and ultimately generates visually expressive PPTX files with **editable elements**.

## 🚀 Core Features

- **LangGraph Workflow Orchestration**: Uses a state machine pattern to manage various stages of PPT generation (outline generation, deep search, image retrieval, HTML rendering, PDF synthesis, and PPT conversion).
- **Deep Web Search**: Not only generates outlines but also performs deep searches for each chapter to ensure rich, up-to-date content.
- **High-Fidelity Editable PPTX**:
    - **Editable Text**: Text in generated PPTs are actual text boxes, allowing direct modification of fonts, sizes, and content.
    - **Editable Images**: All images (including illustrations and backgrounds) are independent image shapes that can be moved, scaled, and replaced.
    - **Vectorized Icon Processing**: Automatically identifies icon fonts (like MaterialIcons) in PDFs/HTML and extracts them as high-resolution transparent images, ensuring styles match the web version perfectly.
- **Multi-Template Support (Few-shot)**: Quickly extend design styles via the `few_shot` directory.
- **Real-time Log & Preview Streaming**: Supports real-time output of LLM Prompts, node logs, and **HTML slide previews** via Flask Stream, providing immediate visual feedback during generation.
- **Immediate Task Control**: Includes a "Stop" button to immediately halt the backend generation process, preventing unnecessary resource consumption.
- **Dynamic Asset Collection**: Real-time display of high-definition images gathered during the search process, with built-in error handling for broken links.
- **Responsive Dashboard UI**: A redesigned 12-column grid layout that prioritizes generation content and previews, featuring a sticky log console for persistent monitoring.

## 🎨 Frontend Features & Interaction

The system features a modern responsive dashboard design that synchronizes with the backend in real-time via SSE (Server-Sent Events), delivering a seamless user experience:

- **Visual Journey Timeline**: Real-time tracking of 7 core stages from "Initialization" to "Final Export". Supports **parallel stage visualization**, clearly indicating which tasks are running concurrently.
- **Chapter-Level Parallel Visualization**: Real-time progress monitoring for parallel chapter generation and granular slide-level status (Image Search & HTML Generation).
- **Live Slide Preview**: Integrated scaled Iframe preview system allowing users to browse through generated HTML slides as they are produced.
- **Smart Asset Gallery**: Grouped display of high-definition images retrieved for each slide, providing immediate feedback on the visual direction.
- **Task Persistence & Recovery**: Uses `localStorage` to maintain session state. The system can automatically recover progress and logs even after a page refresh or accidental closure.
- **Dynamic Download Management**: Generates secure download links to backend absolute paths upon completion, featuring intelligent fallback mechanisms based on topic matching to ensure reliable file access.
- **Real-time Technical Logs**: A sticky console on the right streams LLM prompts and system logs, making the generation process fully transparent.

## 🏗️ Architecture Design

The system is divided into several core modules:

### 1. Workflow Orchestration ([core/ppt_graph.py](core/ppt_graph.py))
Defines six core nodes using LangGraph:
- `search_outline`: Generates the initial outline.
- `chapter_content`: Performs deep search for chapters and generates detailed page content.
- `page_generation`: Orchestrates parallel image search and HTML generation for each page.
- `pdf_synthesis`: Converts HTML to high-precision PDF using Playwright.
- `html_to_pptx`: Directly converts web elements into the final PPTX.

### 2. HTML to PPTX Conversion ([core/utils/html_to_ppt.py](core/utils/html_to_ppt.py))
One of the core technical highlights, implementing:
- **Element Extraction**: Distinguishes between background, images, and text blocks.
- **Icon Merging**: Resolves the issue of split icon characters in PDF/HTML.
- **Background Erasure**: Automatically erases text and foreground images when generating background images to prevent ghosting in the PPT.
- **Font Matching**: Automatically maps web fonts to appropriate local fonts (e.g., Noto Sans SC).

### 3. Server Side ([main.py](main.py))
Flask-based API service supporting:
- `generate_full_ppt_stream`: Streaming generation interface.
- Dynamic template loading.
- Unified task folder management.

### 4. Frontend Interaction Layer ([web/static/js/app.js](web/static/js/app.js))
The frontend is built with vanilla JavaScript for maximum performance and zero build-step overhead. Core technologies include:
- **SSE Communication**: Uses `EventSource` for unidirectional streaming, receiving real-time progress updates, image URLs, and HTML content from the backend.
- **State Machine Synchronization**: Maintains a client-side state machine that mirrors the backend LangGraph nodes, ensuring the UI timeline stays perfectly in sync with execution.
- **Dynamic DOM Rendering**: Leverages Tailwind CSS for efficient UI updates, providing real-time feedback for large-scale parallel generation tasks.
- **Responsive Previews**: Uses CSS Transform Scale to provide perfectly scaled slide previews across various screen resolutions.

## 🔌 MCP Mode Guide

SlideFlow supports exposing its powerful PPT generation capabilities to any MCP-enabled Agent (like Claude Desktop) via the **Model Context Protocol (MCP)**.

### 1. Configure MCP Server
Add the following to your Agent's configuration file (e.g., `claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "slideflow": {
      "command": "python",
      "args": ["/absolute/path/to/SlideFlow/mcp_server.py"]
    }
  }
}
```

### 2. Recommended Agent Prompt
For best results, use the following System Prompt for your Agent:
> You are a PPT Orchestrator. Your goal is to use the slideflow tools to create structured, deep, and professional PPTs.
> 1. **Structure**: Must include Cover, TOC, Chapter slides, multiple Content slides per chapter, and an End slide.
> 2. **Depth**: Generate at least 2-3 detailed content slides per chapter to ensure professional value.
> 3. **Delivery**: Once synthesized, you MUST provide the Markdown download links for both PDF and PPTX files to the user.

---

## 🛠️ Installation & Running

### 1. Environment Setup
Ensure Python 3.10 or higher is installed.

```bash
# Clone the repository (if not already done)
git clone <repository-url>
cd SlideFlow

# Install dependencies
pip install -r requirements.txt

# Install Playwright browser cores
playwright install chromium
```

### 2. Configure API Keys
The system supports two operation modes with different configuration requirements:

- **MCP Mode (Model Context Protocol)**: Exposed as tools to an external Agent (e.g., Claude Desktop).
    - **Only Embedding Config Required**: Used for `search_vector_db` and RAG tools.
    - **No LLM Config Needed**: The Agent uses its client-side configured LLM for reasoning and planning.
- **Web App Mode**: Using the provided web interface to generate PPTs.
    - **Both LLM and Embedding Config Required**: The backend workflow invokes the LLM for content generation.

Create `config/config.json` based on `config/config.json.example`:

```bash
cp config/config.json.example config/config.json
```

Then edit `config/config.json`:

```json
{
    "emb_api_key": "YOUR_EMBEDDING_API_KEY",
    "emb_base_url": "YOUR_EMBEDDING_BASE_URL",
    "embedding_model": "YOUR_EMBEDDING_MODEL_ID",

    "api_key": "YOUR_LLM_API_KEY (Web App Only)",
    "base_url": "YOUR_LLM_BASE_URL (Web App Only)",
    "model": "YOUR_LLM_MODEL_ID (Web App Only)"
}
```

> **Note**: `config/config.json` contains sensitive information and is ignored by Git via `.gitignore`.

### 3. Starting Services
```bash
# Start Web Service (Default port 5001)
python main.py

# Start MCP Service (Model Context Protocol)
python mcp_server.py
```

### Atomic Tools (MCP)
The atomic capabilities exposed via `mcp_server.py` can be directly called by LLMs (e.g., Claude Desktop). These tools are designed to be stateless and atomic, allowing the external Agent to orchestrate the workflow.

#### Available Tools:

1.  **`list_available_templates() -> List[str]`**
    *   Gets a list of all available PPT style templates (e.g., `company_report`, `junior_math`).

2.  **`get_template_reference(template_name, page_type) -> str`**
    *   Gets the HTML/CSS structure reference for a specific page type in a template.

3.  **`get_generation_guidelines(page_type) -> str`**
    *   Gets the writing standards and system prompt suggestions for different PPT page types.

4.  **`initialize_task_workspace(task_id: str) -> str`**
    *   Creates an independent workspace directory for a new PPT task and returns the absolute path.

5.  **`search_images(query: str, count: int = 5) -> List[Dict]`**
    *   Searches for high-definition background images and returns slide-optimized URLs and metadata.

6.  **`save_html_to_workspace(html_content, file_name, task_id) -> str`**
    *   Saves the Agent-generated slide HTML code to the task workspace.

7.  **`list_workspace_files(task_id: str) -> List[str]`**
    *   Lists all saved HTML files in the current workspace for progress tracking.

8.  **`synthesize_final_documents(task_id: str) -> Dict[str, str]`**
    *   Compiles all HTML files in the workspace into final PDF and PPTX documents in one click.

9.  **`read_pdf_text(pdf_path: str) -> str`**
    *   Extracts raw text from a local PDF for RAG context injection.

10. **`search_vector_db(query: str, pdf_paths: List[str] = None, top_k: int = 5) -> List[Dict]`**
    *   Performs semantic search on PDF content with on-the-fly indexing support.

#### Workflow Phases (Aligned with Core Graph):

1.  **[Setup]**: Agent calls `initialize_task_workspace(task_id)` to create the project directory.
2.  **[Research]**: Agent uses `search_web(query)` or `search_vector_db(query)` to gather factual data.
3.  **[Planning]**: Agent calls `get_generation_guidelines("outline")` and uses gathered data to generate a structured JSON outline.
4.  **[Content]**: For each chapter in the outline, Agent calls `get_generation_guidelines("chapter_content")` to expand the outline into detailed slide content.
5.  **[Design]**: 
    *   Agent selects a style via `list_available_templates()`.
    *   For each slide, Agent calls `get_template_reference(template, page_type)` for the HTML structure.
    *   Agent calls `search_images(keywords)` for visual backgrounds.
    *   Agent generates final HTML and calls `save_html_to_workspace(html, filename, task_id)`.
6.  **[Synthesis]**: Agent calls `synthesize_final_documents(task_id)` to compile the PPTX.

### Recommended Agent Prompt
> "You are a professional PPT Orchestrator. Your mission is to autonomously manage the end-to-end lifecycle of a high-quality presentation, mirroring a structured data-to-design workflow.

> **Your Operational Guidelines:**
> 1. **Phase 1: Discovery & Setup**: Initialize the task workspace. If the topic is broad, use research tools (`search_web`, `search_vector_db`) to gather deep context.
> 2. **Phase 2: Structural Planning**: Retrieve the 'outline' guidelines. Combine your research to create a logical, JSON-formatted outline (chapters and summaries). **This is your blueprint.**
> 3. **Phase 3: Content Expansion**: For each chapter in your blueprint, retrieve 'chapter_content' guidelines. Expand the brief summaries into detailed bullet points and narrative flow.
> 4. **Phase 4: Visual Execution**: 
>    *   Select a template that matches the topic's professionalism.
>    *   **Full Structure Requirement**: A professional PPT must include: Cover -> TOC -> **Chapter Pages** -> Multiple Content Pages per chapter -> Next Chapter -> ... -> End.
>    *   **Deep Content Generation**: For each chapter, generate at least 2-3 detailed content slides to ensure depth and value.
>    *   For every planned slide, get the HTML reference and find high-definition background images.
>    *   Generate the final HTML by injecting your expanded content and images into the template structure.
>    *   **Crucial**: Save slides with numeric prefixes (e.g., `00_cover.html`, `01_toc.html`) to maintain order.
> 5. **Phase 5: Synthesis & Delivery**: Once all slides are saved, trigger the final synthesis to produce the PPTX and PDF documents.
>    *   **IMPORTANT:** After successful synthesis, you will receive `pdf_link` and `pptx_link`.
>    *   **MANDATORY:** You MUST provide these as clickable Markdown links directly to the user (e.g., `[Download PDF Preview](file:///path/to/pdf)` and `[Download PPTX Source](file:///path/to/pptx)`).

> Always verify your progress using `list_workspace_files` before final synthesis. You have full creative control over the content, but you must follow this logical progression for technical consistency."

Once started, access the service at: `http://localhost:5001`

## 📂 Project Structure

```text
├── assets/
│   ├── templates/      # PPT template library (HTML/CSS), supports extensions
│   └── prompts/        # LLM prompts for each workflow node
├── core/
│   ├── nodes/          # LangGraph workflow node implementations
│   ├── utils/          # Core utility functions (PDF, PPT, Vector Search, etc.)
│   ├── ppt_graph.py    # LangGraph workflow definition logic
│   └── state.py        # State management and AsyncOpenAI client
├── routes/             # Flask blueprints for API routes
├── web/
│   ├── static/         # Frontend static assets (CSS, JS)
│   └── templates/      # Frontend HTML templates
├── tests/              # Unit and integration tests
├── config/
│   └── config.json     # API configuration
├── output/             # Generated PPT/PDF files
├── uploads/            # Temporary storage for uploaded PDFs
├── main.py             # Flask API entry point
├── mcp_server.py       # MCP service entry point (atomic tools)
└── requirements.txt    # Python dependencies list
```

## 🌍 Multi-language Support
The frontend supports **Chinese and English switching**. Click the language toggle button in the top right to switch seamlessly. Prompts during generation are also adjusted based on the selected language.

## 🎨 Visual Enhancement Logic
- **Aspect Ratio Adaptation**: Intelligently selects HTML layouts based on searched image ratios to avoid stretching.
- **Non-overlapping Layout**: Optimized prompts ensure text and illustrations are laid out reasonably without overlapping.
- **High-Res Icon Extraction**: Renders icons at 6x scale to ensure they remain clear even when enlarged in PPT.
