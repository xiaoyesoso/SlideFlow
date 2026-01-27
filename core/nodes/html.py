import os
import re
from core.state import (
    PPTState, stream_log, log_llm_input, load_prompt, 
    client, MODEL_ID, ROOT_DIR, get_template_html, _stop_events
)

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

def sanitize_filename(name):
    # Remove characters that aren't alphanumeric, spaces, dots, underscores, or hyphens
    return re.sub(r'[^\w\s\.-]', '', name).strip()

async def html_generation_node(state: PPTState):
    if state.get('error'):
        return state

    topic = state['topic']
    pages = state['pages']
    template_name = state['template_name']
    outline = state['outline']
    language = state.get('language', 'zh')
    task_id = state.get('task_id')
    stream_log(state, f"--- Node 4: Generating HTML for topic: {topic} ---")
    
    # Sanitize topic for directory name
    safe_topic = sanitize_filename(topic) or "untitled"
    html_dir = os.path.join(ROOT_DIR, 'output', f"{safe_topic}_{os.getpid()}")
    os.makedirs(html_dir, exist_ok=True)
    
    new_pages = []
    lang_instruction = "请确保生成的文字内容均为中文。" if language == "zh" else "IMPORTANT: Ensure ALL generated text content is in English."
    
    cover_html = ""
    existing_content_html = []
    
    system_prompt = load_prompt('html_generation')
    
    for i, p in enumerate(pages):
        if task_id and task_id in _stop_events and _stop_events[task_id].is_set():
            stream_log(state, f"Stop signal received, halting HTML generation for task: {task_id}")
            new_pages.append(p)
            continue

        p_type = p['type']
        stream_log(state, f"Generating HTML for page {i+1}/{len(pages)}: {p['title']} ({p_type})")
        
        # 实时更新页面状态为“正在生成预览”
        stream_log(state, {
            "type": "ppt_page_status",
            "index": i,
            "status": "generating",
            "title": p['title'],
            "type": p_type,
            "step": "generating_html"
        })
        template_ref_html = get_template_html(template_name, p_type, state=state)
        
        user_prompt = f"请为我生成一页 PPT {p_type} HTML。\n入参信息：\n"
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
            
        if p_type == 'end' and cover_html:
            user_prompt += f"\n- 参考封面页 HTML（请务必保持主题风格一致）：\n{cover_html}\n"
            
        if p_type == 'content' and existing_content_html:
            user_prompt += "\n- 该章节已生成的参考风格 HTML 列表：\n"
            for idx, h in enumerate(existing_content_html[-2:]):
                user_prompt += f"--- 参考页面 {idx+1} ---\n{h}\n"

        user_prompt += "\n请直接输出 HTML 代码。"

        try:
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
            log_llm_input(messages, f"html_generation_node ({p_type})", state=state)
            
            resp = await client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7
            )
            html = resp.choices[0].message.content.strip()
            if html.startswith("```html"): html = html[7:]
            if html.endswith("```"): html = html[:-3]
            html = html.strip()
            
            if p_type == 'cover': cover_html = html
            if p_type == 'content': existing_content_html.append(html)
            
            filename = f"page_{i+1:02d}_{p_type}.html"
            filepath = os.path.join(html_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(html)
            
            p['html'] = html
            stream_log(state, {"type": "html_preview", "index": i, "content": html, "page_title": p['title'], "page_type": p['type']})
            
            # 标记当前页面生成完成
            stream_log(state, {
                "type": "ppt_page_status",
                "index": i,
                "status": "completed",
                "title": p['title'],
                "type": p_type,
                "step": "generating_html"
            })
        except Exception as e:
            stream_log(state, f"Failed to generate HTML for {p['title']}: {e}")
            
        new_pages.append(p)
        
    if not any(p.get('html') for p in new_pages if p['type'] != 'stop_signal'): # type check is a bit redundant here but safe
        state['error'] = "No HTML content was generated for any page."
        return state

    return {"pages": new_pages, "html_dir": html_dir}
