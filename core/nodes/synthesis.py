import os
import re
from core.state import PPTState, stream_log, ROOT_DIR
from core.utils.html_to_pdf import save_htmls_to_pdf
from core.utils.html_to_ppt import html_to_ppt

def sanitize_filename(name):
    # Remove characters that aren't alphanumeric, spaces, dots, underscores, or hyphens
    return re.sub(r'[^\w\s\.-]', '', name).strip()

async def pdf_synthesis_node(state: PPTState):
    stream_log(state, "--- Node 5: pdf_synthesis_node entered ---")
    if state.get('error'):
        stream_log(state, f"Skipping PDF synthesis due to error: {state['error']}")
        return state

    topic = state.get('topic')
    html_dir = state.get('html_dir')
    stream_log(state, f"--- Node 5: Synthesizing PDF for topic: {topic} ---")
    stream_log(state, f"html_dir from state: {html_dir}")
    
    try:
        if not html_dir or not os.path.exists(html_dir):
            stream_log(state, "❌ PDF synthesis failed: HTML directory not found")
            return {"error": "HTML directory not found"}

        html_files = sorted([f for f in os.listdir(html_dir) if f.endswith('.html')])
        stream_log(state, f"Found {len(html_files)} HTML files for PDF synthesis")
        
        if not html_files:
            stream_log(state, "❌ PDF synthesis failed: No HTML files generated")
            return {"error": "No HTML files generated"}
            
        safe_topic = sanitize_filename(topic) or "presentation"
        pdf_path = os.path.join(html_dir, f"{safe_topic}.pdf")
        stream_log(state, "Starting PDF conversion process (Playwright)...")
        
        from core.utils.html_to_pdf import convert_html_to_pdf
        await convert_html_to_pdf(html_dir, pdf_path)
        
        if os.path.exists(pdf_path):
            abs_pdf_path = os.path.abspath(pdf_path)
            stream_log(state, f"✅ PDF successfully generated at: {abs_pdf_path}")
            stream_log(state, "--- Node 5 Completed ---")
            stream_log(state, "Node 5 Completed") # 触发前端状态更新
            return {"pdf_path": abs_pdf_path, "output_dir": html_dir}
        else:
            stream_log(state, "❌ PDF generation failed: Output file not created")
            return {"error": "PDF output file not created"}
            
    except Exception as e:
        import traceback
        stream_log(state, f"❌ PDF generation failed: {str(e)}\n{traceback.format_exc()}")
        return {"error": str(e)}

async def html_to_pptx_node(state: PPTState):
    stream_log(state, "--- Node 6: html_to_pptx_node entered ---")
    if state.get('error'):
        stream_log(state, f"Skipping PPTX conversion due to error: {state['error']}")
        return state

    topic = state.get('topic')
    html_dir = state.get('html_dir')
    stream_log(state, f"--- Node 6: Converting HTML to PPTX for topic: {topic} ---")
    stream_log(state, f"html_dir from state: {html_dir}")
    
    try:
        if not html_dir or not os.path.exists(html_dir):
            stream_log(state, "❌ PPTX conversion failed: HTML directory not found")
            return {"error": "HTML directory not found"}

        html_files = sorted([f for f in os.listdir(html_dir) if f.endswith('.html')])
        stream_log(state, f"Found {len(html_files)} HTML files for PPTX conversion")
        
        if not html_files:
            stream_log(state, "❌ PPTX conversion failed: No HTML files generated")
            return {"error": "No HTML files generated"}
            
        safe_topic = sanitize_filename(topic) or "presentation"
        pptx_path = os.path.join(html_dir, f"{safe_topic}.pptx")
        stream_log(state, "Starting PPTX extraction process (DOM analysis)...")
        
        await html_to_ppt(html_dir, pptx_path)
        
        if os.path.exists(pptx_path):
            abs_pptx_path = os.path.abspath(pptx_path)
            stream_log(state, f"✅ PPTX successfully generated at: {abs_pptx_path}")
            stream_log(state, "--- Node 6 Completed ---")
            stream_log(state, "Node 6 Completed") # 触发前端状态更新
            return {"pptx_path": abs_pptx_path, "output_dir": html_dir}
        else:
            stream_log(state, "❌ PPTX conversion failed: Output file not created")
            return {"error": "PPTX output file not created"}
            
    except Exception as e:
        import traceback
        stream_log(state, f"❌ PPTX generation failed: {str(e)}\n{traceback.format_exc()}")
        return {"error": str(e)}
