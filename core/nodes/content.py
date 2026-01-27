import asyncio
from ddgs import DDGS
from core.state import (
    PPTState, stream_log, log_llm_input, load_prompt, 
    extract_json, client, MODEL_ID, _stop_events
)
from core.nodes.outline import safe_ddgs_text

async def chapter_content_node(state: PPTState):
    if state.get('error'):
        return state

    topic = state['topic']
    outline = state['outline']
    language = state.get('language', 'zh')
    pages = state['pages']
    pdf_paths = state.get('pdf_paths', [])
    vector_manager = state.get('vector_manager')
    enable_search = state.get('enable_search', True)
    task_id = state.get('task_id')
    
    stream_log(state, f"--- Node 2: Generating Chapter Content for topic: {topic} ---")
    
    chapters = outline.get('chapters', [])
    new_pages = []
    
    for p in pages:
        if p['type'] in ['cover', 'toc']:
            new_pages.append(p)
    
    language_instruction = "请使用中文输出。" if language == "zh" else "Please use English."
    system_prompt = load_prompt('chapter_content')
    
    for chapter in chapters:
        if task_id and task_id in _stop_events and _stop_events[task_id].is_set():
            stream_log(state, f"Stop signal received, halting content generation for task: {task_id}")
            break

        title = chapter.get("chapter_title", "").strip()
        summary = chapter.get("chapter_summary", "").strip()
        if not title: continue
        
        chapter_page = {
            "type": "chapter", 
            "title": title, 
            "content": {"summary": summary}, 
            "images": [], 
            "html": ""
        }
        new_pages.append(chapter_page)
        
        # 立即推送章节页
        if state.get('page_queue'):
            await state['page_queue'].put({
                "index": len(new_pages) - 1,
                "page": new_pages[-1]
            })
        
        stream_log(state, f"Researching content for chapter: {title}")
        
        # 初始化搜索上下文
        search_context = ""
        
        # 实时更新当前页面的状态为“正在生成内容”
        page_idx = len(new_pages) - 1
        stream_log(state, {
            "type": "ppt_page_status",
            "index": page_idx,
            "status": "generating",
            "title": title,
            "type": "chapter",
            "step": "researching"
        })
        if vector_manager and pdf_paths:
            try:
                query = f"{topic} {title}"
                stream_log(state, f"Searching vector database for: {query}")
                results = await vector_manager.search(query, top_k=5)
                if results:
                    stream_log(state, f"Found {len(results)} relevant PDF chunks")
                    search_context += f"\n--- PDF 参考内容 ---\n"
                    for r in results:
                        search_context += f"{r['text']}\n\n"
                else:
                    stream_log(state, "No relevant PDF chunks found in vector database")
            except Exception as e:
                stream_log(state, f"Vector search error: {e}")
            
        if enable_search:
            try:
                with DDGS() as ddgs:
                    results = safe_ddgs_text(ddgs, f"{topic} {title}", state=state)
                    if results:
                        if not search_context:
                            search_context = ""
                        search_context += "\n--- 互联网参考信息 ---\n"
                        for r in results:
                            search_context += f"标题: {r.get('title')}\n内容: {r.get('body')}\n\n"
            except Exception: pass

        user_prompt = f"""请为 PPT 章节 "{title}" 生成 2-3 页具体的幻灯片内容。
背景主题：{topic}
章节摘要：{summary}
参考资料：{search_context}
{language_instruction}
请直接输出 JSON 数据，格式为包含多个页面对象的列表。"""

        try:
            messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}]
            log_llm_input(messages, f"chapter_content_node ({title})", state=state)
            
            resp = await client.chat.completions.create(
                model=MODEL_ID,
                messages=messages,
                temperature=0.7,
                max_tokens=2500
            )
            content = resp.choices[0].message.content.strip()
            slides = extract_json(content)
            
            if isinstance(slides, list):
                for s in slides:
                    new_pages.append({
                        "type": "content",
                        "title": s.get("title", title),
                        "content": s.get("content", ""),
                        "images": [],
                        "html": ""
                    })
                    # 更新新添加的内容页状态
                    stream_log(state, {
                        "type": "ppt_page_status",
                        "index": len(new_pages) - 1,
                        "status": "generating",
                        "title": s.get("title", title),
                        "type": "content",
                        "step": "researching"
                    })
                    
                    # 立即将新页面推入队列，触发后续处理
                    if state.get('page_queue'):
                        await state['page_queue'].put({
                            "index": len(new_pages) - 1,
                            "page": new_pages[-1]
                        })

            elif isinstance(slides, dict) and "pages" in slides:
                for s in slides["pages"]:
                    new_pages.append({
                        "type": "content",
                        "title": s.get("title", title),
                        "content": s.get("content", ""),
                        "images": [],
                        "html": ""
                    })
                    # 更新新添加的内容页状态
                    stream_log(state, {
                        "type": "ppt_page_status",
                        "index": len(new_pages) - 1,
                        "status": "generating",
                        "title": s.get("title", title),
                        "type": "content",
                        "step": "researching"
                    })

                    # 立即将新页面推入队列，触发后续处理
                    if state.get('page_queue'):
                        await state['page_queue'].put({
                            "index": len(new_pages) - 1,
                            "page": new_pages[-1]
                        })
        except Exception as e:
            stream_log(state, f"Failed to generate content for chapter {title}: {e}")
            state['error'] = f"Content generation failed for chapter '{title}': {str(e)}"
            # 发送错误日志到前端，确保前端能收到 error 类型的消息
            stream_log(state, {
                "type": "error",
                "content": f"章节内容生成失败 ({title}): {str(e)}"
            })
            new_pages.append({
                "type": "content",
                "title": title,
                "content": summary,
                "images": [],
                "html": ""
            })

    # 补充末尾页 (End page)
    for p in pages:
        if p['type'] == 'end':
            new_pages.append(p)
            if state.get('page_queue'):
                await state['page_queue'].put({
                    "index": len(new_pages) - 1,
                    "page": p
                })

    # 标记队列结束
    if state.get('page_queue'):
        await state['page_queue'].put(None)

    # 发送 PPT 更新信息，同步最终生成的总页数
    ppt_info = {
        "type": "ppt_init",
        "total": len(new_pages),
        "pages": [{"title": p['title'], "type": p['type']} for p in new_pages]
    }
    stream_log(state, ppt_info)
    stream_log(state, "--- Node 2 Completed ---")

    # 关键修改：返回生成的页面列表，LangGraph 会通过 operator.add 合并到全局 pages
    return {"pages": new_pages}
