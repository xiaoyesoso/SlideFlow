
import asyncio
import os
import json
from typing import List, Dict, Any
from fastmcp import FastMCP
from core.utils.pdf_utils import extract_text_from_pdf, extract_text_from_pdfs
from core.utils.vector_utils import VectorSearchManager
from core.utils.html_to_pdf import convert_html_to_pdf
from core.utils.html_to_ppt import html_to_ppt
from core.ppt_graph import run_ppt_generation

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
    If pdf_paths is provided, it will initialize/update the vector store with those PDFs first.
    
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
def convert_html_folder_to_pdf(html_dir: str, output_pdf_path: str) -> str:
    """
    Converts a folder of HTML files to a single PDF.
    
    Args:
        html_dir: Directory containing HTML files.
        output_pdf_path: Destination path for the PDF.
        
    Returns:
        Status message.
    """
    async def _convert():
        await convert_html_to_pdf(html_dir, output_pdf_path)
        return f"Successfully converted HTMLs in {html_dir} to {output_pdf_path}"
    
    return run_async(_convert())

@mcp.tool()
def convert_html_folder_to_pptx(html_dir: str, output_pptx_path: str) -> str:
    """
    Converts a folder of HTML files to a PPTX presentation.
    
    Args:
        html_dir: Directory containing HTML files.
        output_pptx_path: Destination path for the PPTX.
        
    Returns:
        Status message.
    """
    async def _convert():
        result = await html_to_ppt(html_dir, output_pptx_path)
        if result:
            return f"Successfully converted HTMLs in {html_dir} to {output_pptx_path}"
        else:
            return "Conversion failed."
            
    return run_async(_convert())

@mcp.tool()
def generate_ppt_workflow(topic: str, template_name: str = "company_report", language: str = "zh", pdf_paths: List[str] = None) -> str:
    """
    Triggers the full PPT generation workflow.
    Note: This is a long-running process that returns immediately with a task initiation message.
    It runs the workflow in the background but waits for completion in this tool call for simplicity 
    (or could be adapted to return a task ID if async execution is preferred in MCP context).
    For MCP, blocking until completion is usually safer unless we have a status polling mechanism.
    
    Args:
        topic: The topic of the presentation.
        template_name: Template to use (default: "company_report").
        language: Language code (default: "zh").
        pdf_paths: Optional list of reference PDF paths.
        
    Returns:
        Final state summary or error message.
    """
    async def _run():
        final_state = await run_ppt_generation(
            topic=topic,
            template_name=template_name,
            language=language,
            pdf_paths=pdf_paths
        )
        if "error" in final_state and final_state["error"]:
             return f"Error: {final_state['error']}"
        return f"PPT Generation Completed. Output files: {final_state.get('pptx_path')}, {final_state.get('pdf_path')}"

    return run_async(_run())

if __name__ == "__main__":
    mcp.run()
