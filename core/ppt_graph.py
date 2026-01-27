import os
import asyncio
import logging
from typing import List, Dict, Any
from langgraph.graph import StateGraph, END

from core.state import PPTState, stream_log, _stop_events
from core.nodes.outline import search_outline_node
from core.nodes.content import chapter_content_node
from core.nodes.page_processor import page_generation_node
from core.nodes.synthesis import pdf_synthesis_node, html_to_pptx_node
from core.utils.vector_utils import VectorSearchManager

# Setup logging
logger = logging.getLogger("ppt_graph")

def create_ppt_graph():
    workflow = StateGraph(PPTState)

    # Add nodes
    workflow.add_node("search_outline", search_outline_node)
    workflow.add_node("chapter_content", chapter_content_node)
    workflow.add_node("page_generation", page_generation_node)
    workflow.add_node("pdf_synthesis", pdf_synthesis_node)
    workflow.add_node("html_to_pptx", html_to_pptx_node)

    # Build graph
    workflow.set_entry_point("search_outline")
    workflow.add_edge("search_outline", "chapter_content")
    
    # 关键修改：让 chapter_content 和 page_generation 并行启动
    workflow.add_edge("search_outline", "page_generation")
    
    workflow.add_edge("chapter_content", "pdf_synthesis")
    workflow.add_edge("page_generation", "pdf_synthesis")
    
    workflow.add_edge("pdf_synthesis", "html_to_pptx")
    workflow.add_edge("html_to_pptx", END)

    return workflow.compile()

async def run_ppt_generation(topic, template_name="company_report", language="zh", 
                           log_queue=None, pdf_paths=None, enable_search=True, 
                           stop_event=None, task_id=None):
    """
    Entry point for the PPT generation workflow.
    """
    # Initialize vector manager if PDFs are provided
    vector_manager = None
    if pdf_paths:
        try:
            vector_manager = VectorSearchManager()
            logger.info(f"VectorSearchManager initialized with {len(pdf_paths)} PDF(s)")
            # If pdf_paths is provided, ensure they are added to the vector store
            # This is usually handled by the upload route, but we ensure it here
            for path in pdf_paths:
                if os.path.exists(path):
                    logger.info(f"Adding PDF to vector store: {path}")
                    await vector_manager.add_pdf(path)
                else:
                    logger.warning(f"PDF file not found: {path}")
            
            # Verify collection has data
            stats = vector_manager.get_collection_stats()
            if log_queue:
                log_queue.put(f"Vector database stats: {stats}")
        except Exception as e:
            logger.error(f"Failed to initialize VectorSearchManager: {e}")
            if log_queue:
                log_queue.put(f"Vector database initialization failed: {e}")

    # Register stop event if provided
    if task_id and stop_event:
        _stop_events[task_id] = stop_event

    initial_state = {
        "topic": topic,
        "template_name": template_name,
        "language": language,
        "outline": {},
        "pages": [],
        "pdf_path": "",
        "pptx_path": "",
        "output_dir": "",
        "html_dir": "",
        "error": "",
        "log_queue": log_queue,
        "pdf_content": "",
        "pdf_paths": pdf_paths or [],
        "vector_manager": vector_manager,
        "enable_search": enable_search,
        "task_id": task_id,
        "page_queue": asyncio.Queue() # 初始化页面队列
    }

    graph = create_ppt_graph()
    
    try:
        # Run the graph
        final_state = await graph.ainvoke(initial_state)
        
        # Cleanup stop event
        if task_id in _stop_events:
            del _stop_events[task_id]
            
        return final_state
    except Exception as e:
        if log_queue:
            log_queue.put(f"CRITICAL ERROR in graph execution: {str(e)}")
        # Cleanup stop event
        if task_id in _stop_events:
            del _stop_events[task_id]
        return {"error": str(e)}
