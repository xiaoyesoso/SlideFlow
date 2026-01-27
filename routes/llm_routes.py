from flask import Blueprint, request, jsonify
import json
import os
from openai import OpenAI
from core.utils.helpers import (
    load_prompt, get_reference_html, get_template_html, 
    format_image_assets, detect_language, get_lang_instruction, log_llm_input
)

llm_bp = Blueprint('llm', __name__)

def load_config():
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'config.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

config = load_config()
client = OpenAI(
    api_key=config.get("api_key"),
    base_url=config.get("base_url")
)
MODEL_ID = config.get("model")

@llm_bp.route('/generate_cover', methods=['POST'])
def generate_cover():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    main_title = data.get('main_title', '')
    sub_title = data.get('sub_title', '')
    signature = data.get('signature', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    external_ref_html = get_reference_html(data)
    template_ref_html = get_template_html(template, 'cover')

    if not main_title:
        return jsonify({"error": "Main title is required"}), 400

    lang = detect_language(main_title)
    lang_instruction = get_lang_instruction(lang)

    user_prompt = f"""请为我生成一页 PPT 封面 HTML。
入参信息：
- 主标题：{main_title}
- 副标题：{sub_title}
- 署名：{signature}
- 图片素材库（请根据描述和尺寸选择最合适的图片）：
{format_image_assets(image_urls)}
{lang_instruction}
"""
    if external_ref_html:
        user_prompt += f"\n- 外部参考 HTML（请务必参考其布局和风格）：\n{external_ref_html}\n"
    elif template_ref_html:
        user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格）：\n{template_ref_html}\n"
        
    user_prompt += "\n请直接输出 HTML 代码。"

    try:
        messages = [
            {"role": "system", "content": load_prompt('cover')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_cover")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        html_content = response.choices[0].message.content.strip()
        
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/generate_toc', methods=['POST'])
def generate_toc():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    toc_structure = data.get('toc_structure', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    external_ref_html = get_reference_html(data)
    template_ref_html = get_template_html(template, 'toc')

    if not toc_structure:
        return jsonify({"error": "TOC structure is required"}), 400

    lang = detect_language(toc_structure)
    lang_instruction = get_lang_instruction(lang)

    user_prompt = f"""请为我生成一页 PPT 目录页 HTML。
入参信息：
- 目录结构：{toc_structure}
- 图片素材库（请根据描述和尺寸选择最合适的图片）：
{format_image_assets(image_urls)}
{lang_instruction}
"""
    if external_ref_html:
        user_prompt += f"\n- 外部参考 HTML（请务必参考其布局和风格）：\n{external_ref_html}\n"
    elif template_ref_html:
        user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格）：\n{template_ref_html}\n"
        
    user_prompt += "\n请直接输出 HTML 代码。"

    try:
        messages = [
            {"role": "system", "content": load_prompt('toc')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_toc")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        html_content = response.choices[0].message.content.strip()
        
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/generate_chapter', methods=['POST'])
def generate_chapter():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    chapter_title = data.get('chapter_title', '')
    existing_chapter_html = data.get('existing_chapter_html', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    external_ref_html = get_reference_html(data)
    template_ref_html = get_template_html(template, 'chapter')

    if not chapter_title:
        return jsonify({"error": "Chapter title is required"}), 400

    lang = detect_language(chapter_title)
    lang_instruction = get_lang_instruction(lang)

    user_prompt = f"""请为我生成一页 PPT 章节页 HTML。
入参信息：
- 章节标题：{chapter_title}
- 图片素材库（请根据描述和尺寸选择最合适的图片）：
{format_image_assets(image_urls)}
{lang_instruction}
"""
    if external_ref_html:
        user_prompt += f"\n- 外部参考 HTML（请务必参考其布局和风格）：\n{external_ref_html}\n"
    elif template_ref_html:
        user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格）：\n{template_ref_html}\n"
    elif existing_chapter_html:
        user_prompt += f"\n- 参考风格 HTML（请务必保持风格排版一致）：\n{existing_chapter_html}"

    user_prompt += "\n\n请直接输出 HTML 代码。"

    try:
        messages = [
            {"role": "system", "content": load_prompt('chapter')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_chapter")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        html_content = response.choices[0].message.content.strip()
        
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/generate_content', methods=['POST'])
def generate_content():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    outline = data.get('outline', '')
    title = data.get('title', '')
    background_info = data.get('background_info', '')
    existing_content_html_list = data.get('existing_content_html', [])
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    external_ref_html = get_reference_html(data)
    template_ref_html = get_template_html(template, 'content')

    if not title:
        return jsonify({"error": "Title is required"}), 400

    lang = detect_language(title)
    lang_instruction = get_lang_instruction(lang)

    user_prompt = f"""请为我生成一页 PPT 正文内容页 HTML。
入参信息：
- 整体大纲：{outline}
- 当前页标题：{title}
- 背景信息：{background_info}
- 图片素材库（请根据描述和尺寸选择最合适的图片）：
{format_image_assets(image_urls)}
{lang_instruction}
"""
    if external_ref_html:
        user_prompt += f"\n- 外部参考 HTML（请务必参考其布局和风格，尤其是如何填充页面下半部分空间）：\n{external_ref_html}\n"
    elif template_ref_html:
        user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格，尤其是如何填充页面下半部分空间）：\n{template_ref_html}\n"
    
    if existing_content_html_list:
        user_prompt += "\n- 该章节已生成的参考风格 HTML 列表（请务必保持主题风格一致，排版可自由发挥）："
        for i, html in enumerate(existing_content_html_list):
            user_prompt += f"\n--- 参考页面 {i+1} ---\n{html}\n"

    user_prompt += "\n\n请直接输出 HTML 代码。"

    try:
        messages = [
            {"role": "system", "content": load_prompt('content')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_content")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        html_content = response.choices[0].message.content.strip()
        
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/generate_end', methods=['POST'])
def generate_end():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    title = data.get('title', 'THANK YOU')
    signature = data.get('signature', '')
    cover_html = data.get('cover_html', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    external_ref_html = get_reference_html(data)
    template_ref_html = get_template_html(template, 'end')

    lang = detect_language(title)
    lang_instruction = get_lang_instruction(lang)

    user_prompt = f"""请为我生成一页 PPT 结尾页 HTML。
入参信息：
- 结尾标题：{title}
- 署名：{signature}
- 图片素材库（请根据描述和尺寸选择最合适的图片）：
{format_image_assets(image_urls)}
{lang_instruction}
"""
    if external_ref_html:
        user_prompt += f"\n- 外部参考 HTML（请务必参考其布局和风格）：\n{external_ref_html}\n"
    elif template_ref_html:
        user_prompt += f"\n- 模板参考 HTML（请务必参考其布局和风格）：\n{template_ref_html}\n"
    elif cover_html:
        user_prompt += f"\n- 参考封面页 HTML（请务必保持主题风格一致）：\n{cover_html}\n"

    user_prompt += "\n请直接输出 HTML 代码。"

    try:
        messages = [
            {"role": "system", "content": load_prompt('end')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_end")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        html_content = response.choices[0].message.content.strip()
        
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/generate_outline', methods=['POST'])
def generate_outline():
    from ddgs import DDGS
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    query = data.get('query', '')
    reference_data = data.get('reference_data', '')
    enable_search = data.get('enable_search', False)
    pdf_paths = data.get('pdf_paths', [])

    if not query:
        return jsonify({"error": "Query is required"}), 400

    lang = detect_language(query)
    lang_instruction = get_lang_instruction(lang)

    pdf_context = ""
    if pdf_paths:
        from utils.pdf_utils import extract_text_from_pdfs
        pdf_context = f"\n--- 上传的 PDF 文件参考内容 (优先参考) ---\n{extract_text_from_pdfs(pdf_paths)[:5000]}\n"

    search_context = ""
    if enable_search:
        try:
            with DDGS() as ddgs:
                search_results = list(ddgs.text(query, region='wt-wt', safesearch='moderate', max_results=5))
                if not search_results:
                    search_results = list(ddgs.news(query, region='wt-wt', safesearch='moderate', max_results=5))
                
                if search_results:
                    search_context = "\n--- 互联网搜索实时参考信息 ---\n"
                    for r in search_results:
                        title = r.get('title')
                        body = r.get('body')
                        search_context += f"标题: {title}\n内容: {body}\n\n"
        except Exception as se:
            print(f"Search failed during outline generation: {se}")

    user_prompt = f"""请根据以下信息策划 PPT 大纲：
- 用户指令：{query}
- 参考资料：{reference_data}
{pdf_context}
{search_context}
{lang_instruction}

请直接输出 JSON 数据。"""

    try:
        messages = [
            {"role": "system", "content": load_prompt('outline')},
            {"role": "user", "content": user_prompt}
        ]
        log_llm_input(messages, "/generate_outline")
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            temperature=0.7
        )

        content = response.choices[0].message.content.strip()
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        outline_json = json.loads(content.strip())
        return jsonify(outline_json)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@llm_bp.route('/optimize_layout', methods=['POST'])
def optimize_layout():
    from playwright.sync_api import sync_playwright
    import base64
    data = request.json
    if not data or 'html' not in data:
        return jsonify({"error": "Missing html content"}), 400

    html_code = data['html']
    
    def html_to_image_base64(html_content):
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={'width': 1280, 'height': 720})
            try:
                page.set_content(html_content, wait_until='domcontentloaded', timeout=60000)
                page.wait_for_timeout(2000)
            except Exception as e:
                print(f"Warning during set_content: {e}")
            
            screenshot = page.screenshot(type='png')
            browser.close()
            return base64.b64encode(screenshot).decode('utf-8')

    try:
        image_base64 = html_to_image_base64(html_code)
        
        response = client.chat.completions.create(
            model=MODEL_ID,
            messages=[
                {
                    "role": "system", 
                    "content": load_prompt('optimize')
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"这是原始的 HTML 代码：\n{html_code}\n\n请根据截图优化它。"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{image_base64}"
                            }
                        }
                    ]
                }
            ],
            temperature=0.7
        )

        optimized_html = response.choices[0].message.content.strip()
        
        if optimized_html.startswith("```html"):
            optimized_html = optimized_html[7:]
        if optimized_html.endswith("```"):
            optimized_html = optimized_html[:-3]
        
        return jsonify({"html": optimized_html.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500
