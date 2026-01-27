import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
from core.state import (
    PPTState, stream_log, client, MODEL_ID, logger, _stop_events
)

def is_ratelimit_error(exception):
    return "429" in str(exception) or "Ratelimit" in str(exception)

from bs4 import BeautifulSoup

from ddgs import DDGS

def fetch_images_via_ddgs(query, site="unsplash.com", count=5):
    """通过 DDGS 搜索特定站点的高清图片"""
    try:
        with DDGS() as ddgs:
            # 搜索特定站点
            full_query = f"site:{site} {query}"
            results = list(ddgs.images(full_query, safesearch='moderate', max_results=count))
            
            hd_results = []
            for r in results:
                url = r.get('image', '')
                if not url: continue
                
                # 尝试优化 URL 为更高分辨率
                if "unsplash.com" in url:
                    if "?" in url:
                        url = url.split("?")[0]
                    url += "?q=80&w=1280&auto=format&fit=crop"
                elif "pexels.com" in url:
                    if "?" in url:
                        url = url.split("?")[0]
                    url += "?auto=compress&cs=tinysrgb&w=1280&h=720&dpr=1"
                
                hd_results.append({
                    'image': url,
                    'title': r.get('title', 'HD Image'),
                    'width': 1280,
                    'height': 720
                })
            return hd_results
    except Exception as e:
        logger.error(f"DDGS image search for {site} failed: {e}")
    return []

async def search_hd_backgrounds(query, state: PPTState = None):
    """为 PPT 背景优化的搜索逻辑"""
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    # 1. 使用 LLM 生成针对“背景图”优化的英文关键词
    english_keywords = query
    try:
        messages = [
            {"role": "system", "content": "You are a professional PPT background image curator. Your task is to translate a Chinese PPT slide topic into 1-3 simple English keywords specifically optimized for searching high-quality background images. Focus on broad, searchable terms like 'technology', 'business', 'nature', 'abstract'. Output only 1-3 keywords separated by spaces."},
            {"role": "user", "content": query}
        ]
        resp = await client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.3
        )
        english_keywords = resp.choices[0].message.content.strip()
        # Ensure keywords are not too long
        english_keywords = " ".join(english_keywords.split()[:5])
        log(f"Generated HD background keywords: {english_keywords}")
    except Exception as e:
        log(f"Keyword generation failed, using original: {e}")

    # 2. 组合多种背景搜索策略，尝试多个源
    # 先尝试稍微具体一点的搜索，再尝试简单的
    search_queries = [
        f"{english_keywords} background",
        english_keywords,
    ]
    
    all_results = []
    for sq in search_queries:
        log(f"Searching HD images for: {sq}")
        # 尝试通过 DDGS 搜索 Unsplash 和 Pexels
        results = fetch_images_via_ddgs(sq, site="unsplash.com", count=5)
        if not results:
            results = fetch_images_via_ddgs(sq, site="pexels.com", count=5)
            
        if results:
            all_results.extend(results)
            if len(all_results) >= 8:
                break
                
    # 3. 去重并返回
    unique_results = []
    seen_urls = set()
    for r in all_results:
        if r['image'] not in seen_urls:
            unique_results.append(r)
            seen_urls.add(r['image'])
            
    return unique_results[:10]

async def image_search_node(state: PPTState):
    if state.get('error'):
        return state

    topic = state['topic']
    pages = state['pages']
    task_id = state.get('task_id')
    stream_log(state, f"--- Node 3: Searching HD Background Images for: {topic} ---")
    
    new_pages = []
    for i, p in enumerate(pages):
        if task_id and task_id in _stop_events and _stop_events[task_id].is_set():
            stream_log(state, f"Stop signal received, halting image search for task: {task_id}")
            new_pages.append(p)
            continue

        # 实时更新页面状态为“正在搜索素材”
        stream_log(state, {
            "type": "ppt_page_status",
            "index": i,
            "status": "generating",
            "title": p['title'],
            "type": p['type'],
            "step": "searching_images"
        })

        # 针对每一页的主题进行背景图搜索
        # 封面页使用全局主题，内容页结合页面标题
        search_query = topic if p['type'] == 'cover' else f"{topic} {p['title']}"
        stream_log(state, f"Searching HD backgrounds for slide {i+1}: {p['title']}")
        
        results = []
        try:
            results = search_hd_backgrounds(search_query, state=state)
        except Exception as e:
            stream_log(state, f"HD background search failed for page {i+1}: {e}")
        
        images = []
        for r in results:
            img_url = r.get('image', '')
            if img_url:
                images.append({
                    "url": img_url,
                    "description": r.get('title', ''),
                    "width": r.get('width', '未知'),
                    "height": r.get('height', '未知')
                })
                # 发送素材更新到前端
                stream_log(state, {
                    "type": "hd_image", 
                    "content": img_url, 
                    "page_index": i, 
                    "page_title": p['title'], 
                    "page_type": p['type']
                })
        
        p['images'] = images
        new_pages.append(p)

        # 标记该页面的素材搜索已完成，进入等待生成 HTML 状态
        stream_log(state, {
            "type": "ppt_page_status",
            "index": i,
            "status": "generating",
            "title": p['title'],
            "type": p['type'],
            "step": "waiting_html"
        })
            
    return {"pages": new_pages}
