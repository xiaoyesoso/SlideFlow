import os
import json
import asyncio
import logging
import datetime
import requests
from typing import List, Dict, Any, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from ddgs import DDGS
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from openai import OpenAI
import sys

# Add the parent directory to sys.path to import from local files like utils
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from utils.html_to_pdf import save_htmls_to_pdf
from utils.html_to_ppt import html_to_ppt
from utils.pdf_utils import extract_text_from_pdfs

# Load config
def load_config():
    path = os.path.join(ROOT_DIR, 'config', 'config.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

config = load_config()
client = OpenAI(
    api_key=config.get("api_key"),
    base_url=config.get("base_url")
)
MODEL_ID = config.get("model")

# Setup logging
logger = logging.getLogger("ppt_graph")
logger.setLevel(logging.INFO)
# Default handler if none provided
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

def stream_log(state: Dict[str, Any], message: Any):
    """Logs to the standard logger and the state's log_queue if provided."""
    if isinstance(message, str):
        logger.info(message)
    log_queue = state.get('log_queue')
    if log_queue:
        try:
            log_queue.put(message)
        except Exception:
            pass

def log_prompt(state: Dict[str, Any], prompt: str, node_name: str = ""):
    """Explicitly logs a prompt to the stream for client-side visibility."""
    header = f"\n{'='*20} PROMPT FOR {node_name} {'='*20}"
    stream_log(state, header)
    stream_log(state, prompt)
    footer = f"{'='*50}\n"
    stream_log(state, footer)

def log_llm_input(messages: List[Dict[str, str]], node_name: str = "", state: Dict[str, Any] = None):
    if state:
        # Also use log_prompt style for streaming if state is available
        prompt_str = "\n".join([f"[{msg.get('role', '').upper()}]: {msg.get('content', '')}" for msg in messages])
        log_prompt(state, prompt_str, node_name)
    else:
        header = f"\n{'='*20} LLM INPUT ({node_name}) {'='*20}"
        logger.info(header)
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            logger.info(f"[{role.upper()}]:\n{content}\n")
        logger.info(f"{'='*50}\n")

# Define State
class PPTState(TypedDict):
    topic: str
    template_name: str
    language: str  # 'en' or 'zh'
    outline: Dict[str, Any]
    pages: List[Dict[str, Any]]  # Each page: {type: str, title: str, content: Any, images: List, html: str}
    pdf_path: str
    pptx_path: str
    output_dir: str
    html_dir: str
    error: str
    log_queue: Any # For streaming logs to client
    pdf_content: str # Extracted text from uploaded PDFs
    enable_search: bool # Whether to search internet

# Helper to load prompts
def load_prompt(name):
    path = os.path.join(ROOT_DIR, 'prompts', f'{name}.txt')
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()

# Helper to get template HTML
def get_template_html(template_name, page_type, state: Dict[str, Any] = None):
    if not template_name:
        return ""
    
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    # If template_name is an absolute path, use it directly
    if os.path.isabs(template_name):
        template_dir = template_name
    else:
        # Otherwise assume it's relative to few_shot
        template_dir = os.path.join(ROOT_DIR, 'few_shot', template_name)
    
    if not os.path.exists(template_dir):
        log(f"Warning: Template directory not found: {template_dir}")
        return ""
    
    ref_contents = []
    # Match files starting with page_type (e.g., content1.html, content2.html for page_type='content')
    files = [f for f in os.listdir(template_dir) if f.startswith(page_type) and f.endswith('.html')]
    files.sort()
    result_parts = []
    for file in files:
        try:
            with open(os.path.join(template_dir, file), 'r', encoding='utf-8') as f:
                content = f.read().strip()
                result_parts.append(f"--- {page_type} 模板参考页面: {file} ---\n{content}")
        except Exception as e:
            log(f"Error reading template file {file}: {e}")
    
    if not result_parts:
        return ""
    
    return "\n\n" + "\n\n".join(result_parts) + "\n"

def is_ratelimit_error(exception):
    return "Ratelimit" in str(exception) or "202" in str(exception)

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(is_ratelimit_error),
    before_sleep=lambda retry_state: logger.info(f"Ratelimit detected, retrying in {retry_state.next_action.sleep} seconds... (Attempt {retry_state.attempt_number})")
)
def safe_ddgs_text(ddgs, topic, state: Dict[str, Any] = None):
    # Try different regions to avoid empty results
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
                raise e # Trigger retry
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
                    raise e # Trigger retry
                log(f"News search in {region} failed: {e}")
                continue
    return results

@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception(is_ratelimit_error),
    before_sleep=lambda retry_state: logger.info(f"Ratelimit detected for image search, retrying in {retry_state.next_action.sleep} seconds... (Attempt {retry_state.attempt_number})")
)
def safe_unsplash_images(query, state: Dict[str, Any] = None):
    """Search for high-quality images from professional sources."""
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    # 1. 尝试英文搜索，这在 Unsplash/Pexels 等站点效果更好
    # 我们简单通过 LLM 转换 query 为英文关键词
    english_query = query
    try:
        messages = [
            {"role": "system", "content": "You are a professional image search assistant. Translate the following Chinese PPT slide topic into 3-5 high-quality English keywords for stock photo searching. Output only keywords separated by spaces."},
            {"role": "user", "content": query}
        ]
        resp = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.3
        )
        english_query = resp.choices[0].message.content.strip()
        log(f"Translated query for HD search: {english_query}")
    except Exception as e:
        log(f"Translation failed, using original query: {e}")

    # 2. 构造精细化的搜索词，排除 UGC 干扰，锁定专业图库
    # 增加 -mermaid 等排除词，并增加 poster, cinematic 等质量词
    refined_query = f"{english_query} (site:unsplash.com OR site:pexels.com OR site:pixabay.com) -mermaid -flower professional photography cinematic high resolution"
    log(f"Searching for HD images with refined query: {refined_query}")
    
    with DDGS() as ddgs:
        # 增加 max_results 以便后续过滤
        results = list(ddgs.images(refined_query, region='wt-wt', safesearch='moderate', max_results=10))
        
        # 3. 严格过滤逻辑
        hd_results = []
        for r in results:
            url = r.get('image', '')
            width = r.get('width', 0) or 0
            height = r.get('height', 0) or 0
            title = r.get('title', '').lower()
            
            # 过滤掉常见的无关 UGC 标签
            if any(x in title for x in ['mermaid', 'flower', 'butterfly', 'wallpaper']):
                continue
                
            # 优先选择高清大图 (宽度 > 1200)
            if width > 1200:
                hd_results.append(r)
        
        if not hd_results:
            log("No HD results found with strict filter, relaxing constraints...")
            hd_results = results[:3]
            
        return hd_results

def safe_ddgs_images(ddgs, query, state: Dict[str, Any] = None):
    # Try different regions for images
    regions = ['wt-wt', 'cn-zh']
    results = []
    
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    for region in regions:
        try:
            log(f"Searching images in region: {region} for: {query}")
            results = list(ddgs.images(query, region=region, safesearch='moderate', max_results=3))
            if results:
                break
        except Exception as e:
            if is_ratelimit_error(e):
                raise e
            log(f"Image search in {region} failed: {e}")
            continue
    return results

def format_images_for_prompt(images):
    if not images:
        return "无"
    
    formatted = []
    for img in images:
        if isinstance(img, dict):
            url = img.get('url', '')
            desc = img.get('description', '无描述')
            w = img.get('width', '未知')
            h = img.get('height', '未知')
            formatted.append(f"- URL: {url}\n  描述: {desc}\n  尺寸: {w}x{h}")
        else:
            formatted.append(f"- URL: {img}")
    return "\n".join(formatted)

def extract_json(s):
    if not s: return {}
    import re
    s = re.sub(r'```json\s*', '', s)
    s = re.sub(r'```\s*', '', s).strip()
    
    try:
        return json.loads(s, strict=False)
    except:
        pass

    # Stack-based extraction for both {} and []
    def find_json_structures(text):
        structures, stack, start = [], [], -1
        pairs = {'{': '}', '[': ']'}
        for i, char in enumerate(text):
            if char in pairs.keys():
                if not stack: start = i
                stack.append(char)
            elif char in pairs.values():
                if stack:
                    opening = stack.pop()
                    if pairs[opening] == char:
                        if not stack:
                            try:
                                content = text[start:i+1].replace('“', '"').replace('”', '"')
                                structures.append(json.loads(content, strict=False))
                            except: pass
        return structures

    objs = find_json_structures(s)
    if not objs:
        # Try regex fallback for both {} and []
        match = re.search(r'(\{.*\}|\[.*\])', s, re.DOTALL)
        if match:
            try: 
                content = match.group(1).replace('“', '"').replace('”', '"')
                return json.loads(content, strict=False)
            except: pass
        return {}
    
    if len(objs) == 1: return objs[0]
    
    # Merging logic
    # If all are dicts, merge them
    if all(isinstance(o, dict) for o in objs):
        merged = {}
        for obj in objs:
            # Special handling for 'chapters'
            if 'chapters' in obj and 'chapters' in merged:
                if isinstance(obj['chapters'], list) and isinstance(merged['chapters'], list):
                    merged['chapters'].extend(obj['chapters'])
                for k, v in obj.items():
                    if k != 'chapters': merged[k] = v
            else:
                merged.update(obj)
        return merged
    
    # If we have multiple objects and some are lists, combine all lists or return the first non-empty list
    combined_list = []
    for o in objs:
        if isinstance(o, list):
            combined_list.extend(o)
    
    if combined_list:
        return combined_list
            
    return objs[0] if objs else {}

# Node 1: Search and Generate Outline
def search_outline_node(state: PPTState):
    topic = state['topic']
    template_name = state['template_name']
    pdf_content = state.get('pdf_content', '')
    enable_search = state.get('enable_search', True)
    stream_log(state, f"--- Node 1: Searching and Generating Outline for topic: {topic} ---")
    
    # Determine target language based on topic
    language = "zh"
    if not any('\u4e00' <= char <= '\u9fff' for char in topic):
        language = "en"
    stream_log(state, f"Target language determined by topic: {language}")
    
    search_context = ""
    if pdf_content:
        search_context += f"\n--- 上传的 PDF 文件参考内容 (优先参考) ---\n{pdf_content[:5000]}\n" # Limit content size for LLM
        stream_log(state, f"Included PDF content ({len(pdf_content)} chars) in outline generation context.")

    if enable_search:
        try:
            stream_log(state, "Starting internet search for real-time context...")
            with DDGS() as ddgs:
                results = safe_ddgs_text(ddgs, topic, state=state)
                if results:
                    stream_log(state, f"Search successful, found {len(results)} results.")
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
            # content_pages will be inserted here in the next node
        
        end = outline.get("end", {})
        pages.append({
            "type": "end", "title": end.get("title", "THANK YOU" if lang == "en" else "谢谢观看"),
            "content": {"signature": end.get("signature", cover.get("signature", ""))},
            "images": [], "html": ""
        })
        return pages

    # --- LLM Generation with Self-Correction ---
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
            
            resp = client.chat.completions.create(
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
        return {"error": f"Failed to generate outline chapters after {max_attempts} attempts. Last error: {last_error}"}

    return {"outline": final_outline, "pages": final_pages, "language": language}

# Node 2: Generate Chapter Content via Deep Search
async def chapter_content_node(state: PPTState):
    topic = state['topic']
    outline = state['outline']
    language = state.get('language', 'zh')
    pages = state['pages']
    pdf_content = state.get('pdf_content', '')
    enable_search = state.get('enable_search', True)
    
    stream_log(state, f"--- Node 2: Generating Chapter Content for topic: {topic} ---")
    
    chapters = outline.get('chapters', [])
    new_pages = []
    
    # Copy cover and toc
    for p in pages:
        if p['type'] in ['cover', 'toc']:
            new_pages.append(p)
    
    language_instruction = "请使用中文输出。" if language == "zh" else "Please use English."
    system_prompt = load_prompt('chapter_content')
    
    for chapter in chapters:
        chapter_title = chapter.get('chapter_title', '')
        chapter_summary = chapter.get('chapter_summary', '')
        
        # Find the chapter slide in original pages
        chapter_slide = next((p for p in pages if p['type'] == 'chapter' and p['title'] == chapter_title), None)
        if chapter_slide:
            new_pages.append(chapter_slide)
        else:
            new_pages.append({"type": "chapter", "title": chapter_title, "content": {"summary": chapter_summary}, "images": [], "html": ""})

        # Search context for this chapter
        chapter_search_context = ""
        if pdf_content:
            # Simple retrieval: search for chapter title in PDF content or just include relevant chunk
            # For simplicity now, we'll just include the whole PDF content if it's not too long
            # or a relevant portion. LLM will handle the extraction.
            chapter_search_context += f"\n--- 上传的 PDF 文件相关内容 (优先参考) ---\n{pdf_content[:8000]}\n"

        if enable_search:
            try:
                search_query = f"{topic} {chapter_title} {chapter_summary}"
                stream_log(state, f"Deep searching for chapter: {chapter_title}...")
                with DDGS() as ddgs:
                    results = safe_ddgs_text(ddgs, search_query, state=state)
                    if results:
                        chapter_search_context += "\n--- 章节实时参考信息 ---\n"
                        for r in results:
                            chapter_search_context += f"标题: {r.get('title')}\n内容: {r.get('body')}\n\n"
            except Exception as e:
                stream_log(state, f"Chapter search failed: {e}")
        else:
            stream_log(state, f"Chapter search disabled for: {chapter_title}")

        # Generate content pages for this chapter
        try:
            user_prompt_template = load_prompt('user_chapter_content')
            user_msg = user_prompt_template.format(
                topic=topic,
                chapter_title=chapter_title,
                chapter_summary=chapter_summary,
                chapter_search_context=chapter_search_context,
                language_instruction=language_instruction
            )
            
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_msg}]
            log_llm_input(messages, f"chapter_content_node - {chapter_title}", state=state)
            
            loop = asyncio.get_event_loop()
            resp = await loop.run_in_executor(None, lambda: client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            ))
            
            content = resp.choices[0].message.content.strip()
            # Always log raw content for debugging Node 2
            stream_log(state, f"DEBUG Node 2 Response for {chapter_title}: {content[:500]}")
            
            chapter_pages_data = extract_json(content)
            stream_log(state, f"Extracted JSON type: {type(chapter_pages_data)}")

            if not isinstance(chapter_pages_data, list):
                if isinstance(chapter_pages_data, dict) and 'content_pages' in chapter_pages_data:
                    chapter_pages_data = chapter_pages_data['content_pages']
                elif isinstance(chapter_pages_data, dict) and len(chapter_pages_data) > 0:
                    # If it's a single dict, wrap it in a list
                    chapter_pages_data = [chapter_pages_data]
                else:
                    chapter_pages_data = []
            
            stream_log(state, f"Successfully generated {len(chapter_pages_data)} pages for chapter: {chapter_title}")
            
            for cp in chapter_pages_data:
                new_pages.append({
                    "type": "content",
                    "title": cp.get("title", ""),
                    "content": {
                        "background_info": cp.get("background_info", ""),
                        "overall_outline": topic
                    },
                    "images": [],
                    "html": ""
                })
            stream_log(state, f"Generated {len(chapter_pages_data) if isinstance(chapter_pages_data, list) else 0} content pages for chapter: {chapter_title}")
        except Exception as e:
            stream_log(state, f"Error generating content for chapter {chapter_title}: {e}")

    # Add end slide
    for p in pages:
        if p['type'] == 'end':
            new_pages.append(p)
            
    stream_log(state, f"Total pages after chapter content generation: {len(new_pages)}")
    return {"pages": new_pages}


# Node 3: Search Images for Slides
async def image_search_node(state: PPTState):
    pages = state['pages']
    topic = state['topic']
    language = state.get('language', 'zh')
    stream_log(state, f"--- Node 3: Searching HD Poster Images for {len(pages)} Pages ---")
    
    for i, page in enumerate(pages):
        page_type = page['type']
        page_title = page['title']
        
        # Construct a more specific query targeting HD poster-style images
        if page_type == 'cover':
            query = f"{topic} cinematic professional poster photography"
        elif page_type == 'toc':
            query = f"{topic} corporate abstract business background"
        elif page_type == 'chapter':
            summary = page['content'].get('summary', '')
            query = f"{topic} {page_title} professional concept photography"
        elif page_type == 'content':
            info = page['content'].get('background_info', '')
            query = f"{topic} {page_title} {info[:30]} cinematic hd"
        else:
            query = f"{topic} {page_title} high resolution"
        
        stream_log(state, f"[{i+1}/{len(pages)}] Searching HD images for [{page_type}] with query: {query}")
        try:
            # Add delay to avoid 403
            await asyncio.sleep(1.0)
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, lambda: safe_unsplash_images(query, state=state))
            page['images'] = [
                {
                    "url": r.get('image'),
                    "width": r.get('width'),
                    "height": r.get('height'),
                    "description": r.get('title', '')
                } 
                for r in results if r.get('image')
            ]
            for img in page['images']:
                stream_log(state, f"IMAGE_ASSET: {img['url']}")
                stream_log(state, {"type": "hd_image", "content": img['url']})
            stream_log(state, f"Found {len(page['images'])} HD images")
        except Exception as e:
            stream_log(state, f"HD image search failed for {query}: {e}")
            page['images'] = []
            
    stream_log(state, "--- Node 3: Image Search Completed ---")
    return {"pages": pages}

# Node 4: Generate HTML for Slides
async def html_generation_node(state: PPTState):
    pages = state['pages']
    template_name = state['template_name']
    language = state.get('language', 'zh')
    html_dir = state.get('html_dir', '')
    stream_log(state, f"--- Node 4: Generating HTML for {len(pages)} Pages (Language: {language}) ---")
    
    lang_instruction = "请确保所有生成的文字内容（标题、正文、标签等）均为中文。"
    if language == "en":
        lang_instruction = "IMPORTANT: Ensure ALL generated text content (titles, body text, badges, etc.) is in English. DO NOT use Chinese."

    async def generate_page_html(page, index, total):
        page_type = page['type']
        page_title = page['title']
        page_content = page['content']
        page_images = page['images']
        
        stream_log(state, f"[{index+1}/{total}] Generating HTML for page [{page_type}]: {page_title}")
        
        prompt = ""
        system_prompt_key = page_type
        user_prompt_template = load_prompt(f"user_{page_type}")
        
        if page_type == 'cover':
            template_html = get_template_html(template_name, 'cover', state=state)
            prompt = user_prompt_template.format(
                page_title=page_title,
                sub_title=page_content.get('sub_title', ''),
                signature=page_content.get('signature', ''),
                page_images=format_images_for_prompt(page_images),
                lang_instruction=lang_instruction,
                template_html=template_html
            )
        elif page_type == 'toc':
            template_html = get_template_html(template_name, 'toc', state=state)
            prompt = user_prompt_template.format(
                sections=json.dumps(page_content.get('sections', []), ensure_ascii=False),
                lang_instruction=lang_instruction,
                template_html=template_html
            )
        elif page_type == 'chapter':
            template_html = get_template_html(template_name, 'chapter', state=state)
            prompt = user_prompt_template.format(
                page_title=page_title,
                summary=page_content.get('summary', ''),
                page_images=format_images_for_prompt(page_images),
                lang_instruction=lang_instruction,
                template_html=template_html
            )
        elif page_type == 'content':
            template_html = get_template_html(template_name, 'content', state=state)
            prompt = user_prompt_template.format(
                page_title=page_title,
                background_info=page_content.get('background_info', ''),
                overall_outline=page_content.get('overall_outline', ''),
                page_images=format_images_for_prompt(page_images),
                lang_instruction=lang_instruction,
                template_html=template_html
            )
        elif page_type == 'end':
            template_html = get_template_html(template_name, 'end', state=state)
            prompt = user_prompt_template.format(
                page_title=page_title,
                signature=page_content.get('signature', ''),
                page_images=format_images_for_prompt(page_images),
                lang_instruction=lang_instruction,
                template_html=template_html
            )

        try:
            # Use asyncio to run the synchronous client call in a thread pool
            # or just use an async client if available. For now, we'll keep it simple.
            messages = [
                {"role": "system", "content": load_prompt(system_prompt_key)},
                {"role": "user", "content": prompt}
            ]
            log_llm_input(messages, f"html_generation_node - {page_type}", state=state)
            
            loop = asyncio.get_event_loop()
            resp = await loop.run_in_executor(None, lambda: client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7
            ))
            html = resp.choices[0].message.content.strip()
            if "```html" in html:
                html = html.split("```html")[1].split("```")[0]
            elif "```" in html:
                html = html.split("```")[1].split("```")[0]
            
            html = html.strip()
            # 记录生成的 HTML 内容，以便流式输出捕获
            stream_log(state, f"--- Generated HTML for Page {index+1} ---\n{html}\n--- End of HTML for Page {index+1} ---")
            stream_log(state, {"type": "html_preview", "index": index + 1, "content": html})
            
            # Save to disk
            if html_dir:
                html_file_path = os.path.join(html_dir, f"slide_{index+1}.html")
                with open(html_file_path, "w", encoding="utf-8") as f:
                    f.write(html)
                stream_log(state, f"Saved HTML for page {index+1} to {html_file_path}")

            page['html'] = html
            stream_log(state, f"[{index+1}/{total}] Successfully generated HTML for page: {page_title}")
        except Exception as e:
            stream_log(state, f"Error generating HTML for page {index+1}: {e}")
            page['html'] = ""
        
        return page

    # Run all generations in parallel
    total_pages = len(pages)
    tasks = [generate_page_html(page, i, total_pages) for i, page in enumerate(pages)]
    updated_pages = await asyncio.gather(*tasks)

    stream_log(state, "--- Node 4: HTML Generation Completed ---")
    return {"pages": updated_pages}

# Node 5: Synthesize PDF
async def pdf_synthesis_node(state: PPTState):
    pages = state['pages']
    topic = state['topic']
    output_dir = state['output_dir']
    stream_log(state, f"--- Node 5: Synthesizing PDF for topic: {topic} ---")
    
    slides_html = [p['html'] for p in pages if p.get('html')]
    stream_log(state, f"Collected {len(slides_html)} HTML slides for synthesis.")
    
    if not slides_html:
        stream_log(state, "Error: No slides generated, cannot synthesize PDF.")
        return {"error": "No slides generated"}
    
    output_filename = f"{topic.replace(' ', '_')}.pdf"
    output_path = os.path.join(output_dir, output_filename)
    stream_log(state, f"Target PDF path: {output_path}")
    
    try:
        stream_log(state, "Launching browser and generating PDF via Playwright...")
        success = await save_htmls_to_pdf(slides_html, output_path)
        if success:
            stream_log(state, f"--- Node 5: PDF Synthesis Completed: {output_path} ---")
            return {"pdf_path": output_path}
        else:
            stream_log(state, "PDF synthesis failed (save_htmls_to_pdf returned False).")
            return {"error": "PDF synthesis failed"}
    except Exception as e:
        stream_log(state, f"PDF synthesis failed with exception: {e}")
        return {"error": f"PDF synthesis failed: {str(e)}"}

# Node 6: Convert HTML directly to PPTX
async def html_to_pptx_node(state: PPTState):
    html_dir = state.get('html_dir')
    topic = state['topic']
    output_dir = state['output_dir']
    
    if not html_dir or not os.path.exists(html_dir):
        stream_log(state, "Error: HTML directory not found, cannot convert to PPTX.")
        return {"error": "HTML directory not found"}
    
    pptx_path = os.path.join(output_dir, f"{topic.replace(' ', '_')}.pptx")
    stream_log(state, f"--- Node 6: Converting HTML directly to PPTX: {html_dir} -> {pptx_path} ---")
    
    try:
        success = await html_to_ppt(html_dir, pptx_path)
        if success:
            stream_log(state, f"PPTX conversion successful: {pptx_path}")
            return {"pptx_path": pptx_path}
        else:
            stream_log(state, "PPTX conversion failed (html_to_ppt returned False).")
            return {"error": "PPTX conversion failed"}
    except Exception as e:
        stream_log(state, f"PPTX conversion failed with exception: {e}")
        return {"error": f"PPTX conversion failed: {str(e)}"}

# Build Graph
def create_ppt_graph():
    workflow = StateGraph(PPTState)
    
    workflow.add_node("search_outline", search_outline_node)
    workflow.add_node("chapter_content", chapter_content_node)
    workflow.add_node("image_search", image_search_node)
    workflow.add_node("html_generation", html_generation_node)
    workflow.add_node("pdf_synthesis", pdf_synthesis_node)
    workflow.add_node("html_to_pptx", html_to_pptx_node)
    
    workflow.set_entry_point("search_outline")
    workflow.add_edge("search_outline", "chapter_content")
    workflow.add_edge("chapter_content", "image_search")
    workflow.add_edge("image_search", "html_generation")
    workflow.add_edge("html_generation", "pdf_synthesis")
    workflow.add_edge("html_generation", "html_to_pptx")
    workflow.add_edge("pdf_synthesis", END)
    workflow.add_edge("html_to_pptx", END)
    
    return workflow.compile()

# Run the graph
async def run_ppt_generation(topic: str, template_name: str, language: str = 'zh', log_queue: Any = None, pdf_paths: List[str] = None, enable_search: bool = True, stop_event: asyncio.Event = None):
    # Dummy state for initial logging before initial_state is fully populated
    pre_state = {"log_queue": log_queue}
    
    stream_log(pre_state, f"\n{'#'*30} STARTING PPT GENERATION WORKFLOW {'#'*30}")
    stream_log(pre_state, f"Topic: {topic}")
    stream_log(pre_state, f"Template: {template_name}")
    stream_log(pre_state, f"Language: {language}")
    stream_log(pre_state, f"Enable Internet Search: {enable_search}")
    
    # Extract text from PDFs if provided
    pdf_content = ""
    if pdf_paths:
        stream_log(pre_state, f"Extracting text from {len(pdf_paths)} PDF files...")
        pdf_content = extract_text_from_pdfs(pdf_paths)
        stream_log(pre_state, f"Extracted {len(pdf_content)} characters of text from PDFs.")

    graph = create_ppt_graph()
    
    # Generate a unique directory name for this run using timestamp and topic
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"{timestamp}_{topic.replace(' ', '_')}"
    output_dir = os.path.join(ROOT_DIR, 'output', folder_name)
    
    os.makedirs(output_dir, exist_ok=True)
    stream_log(pre_state, f"Created output directory: {output_dir}")
    
    initial_state = {
        "topic": topic,
        "template_name": template_name,
        "language": language,
        "outline": {},
        "pages": [],
        "pdf_path": "",
        "pptx_path": "",
        "output_dir": output_dir,
        "html_dir": output_dir, # Use output_dir for HTML files as well
        "error": "",
        "log_queue": log_queue,
        "pdf_content": pdf_content,
        "enable_search": enable_search
    }
    
    # Debug: Check initial state
    # stream_log(initial_state, f"Initial State: {json.dumps(initial_state, indent=2)}")
    
    stream_log(initial_state, "Invoking LangGraph workflow...")
    # Run the graph and collect results
    try:
        final_state = initial_state
        async for event in graph.astream(initial_state, stream_mode="updates"):
            # Check for stop signal
            if stop_event and stop_event.is_set():
                stream_log(initial_state, "!!! Stop signal received, terminating workflow !!!")
                return None

            # Each event is a dict where key is node name and value is the updated state fragment
            node_name = list(event.keys())[0]
            update = event[node_name]
            stream_log(initial_state, f"--- Node '{node_name}' execution finished ---")
            
            # Manually update our local state to ensure continuity
            for key, value in update.items():
                final_state[key] = value
                
        result = final_state
    except Exception as e:
        logger.error(f"Error during graph execution: {e}")
        initial_state["error"] = str(e)
        result = initial_state
    
    if result.get("error"):
        stream_log(initial_state, f"{'!'*10} WORKFLOW ERROR: {result.get('error')} {'!'*10}")
    else:
        stream_log(initial_state, f"{'='*10} WORKFLOW COMPLETED SUCCESSFULLY {'='*10}")
        stream_log(initial_state, f"Final PDF: {result.get('pdf_path')}")
        stream_log(initial_state, f"Final PPTX: {result.get('pptx_path')}")
    
    stream_log(initial_state, f"{'#'*70}\n")
    return result
