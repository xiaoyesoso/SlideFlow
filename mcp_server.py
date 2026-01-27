
import asyncio
import os
import json
import shutil
from typing import List, Dict, Any
from fastmcp import FastMCP
from core.utils.pdf_utils import extract_text_from_pdf
from core.utils.vector_utils import VectorSearchManager
from core.utils.html_to_pdf import convert_html_to_pdf
from core.utils.html_to_ppt import html_to_ppt
from core.nodes.images import search_hd_backgrounds
from core.utils.helpers import get_template_html, load_prompt

# Initialize FastMCP server
mcp = FastMCP("SlideFlow MCP Server")

# Helper to run async functions in sync wrapper
def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

@mcp.tool()
def list_available_templates() -> List[str]:
    """
    Returns a list of available PPT style templates.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    templates_dir = os.path.join(root_dir, "assets", "templates")
    if not os.path.exists(templates_dir):
        return []
    return [d for d in os.listdir(templates_dir) if os.path.isdir(os.path.join(templates_dir, d))]

@mcp.tool()
def get_template_reference(template_name: str, page_type: str) -> str:
    """
    Gets reference HTML and CSS structure for a specific page type in a template.
    
    Args:
        template_name: Name of the template (e.g., 'company_report').
        page_type: Type of page ('cover', 'toc', 'chapter', 'content', 'end').
    """
    return get_template_html(template_name, page_type)

@mcp.tool()
def get_generation_guidelines(page_type: str) -> str:
    """
    Returns LLM system prompts and guidelines for generating specific PPT page types.
    
    Args:
        page_type: Type of page ('cover', 'toc', 'chapter', 'content', 'end', 'outline').
    """
    return load_prompt(page_type)

@mcp.tool()
def list_workspace_files(task_id: str) -> List[str]:
    """
    Lists all saved HTML slides in the current task workspace.
    
    Args:
        task_id: Unique identifier for the task.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    html_dir = os.path.join(root_dir, "output", task_id, "html")
    if not os.path.exists(html_dir):
        return []
    files = [f for f in os.listdir(html_dir) if f.endswith('.html')]
    files.sort()
    return files

@mcp.tool()
def initialize_task_workspace(task_id: str) -> str:
    """
    Initializes a directory for a new PPT task.
    
    Args:
        task_id: Unique identifier for the task (e.g., topic name or UUID).
        
    Returns:
        Path to the task directory.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    task_dir = os.path.join(root_dir, "output", task_id)
    html_dir = os.path.join(task_dir, "html")
    
    os.makedirs(html_dir, exist_ok=True)
    return task_dir

@mcp.tool()
def search_images(query: str, count: int = 5) -> List[Dict[str, Any]]:
    """
    Searches for high-quality background images for PPT slides.
    
    Args:
        query: Search keywords.
        count: Number of images to return.
        
    Returns:
        List of image objects with 'url' and 'description'.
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
    Saves a generated HTML slide to the task workspace.
    
    Args:
        html_content: The HTML content of the slide.
        file_name: Name of the file (e.g., '01_cover.html').
        task_id: Unique identifier for the task.
        
    Returns:
        Path where the file was saved.
    """
    root_dir = os.path.dirname(os.path.abspath(__file__))
    html_dir = os.path.join(root_dir, "output", task_id, "html")
    os.makedirs(html_dir, exist_ok=True)
    
    file_path = os.path.join(html_dir, file_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    return file_path

@mcp.tool()
def read_pdf_text(pdf_path: str) -> str:
    """
    Extracts text from a single PDF file.
    
    Args:
        pdf_path: Absolute path to the PDF file.
        
    Returns:
        Extracted text content from the PDF.
    """
    return extract_text_from_pdf(pdf_path)

@mcp.tool()
def search_vector_db(query: str, pdf_paths: List[str] = None, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Searches for relevant text chunks in the vector database. 
    
    Args:
        query: The search query.
        pdf_paths: Optional list of PDF file paths to index before searching.
        top_k: Number of results to return.
        
    Returns:
        List of relevant text chunks with metadata.
    """
    async def _search():
        manager = VectorSearchManager()
        if pdf_paths:
            for path in pdf_paths:
                await manager.add_pdf(path)
        return await manager.search(query, top_k)
    
    return run_async(_search())

@mcp.tool()
def synthesize_final_documents(task_id: str) -> Dict[str, str]:
    """
    Converts all HTML files in the task workspace to both PDF and PPTX.
    
    Args:
        task_id: Unique identifier for the task.
        
    Returns:
        Paths to the generated PDF and PPTX files.
    """
    async def _synthesize():
        root_dir = os.path.dirname(os.path.abspath(__file__))
        task_dir = os.path.join(root_dir, "output", task_id)
        html_dir = os.path.join(task_dir, "html")
        
        pdf_output = os.path.join(task_dir, f"{task_id}.pdf")
        pptx_output = os.path.join(task_dir, f"{task_id}.pptx")
        
        # 1. HTML to PDF
        await convert_html_to_pdf(html_dir, pdf_output)
        
        # 2. HTML to PPTX
        await html_to_ppt(html_dir, pptx_output)
        
        return {
            "pdf_path": pdf_output,
            "pptx_path": pptx_output
        }
            
    return run_async(_synthesize())

if __name__ == "__main__":
    mcp.run()
