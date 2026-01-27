import os
from ddgs import DDGS
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from core.state import (
    PPTState, stream_log, log_llm_input, load_prompt, 
    extract_json, client, MODEL_ID, logger
)
from core.utils.pdf_utils import extract_text_from_pdfs

def is_ratelimit_error(exception):
    return "Ratelimit" in str(exception) or "202" in str(exception)

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(is_ratelimit_error),
    before_sleep=lambda retry_state: logger.info(f"Ratelimit detected, retrying in {retry_state.next_action.sleep} seconds... (Attempt {retry_state.attempt_number})")
)
def safe_ddgs_text(ddgs, topic, state: PPTState = None):
    regions = ['cn-zh', 'wt-wt', 'us-en']
    results = []
    
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    for region in regions:
        try:
            log(f"Searching text in region: {region} for: {topic}")
            results = list(ddgs.text(topic, region=region, safesearch='moderate', max_results=5))
            if results:
                break
        except Exception as e:
            if is_ratelimit_error(e):
                raise e
            log(f"Text search in {region} failed: {e}")
            continue

    if not results:
        for region in regions:
            try:
                log(f"Searching news in region: {region} for: {topic}")
                results = list(ddgs.news(topic, region=region, safesearch='moderate', max_results=5))
                if results:
                    break
            except Exception as e:
                if is_ratelimit_error(e):
                    raise e
                log(f"News search in {region} failed: {e}")
                continue
    return results

async def search_outline_node(state: PPTState):
    if state.get('error'):
        return state

    topic = state['topic']
    pdf_paths = state.get('pdf_paths', [])
    vector_manager = state.get('vector_manager')
    enable_search = state.get('enable_search', True)
    stream_log(state, f"--- Node 1: Searching and Generating Outline for topic: {topic} ---")
    
    language = "zh"
    if not any('\u4e00' <= char <= '\u9fff' for char in topic):
        language = "en"
    stream_log(state, f"Target language determined by topic: {language}")
    
    search_context = ""
    if vector_manager and pdf_paths:
        try:
            stream_log(state, f"Retrieving relevant content from PDFs via vector search... query: '{topic}'")
            results = await vector_manager.search(topic, top_k=10)
            if results:
                search_context += f"\n--- 上传的 PDF 文件参考内容 (基于向量检索) ---\n"
                filenames = list(set([r['metadata']['filename'] for r in results]))
                stream_log(state, {"type": "log", "content": f"Found {len(results)} relevant chunks from PDFs.", "results": filenames})
                
                for r in results:
                    search_context += f"[来自 {r['metadata']['filename']}]: {r['text']}\n\n"
        except Exception as e:
            stream_log(state, f"Vector search failed: {e}")
            pdf_content = extract_text_from_pdfs(pdf_paths)
            search_context += f"\n--- 上传的 PDF 文件参考内容 (全量/首部) ---\n{pdf_content[:5000]}\n"
    
    if enable_search:
        try:
            stream_log(state, f"Starting internet search for real-time context... query: '{topic}'")
            with DDGS() as ddgs:
                results = safe_ddgs_text(ddgs, topic, state=state)
                if results:
                    titles = [r.get('title') for r in results if r.get('title')]
                    unique_titles = list(dict.fromkeys(titles))[:5]
                    stream_log(state, {"type": "log", "content": f"Search successful, found {len(results)} results.", "results": unique_titles})
                    search_context += "\n--- 互联网搜索实时参考信息 ---\n"
                    for r in results:
                        search_context += f"标题: {r.get('title')}\n内容: {r.get('body')}\n\n"
                else:
                    stream_log(state, "No search results found.")
        except Exception as e:
            stream_log(state, f"Search failed: {e}")
    else:
        stream_log(state, "Internet search is disabled.")

    def build_pages(outline, topic, lang):
        pages = []
        cover = outline.get("cover", {})
        pages.append({
            "type": "cover", "title": cover.get("main_title", topic),
            "content": {"sub_title": cover.get("sub_title", ""), "signature": cover.get("signature", "")},
            "images": [], "html": ""
        })
        
        chapters = outline.get("chapters", [])
        pages.append({
            "type": "toc", "title": "Contents" if lang == "en" else "目录",
            "content": {"sections": [c.get("chapter_title") for c in chapters]},
            "images": [], "html": ""
        })
        
        for chapter in chapters:
            title = chapter.get("chapter_title", "").strip()
            summary = chapter.get("chapter_summary", "").strip()
            if not title: continue
            pages.append({
                "type": "chapter", 
                "title": title, 
                "content": {"summary": summary}, 
                "images": [], 
                "html": ""
            })
        
        end = outline.get("end", {})
        pages.append({
            "type": "end", "title": end.get("title", "THANK YOU" if lang == "en" else "谢谢观看"),
            "content": {"signature": end.get("signature", cover.get("signature", ""))},
            "images": [], "html": ""
        })
        return pages

    language_instruction = "请使用中文输出。" if language == "zh" else "Please use English."
    system_prompt = load_prompt('outline')
    
    stream_log(state, f"Generating outline for topic: {topic}")
    attempts = 0
    max_attempts = 2
    final_pages = []
    final_outline = {}
    last_error = ""

    while attempts < max_attempts:
        attempts += 1
        user_prompt_template = load_prompt('user_outline')
        user_msg = user_prompt_template.format(
            topic=topic,
            search_context=search_context,
            language_instruction=language_instruction
        )
        
        stream_log(state, f"LLM Outline Generation Attempt {attempts}...")
        try:
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_msg}]
            log_llm_input(messages, "search_outline_node", state=state)
            
            resp = await client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7 + (attempts * 0.1),
                max_tokens=2000
            )
            content = resp.choices[0].message.content.strip()
            outline = extract_json(content)
            pages = build_pages(outline, topic, language)
            
            final_outline = outline
            final_pages = pages
            
            if len(outline.get('chapters', [])) >= 3:
                break
        except Exception as e:
            last_error = str(e)
            logger.error(f"Attempt {attempts} error: {e}")

    if not final_outline.get('chapters'):
        state['error'] = f"Failed to generate outline chapters after {max_attempts} attempts. Last error: {last_error}"
        return state

    # 发送 PPT 初始化信息，包含总页数和每页标题
    ppt_info = {
        "type": "ppt_init",
        "total": len(final_pages),
        "pages": [{"title": p['title'], "type": p['type']} for p in final_pages]
    }
    stream_log(state, ppt_info)

    # 立即将封面和目录页推入队列
    page_queue = state.get('page_queue')
    if page_queue:
        for i, p in enumerate(final_pages):
            if p['type'] in ['cover', 'toc']:
                await page_queue.put({
                    "index": i,
                    "page": p
                })

    return {"outline": final_outline, "pages": final_pages, "language": language}
