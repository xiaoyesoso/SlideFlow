import asyncio
import os
import re
from core.state import (
    PPTState, stream_log, log_llm_input, load_prompt, 
    client, MODEL_ID, ROOT_DIR, get_template_html, _stop_events
)
from core.nodes.images import search_hd_backgrounds
from core.nodes.html import format_images_for_prompt, sanitize_filename

async def process_single_page(index, p, state, html_dir, semaphore):
    """
    Process a single page: Search Images -> Generate HTML
    Returns (index, p) to help with sorting.
    """
    async with semaphore:  # Limit concurrency to avoid rate limits
        task_id = state.get('task_id')
        if task_id and task_id in _stop_events and _stop_events[task_id].is_set():
            return index, p

        topic = state['topic']
        template_name = state['template_name']
        outline = state['outline']
        language = state.get('language', 'zh')
        
        # --- Step 1: Image Search ---
        stream_log(state, {
            "type": "ppt_page_status",
            "index": index,
            "status": "generating",
            "title": p['title'],
            "type": p['type'],
            "step": "searching_images"
        })
        
        search_query = topic if p['type'] == 'cover' else f"{topic} {p['title']}"
        
        results = []
        try:
            results = await search_hd_backgrounds(search_query, state)
        except Exception as e:
            stream_log(state, f"HD background search failed for page {index+1}: {e}")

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
                stream_log(state, {
                    "type": "hd_image", 
                    "content": img_url, 
                    "page_index": index, 
                    "page_title": p['title'], 
                    "page_type": p['type']
                })
        
        p['images'] = images

        # --- Step 2: Waiting/Transition ---
        stream_log(state, {
            "type": "ppt_page_status",
            "index": index,
            "status": "generating",
            "title": p['title'],
            "type": p['type'],
            "step": "waiting_html"
        })

        # --- Step 3: HTML Generation ---
        stream_log(state, {
            "type": "ppt_page_status",
            "index": index,
            "status": "generating",
            "title": p['title'],
            "type": p['type'],
            "step": "generating_html"
        })

        lang_instruction = "请确保生成的文字内容均为中文。" if language == "zh" else "IMPORTANT: Ensure ALL generated text content is in English."
        system_prompt = load_prompt('html_generation')
        
        template_ref_html = get_template_html(template_name, p['type'], state=state)
        
        user_prompt = f"请为我生成一页 PPT {p['type']} HTML。\n入参信息：\n"
        p_type = p['type']
        
        if p_type == 'cover':
            user_prompt += f"- 主标题：{p['title']}\n- 副标题：{p['content'].get('sub_title', '')}\n- 署名：{p['content'].get('signature', '')}\n"
        elif p_type == 'toc':
            user_prompt += f"- 目录结构：{', '.join(p['content'].get('sections', []))}\n"
        elif p_type == 'chapter':
            user_prompt += f"- 章节标题：{p['title']}\n"
        elif p_type == 'content':
            user_prompt += f"- 整体大纲：{outline}\n- 当前页标题：{p['title']}\n- 背景信息：{p['content']}\n"
        elif p_type == 'end':
            user_prompt += f"- 结尾标题：{p['title']}\n- 署名：{p['content'].get('signature', '')}\n"
            
        user_prompt += f"- 图片素材库：\n{format_images_for_prompt(p['images'])}\n{lang_instruction}\n"
        
        if template_ref_html:
            user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格）：\n{template_ref_html}\n"
            
        user_prompt += "\n请直接输出 HTML 代码。"

        try:
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
            
            resp = await client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7
            )
            html = resp.choices[0].message.content.strip()
            if html.startswith("```html"): html = html[7:]
            if html.endswith("```"): html = html[:-3]
            html = html.strip()
            
            filename = f"page_{index+1:02d}_{p_type}.html"
            filepath = os.path.join(html_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)
            
            p['html'] = html
            stream_log(state, {"type": "html_preview", "index": index, "content": html, "page_title": p['title'], "page_type": p['type']})
            
            stream_log(state, {
                "type": "ppt_page_status",
                "index": index,
                "status": "completed",
                "title": p['title'],
                "type": p_type,
                "step": "generating_html"
            })
            
        except Exception as e:
            stream_log(state, f"Failed to generate HTML for {p['title']}: {e}")
            
        return index, p

async def page_generation_node(state: PPTState):
    if state.get('error'):
        return state

    topic = state['topic']
    page_queue = state.get('page_queue')
    
    stream_log(state, f"--- Node 3+4: Streaming Parallel Image Search & HTML Generation for: {topic} ---")
    
    # Setup HTML directory
    safe_topic = sanitize_filename(topic) or "untitled"
    html_dir = os.path.join(ROOT_DIR, 'output', f"{safe_topic}_{os.getpid()}")
    os.makedirs(html_dir, exist_ok=True)
    
    # Concurrency control (e.g., max 5 parallel tasks)
    semaphore = asyncio.Semaphore(5)
    
    active_tasks = []
    
    if not page_queue:
        pages = state.get('pages', [])
        for i, p in enumerate(pages):
            active_tasks.append(process_single_page(i, p, state, html_dir, semaphore))
    else:
        while True:
            item = await page_queue.get()
            if item is None: break
            task = asyncio.create_task(process_single_page(item['index'], item['page'], state, html_dir, semaphore))
            active_tasks.append(task)
            
    # 等待所有任务完成并获取结果 (index, page)
    results = await asyncio.gather(*active_tasks)
    
    # 按原始索引排序并提取页面
    results.sort(key=lambda x: x[0])
    sorted_pages = [r[1] for r in results]

    if not any(p.get('html') for p in sorted_pages if p['type'] != 'stop_signal'):
        state['error'] = "No HTML content was generated for any page."
        return state

    stream_log(state, "--- Node 3+4 Completed ---")
    
    # 注意：这里我们只更新 pages 中的 HTML 和图片信息，而不是替换整个列表
    # 实际上由于我们已经使用了 Annotated[List, operator.add]，
    # 我们应该返回包含 HTML 的新页面对象，或者在 state 中就地修改。
    # 为了简单且符合 LangGraph 逻辑，我们返回 html_dir，
    # 而页面内容的更新已经在 process_single_page 中通过修改对象引用完成了。
    return {"html_dir": html_dir}
