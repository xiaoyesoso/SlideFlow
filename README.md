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
The system requires LLM API access. Create `config/config.json` based on `config/config.json.example`:

```bash
cp config/config.json.example config/config.json
```

Then edit `config/config.json`:

```json
{
    "api_key": "YOUR_API_KEY",
    "base_url": "YOUR_BASE_URL",
    "model": "YOUR_MODEL_ID"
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

1.  **`initialize_task_workspace(task_id: str) -> str`**
    *   Creates a workspace directory for a new presentation task.
    *   Returns the absolute path to the task directory.

2.  **`read_pdf_text(pdf_path: str) -> str`**
    *   Extracts raw text content from a local PDF file.
    *   Useful for RAG (Retrieval-Augmented Generation) context injection.

3.  **`search_vector_db(query: str, pdf_paths: List[str] = None, top_k: int = 5) -> List[Dict]`**
    *   Performs semantic search on PDF content.
    *   Can optionally index new PDFs on-the-fly before searching.

4.  **`search_images(query: str, count: int = 5) -> List[Dict]`**
    *   Searches for high-definition background images (Unsplash/Pexels).
    *   Returns image URLs and metadata optimized for PPT slides.

5.  **`save_html_to_workspace(html_content: str, file_name: str, task_id: str) -> str`**
    *   Saves generated HTML content (slide) to the task's `html` subdirectory.
    *   Ensures consistent file naming and storage.

6.  **`synthesize_final_documents(task_id: str) -> Dict[str, str]`**
    *   Compiles all saved HTML files in the task workspace into final PDF and PPTX documents.
    *   Returns paths to the generated files.

#### Workflow Example (Orchestrated by Agent):
1.  **Selection**: Agent calls `list_available_templates()` to see styles.
2.  **Initialization**: Agent calls `initialize_task_workspace("topic_name")`.
3.  **Research**: Agent reads PDFs or searches vector DB for content.
4.  **Planning**: Agent calls `get_generation_guidelines("outline")` to structure the PPT.
5.  **Slide Generation (Loop)**:
    *   For each slide, Agent calls `get_template_reference(template, type)` to get the HTML structure.
    *   Agent calls `search_images(keywords)` to get background visuals.
    *   Agent generates final HTML and calls `save_html_to_workspace`.
6.  **Verification**: Agent calls `list_workspace_files` to ensure all pages are saved.
7.  **Finalization**: Agent calls `synthesize_final_documents` to generate the downloadable PPTX.

### Recommended Agent Prompt
> "You are a professional PPT creation assistant. You have access to tools that can search for content, find HD images, and convert HTML designs into real PPTX files. Your goal is to help users create high-quality, visually stunning presentations by orchestrating the workflow: researching content -> planning the outline -> designing each slide with templates -> and finally synthesizing the document."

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
└── requirements.txt    # Python dependencies
```

## 🌍 Multi-language Support
The frontend supports **Chinese and English switching**. Click the language toggle button in the top right to switch seamlessly. Prompts during generation are also adjusted based on the selected language.

## 🎨 Visual Enhancement Logic
- **Aspect Ratio Adaptation**: Intelligently selects HTML layouts based on searched image ratios to avoid stretching.
- **Non-overlapping Layout**: Optimized prompts ensure text and illustrations are laid out reasonably without overlapping.
- **High-Res Icon Extraction**: Renders icons at 6x scale to ensure they remain clear even when enlarged in PPT.
