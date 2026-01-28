
import asyncio
import os
import json
import shutil
from typing import List, Dict, Any
from fastmcp import FastMCP
from ddgs import DDGS
from core.utils.pdf_utils import extract_text_from_pdf
from core.utils.vector_utils import VectorSearchManager
from core.utils.html_to_pdf import convert_html_to_pdf
from core.utils.html_to_ppt import html_to_ppt
from core.nodes.images import search_hd_backgrounds
from core.nodes.outline import safe_ddgs_text
from core.utils.helpers import get_template_html, load_prompt

# Initialize FastMCP server
mcp = FastMCP("SlideFlow MCP Server")

# Helper to run async functions in sync wrapper
def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            return coro
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

@mcp.tool()
def initialize_task_workspace(task_id: str) -> str:
    """
    [Stage: Setup] Initializes a directory for a new PPT task. 
    MUST be called before saving any HTML files or synthesizing.
    
    Args:
        task_id: Unique identifier for the task (e.g., topic name or UUID).
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    task_dir = os.path.join(root_dir, "output", task_id)
    html_dir = os.path.join(task_dir, "html")
    
    os.makedirs(html_dir, exist_ok=True)
    return task_dir

@mcp.tool()
def search_web(query: str, count: int = 5) -> List[Dict[str, str]]:
    """
    [Stage: Research] Searches the web for factual information.
    
    Args:
        query: Search keywords.
        count: Number of results to return.
    """
    def _search():
        # Ensure count is an integer
        limit = int(count) if count else 5
        results = safe_ddgs_text(query, max_results=limit)
        return [{"title": r.get('title', ''), "body": r.get('body', '')} for r in results]
    
    return _search()

@mcp.tool()
def search_vector_db(query: str, pdf_paths: List[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    [Stage: Research] Searches for relevant text chunks in uploaded PDFs.
    Use this to gather domain-specific knowledge for the PPT.
    
    Args:
        query: The search query.
        pdf_paths: Optional list of PDF file paths to index before searching.
        top_k: Number of results to return.
    """
    async def _search():
        manager = VectorSearchManager()
        if pdf_paths:
            for path in pdf_paths:
                await manager.add_pdf(path)
        return await manager.search(query, top_k)
    
    return run_async(_search())

@mcp.tool()
def get_generation_guidelines(page_type: str) -> str:
    """
    [Stage: Planning & Design] Returns CRITICAL System Prompts and rules for content generation.
    
    USAGE RULES:
    1. Call with 'outline' -> Use the prompt to generate a JSON outline from research data.
    2. Call with 'chapter_content' -> Use the prompt to expand each outline chapter into detailed points. 
       A high-quality PPT should have at least 2-3 detailed content pages per chapter.
    3. Call with 'cover'/'toc'/'chapter'/'content'/'end' -> Use the prompt to generate HTML content for specific slides.
       'chapter' type is MANDATORY for transitioning between different sections of the PPT.
    
    Args:
        page_type: One of ['outline', 'chapter_content', 'cover', 'toc', 'chapter', 'content', 'end'].
    """
    return load_prompt(page_type)

@mcp.tool()
def list_available_templates() -> List[str]:
    """
    [Stage: Setup/Design] Returns available visual themes.
    Agent should pick one based on the topic tone (e.g., 'company_report' for business, 'junior_math' for education).
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(root_dir, "assets", "templates")
    if not os.path.exists(templates_dir):
        return []
    return [d for d in os.listdir(templates_dir) if os.path.isdir(os.path.join(templates_dir, d))]

@mcp.tool()
def get_template_reference(template_name: str, page_type: str) -> str:
    """
    [Stage: Design] Gets reference HTML/CSS structure for a slide.
    Use this as a base for your HTML generation.
    
    Args:
        template_name: Name of the template (e.g., 'company_report').
        page_type: Type of page ('cover', 'toc', 'chapter', 'content', 'end').
    """
    return get_template_html(template_name, page_type)

@mcp.tool()
def search_images(query: str, count: int = 5) -> List[Dict[str, Any]]:
    """
    [Stage: Design] Searches for high-quality background images.
    
    Args:
        query: Search keywords.
        count: Number of images to return.
    """
    async def _search():
        results = await search_hd_backgrounds(query)
        images = []
        for r in results:
            images.append({
                "url": r.get('image', ''),
                "description": r.get('title', ''),
                "width": r.get('width', '1280'),
                "height": r.get('height', '720')
            })
        return images[:count]
    
    return run_async(_search())

@mcp.tool()
def save_html_to_workspace(html_content: str, file_name: str, task_id: str) -> str:
    """
    [Stage: Design] Saves a generated HTML slide to the permanent workspace. 
    
    STRUCTURE RULES:
    1. A professional PPT MUST include: Cover -> TOC -> Chapter 1 -> Content 1.1 -> Content 1.2 -> Chapter 2 -> ... -> End.
    2. File names MUST start with numbers for correct ordering (e.g., '00_cover.html', '01_toc.html', '02_chapter1.html', '03_content1_1.html').
    3. Synthesis tool will compile files in ALPHABETICAL order.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    html_dir = os.path.join(root_dir, "output", task_id, "html")
    os.makedirs(html_dir, exist_ok=True)
    
    file_path = os.path.join(html_dir, file_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    return file_path

@mcp.tool()
def list_workspace_files(task_id: str) -> List[str]:
    """
    [Stage: Verification] Lists all saved HTML slides for a task.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    html_dir = os.path.join(root_dir, "output", task_id, "html")
    if not os.path.exists(html_dir):
        return []
    files = [f for f in os.listdir(html_dir) if f.endswith('.html')]
    files.sort()
    return files

@mcp.tool()
def synthesize_final_documents(task_id: str) -> Dict[str, str]:
    """
    [Stage: Synthesis] Converts all saved HTML files to final PDF and PPTX.
    Returns both absolute paths and clickable file:// URIs for the final documents.
    """
    async def _synthesize():
        root_dir = os.path.dirname(os.path.abspath(__file__))
        task_dir = os.path.join(root_dir, "output", task_id)
        html_dir = os.path.join(task_dir, "html")
        
        pdf_output = os.path.join(task_dir, f"{task_id}.pdf")
        pptx_output = os.path.join(task_dir, f"{task_id}.pptx")
        
        await convert_html_to_pdf(html_dir, pdf_output)
        await html_to_ppt(html_dir, pptx_output)
        
        # Use relative paths for GitHub-compatible Markdown links
        pdf_rel_path = f"output/{task_id}/{task_id}.pdf"
        pptx_rel_path = f"output/{task_id}/{task_id}.pptx"
        
        return {
            "pdf_path": pdf_output,
            "pptx_path": pptx_output,
            "pdf_link": pdf_rel_path,
            "pptx_link": pptx_rel_path,
            "message": "Documents synthesized successfully. Provide the 'link' fields to the user as markdown links."
        }
    
    return run_async(_synthesize())

if __name__ == "__main__":
    mcp.run()
