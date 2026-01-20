from flask import Flask, request, jsonify, Response, render_template, send_file
from openai import OpenAI
import os
import json
import base64
import asyncio
import sys
import threading
import queue
import zipfile
import shutil
import time
from playwright.sync_api import sync_playwright
from ddgs import DDGS
import logging
from werkzeug.utils import secure_filename
from core.ppt_graph import run_ppt_generation, logger as graph_logger, safe_ddgs_text, safe_ddgs_images

app = Flask(__name__)

# Configure upload folder
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max upload

# Helper to load prompts from files
def load_prompt(name):
    path = os.path.join(os.path.dirname(__file__), 'prompts', f'{name}.txt')
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()

# Background task for cleaning up old uploads
def cleanup_old_uploads(folder, timeout_seconds=3600):
    """Delete files older than timeout_seconds in the given folder."""
    while True:
        try:
            now = time.time()
            for filename in os.listdir(folder):
                file_path = os.path.join(folder, filename)
                if os.path.isfile(file_path):
                    if now - os.path.getmtime(file_path) > timeout_seconds:
                        try:
                            os.remove(file_path)
                            print(f"Cleaned up old upload: {file_path}")
                        except Exception as e:
                            print(f"Error deleting {file_path}: {e}")
        except Exception as e:
            print(f"Error in cleanup task: {e}")
        time.sleep(600) # Run every 10 minutes

# Start cleanup thread
cleanup_thread = threading.Thread(
    target=cleanup_old_uploads, 
    args=(UPLOAD_FOLDER, 3600), # 1 hour timeout
    daemon=True
)
cleanup_thread.start()

# Helper to get reference HTML from request data
def get_reference_html(data):
    """
    从请求数据中获取参考 HTML。支持：
    1. reference_html: 直接传递 HTML 字符串
    2. reference_html_path: 传递本地文件路径
    """
    ref_html = data.get('reference_html', '')
    ref_path = data.get('reference_html_path', '')
    
    if ref_path and os.path.exists(ref_path):
        try:
            with open(ref_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception as e:
            print(f"Error reading reference_html_path: {e}")
            
    return ref_html

# Helper to get template HTML based on template name and page type
def get_template_html(template_name, page_type):
    """
    根据模板名称和页面类型获取 Few-shot HTML。
    路径: few_shot/{template_name}/{page_type}*.html
    """
    if not template_name:
        return ""
    
    template_dir = os.path.join(os.path.dirname(__file__), 'few_shot', template_name)
    if not os.path.exists(template_dir):
        return ""
    
    ref_contents = []
    # 查找匹配 page_type 的所有 html 文件，例如 cover.html 或 content1.html, content2.html
    files = [f for f in os.listdir(template_dir) if f.startswith(page_type) and f.endswith('.html')]
    files.sort() # 确保顺序一致
    
    for file in files:
        try:
            with open(os.path.join(template_dir, file), 'r', encoding='utf-8') as f:
                ref_contents.append(f.read().strip())
        except Exception as e:
            print(f"Error reading template file {file}: {e}")
            
    if not ref_contents:
        return ""
    
    result = "\n--- 模板参考页面 ---\n"
    result += "\n\n".join(ref_contents)
    return result

# Helper to format image assets for the prompt
def format_image_assets(image_data):
    """
    将图片素材列表转换为带描述和尺寸的 Prompt 字符串。
    支持对象格式: {"url": "...", "description": "...", "width": ..., "height": ...}
    也兼容纯字符串 URL 格式。
    """
    if not image_data:
        return "无"
    
    formatted_list = []
    for img in image_data:
        if isinstance(img, dict):
            url = img.get('url', '')
            desc = img.get('description', '无描述')
            w = img.get('width', img.get('w', '未知'))
            h = img.get('height', img.get('h', '未知'))
            formatted_list.append(f"- URL: {url}\n  描述: {desc}\n  尺寸: {w}x{h}")
        else:
            formatted_list.append(f"- URL: {img}")
            
    return "\n".join(formatted_list)

# Load configuration
def load_config():
    path = os.path.join(os.path.dirname(__file__), 'config', 'config.json')
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

config = load_config()

# Initialize OpenAI-compatible client for Volcengine Ark
client = OpenAI(
    api_key=config.get("api_key"),
    base_url=config.get("base_url")
)

MODEL_ID = config.get("model")

def log_llm_input(messages, endpoint_name=""):
    print(f"\n{'='*20} LLM INPUT ({endpoint_name}) {'='*20}")
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        print(f"[{role.upper()}]:\n{content}\n")
    print(f"{'='*50}\n")

def detect_language(text):
    """简单检测语种：包含中文则返回 zh，否则返回 en"""
    if any('\u4e00' <= char <= '\u9fff' for char in str(text)):
        return "zh"
    return "en"

def get_lang_instruction(lang):
    if lang == "zh":
        return "请确保所有生成的文字内容（标题、正文、标签等）均为中文。"
    else:
        return "IMPORTANT: Ensure ALL generated text content (titles, body text, badges, etc.) is in English. DO NOT use Chinese."

@app.route('/')
def index():
    return render_template('index.html')

# Global dictionary to track running tasks
active_tasks = {}

@app.route('/stop_generation', methods=['POST'])
def stop_generation():
    topic = request.json.get('topic')
    if not topic:
        return jsonify({"error": "Topic is required"}), 400
    
    if topic in active_tasks:
        active_tasks[topic]['stop_event'].set()
        return jsonify({"message": "Stop signal sent"})
    return jsonify({"message": "Task not found or already completed"}), 404

@app.route('/stream_generate_ppt')
def stream_generate_ppt():
    topic = request.args.get('topic', '')
    template = request.args.get('template', 'company_report')
    language = request.args.get('language', 'zh')
    enable_search = request.args.get('enable_search', 'true') == 'true'
    pdf_paths = request.args.getlist('pdf_paths')

    if not topic:
        return jsonify({"error": "Topic is required"}), 400

    log_queue = queue.Queue()
    stop_event = asyncio.Event()
    active_tasks[topic] = {'stop_event': stop_event}

    def generate():
        # Run the generation in a separate thread to allow streaming logs
        result_container = {"data": None, "error": None}

        def run_task():
            try:
                # Need a new event loop for the thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                # Note: enable_search logic might need to be passed to run_ppt_generation 
                # but currently it's hardcoded to use search in ppt_graph.py.
                # We'll just pass pdf_paths for now.
                res = loop.run_until_complete(run_ppt_generation(
                    topic=topic,
                    template_name=template,
                    language=language,
                    log_queue=log_queue,
                    pdf_paths=pdf_paths,
                    enable_search=enable_search,
                    stop_event=stop_event
                ))
                result_container["data"] = res
            except Exception as e:
                result_container["error"] = str(e)
                log_queue.put(f"CRITICAL ERROR: {str(e)}")
            finally:
                log_queue.put("STOP_SIGNAL")

        thread = threading.Thread(target=run_task)
        thread.start()

        while True:
            try:
                message = log_queue.get(timeout=300) # 5 min timeout
                if message == "STOP_SIGNAL":
                    if topic in active_tasks:
                        del active_tasks[topic]
                    if result_container["error"]:
                        yield f"data: {json.dumps({'type': 'error', 'content': result_container['error']})}\n\n"
                    else:
                        # Sanitize result to send only necessary serializable data
                        res_data = result_container["data"]
                        if res_data is None: # Stopped
                             yield f"data: {json.dumps({'type': 'error', 'content': 'Generation stopped by user'})}\n\n"
                        else:
                            safe_result = {
                                "pptx_path": res_data.get("pptx_path", ""),
                                "pdf_path": res_data.get("pdf_path", ""),
                                "output_dir": res_data.get("output_dir", "")
                            }
                            yield f"data: {json.dumps({'type': 'complete', 'result': safe_result})}\n\n"
                    break
                else:
                    if isinstance(message, dict):
                        yield f"data: {json.dumps(message)}\n\n"
                    else:
                        yield f"data: {json.dumps({'type': 'log', 'content': str(message)})}\n\n"
            except queue.Empty:
                if topic in active_tasks:
                    del active_tasks[topic]
                yield f"data: {json.dumps({'type': 'error', 'content': 'Generation timed out'})}\n\n"
                break

    return Response(generate(), mimetype='text/event-stream')

@app.route('/download')
def download():
    file_path = request.args.get('path')
    if not file_path or not os.path.exists(file_path):
        return "File not found", 404
    return send_file(file_path, as_attachment=True)

@app.route('/download_zip')
def download_zip():
    dir_path = request.args.get('dir')
    if not dir_path or not os.path.exists(dir_path):
        return "Directory not found", 404
    
    zip_filename = f"{os.path.basename(dir_path)}_html_assets.zip"
    zip_path = os.path.join(os.path.dirname(dir_path), zip_filename)
    
    # Create zip file
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(dir_path):
            for file in files:
                if file.endswith('.html') or file.endswith('.png') or file.endswith('.jpg'):
                    file_full_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_full_path, dir_path)
                    zipf.write(file_full_path, arcname)
    
    return send_file(zip_path, as_attachment=True)

@app.route('/upload_pdf', methods=['POST'])
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file and file.filename.endswith('.pdf'):
        filename = secure_filename(file.filename)
        # Add timestamp to avoid collisions
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        return jsonify({
            "message": "File uploaded successfully",
            "pdf_path": os.path.abspath(file_path)
        })
    return jsonify({"error": "Invalid file type, only PDF allowed"}), 400

@app.route('/generate_cover', methods=['POST'])
def generate_cover():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    main_title = data.get('main_title', '')
    sub_title = data.get('sub_title', '')
    signature = data.get('signature', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    # 获取可选的外部参考 HTML
    external_ref_html = get_reference_html(data)
    # 获取模板参考 HTML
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
        
        # Clean up potential markdown code blocks if the model ignored instructions
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        
        return jsonify({"html": html_content.strip()})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/generate_toc', methods=['POST'])
def generate_toc():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    toc_structure = data.get('toc_structure', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    # 获取可选的外部参考 HTML
    external_ref_html = get_reference_html(data)
    # 获取模板参考 HTML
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

@app.route('/generate_chapter', methods=['POST'])
def generate_chapter():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    chapter_title = data.get('chapter_title', '')
    existing_chapter_html = data.get('existing_chapter_html', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    # 获取可选的外部参考 HTML
    external_ref_html = get_reference_html(data)
    # 获取模板参考 HTML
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

@app.route('/generate_content', methods=['POST'])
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
    
    # 获取可选的外部参考 HTML
    external_ref_html = get_reference_html(data)
    # 获取模板参考 HTML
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

@app.route('/generate_end', methods=['POST'])
def generate_end():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    title = data.get('title', 'THANK YOU')
    signature = data.get('signature', '')
    cover_html = data.get('cover_html', '')
    image_urls = data.get('image_urls', [])
    template = data.get('template', '')
    
    # 获取可选的外部参考 HTML
    external_ref_html = get_reference_html(data)
    # 获取模板参考 HTML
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

@app.route('/generate_outline', methods=['POST'])
def generate_outline():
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

    # 如果提供了 PDF，提取内容
    pdf_context = ""
    if pdf_paths:
        from utils.pdf_utils import extract_text_from_pdfs
        pdf_context = f"\n--- 上传的 PDF 文件参考内容 (优先参考) ---\n{extract_text_from_pdfs(pdf_paths)[:5000]}\n"

    # 如果启用了搜索，先进行联网搜索
    search_context = ""
    if enable_search:
        try:
            with DDGS() as ddgs:
                # 搜索最新的 5 条信息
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
        # Clean up potential markdown code blocks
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



def html_to_image_base64(html_content):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={'width': 1280, 'height': 720})
        try:
            # Use domcontentloaded to be faster, and increase timeout to 60s
            page.set_content(html_content, wait_until='domcontentloaded', timeout=60000)
            # Wait a bit more for images to potentially render
            page.wait_for_timeout(2000)
        except Exception as e:
            print(f"Warning during set_content: {e}")
            # Continue anyway, might have enough for a screenshot
        
        screenshot = page.screenshot(type='png')
        browser.close()
        return base64.b64encode(screenshot).decode('utf-8')

@app.route('/optimize_layout', methods=['POST'])
def optimize_layout():
    data = request.json
    if not data or 'html' not in data:
        return jsonify({"error": "Missing html content"}), 400

    html_code = data['html']
    
    try:
        # 1. HTML to Image
        image_base64 = html_to_image_base64(html_code)
        
        # 2. Vision Model Call
        response = client.chat.completions.create(
            model=MODEL_ID, # 使用您提供的端点 ID (确保该端点支持视觉功能)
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

@app.route('/generate_full_ppt_stream', methods=['POST'])
def generate_full_ppt_stream():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    topic = data.get('topic', '')
    # Check both 'template' and 'template_name' to be flexible
    template = data.get('template', data.get('template_name', ''))
    pdf_paths = data.get('pdf_paths', []) # List of local PDF file paths

    if not topic:
        return jsonify({"error": "Topic is required"}), 400

    log_queue = queue.Queue()

    def run_generation():
        try:
            # Create a new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(run_ppt_generation(topic, template, log_queue=log_queue, pdf_paths=pdf_paths))
            
            # Put the final result as a special JSON message
            final_result = {
                "type": "final_result",
                "output_dir": result.get('output_dir'),
                "pdf_path": result.get('pdf_path'),
                "pptx_path": result.get('pptx_path'),
                "outline": result.get('outline'),
                "slides_count": len(result.get('pages', []))
            }
            log_queue.put(f"RESULT_JSON:{json.dumps(final_result, ensure_ascii=False)}")
        except Exception as e:
            log_queue.put(f"ERROR:{str(e)}")
        finally:
            log_queue.put(None) # Sentinel to stop the generator

    thread = threading.Thread(target=run_generation)
    thread.start()

    def generate():
        while True:
            message = log_queue.get()
            if message is None:
                break
            yield message + "\n"

    return Response(generate(), mimetype='text/plain')

@app.route('/search', methods=['POST'])
def search():
    data = request.json
    if not data:
        return jsonify({"error": "Missing input data"}), 400

    query = data.get('query', '')
    max_results = data.get('max_results', 10)
    search_type = data.get('type', 'text') # text, news, images

    if not query:
        return jsonify({"error": "Query is required"}), 400

    try:
        results = []
        with DDGS() as ddgs:
            if search_type == 'news':
                # Use safe_ddgs_text as it already includes news fallback, but here we want specific news
                # Let's create a safe_ddgs_news if needed, or just use safe_ddgs_text for now
                # Actually, I'll just use the underlying logic with retries
                from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception
                
                def is_ratelimit_error(exception):
                    return "Ratelimit" in str(exception) or "202" in str(exception)

                @retry(
                    stop=stop_after_attempt(5),
                    wait=wait_exponential(multiplier=1, min=2, max=10),
                    retry=retry_if_exception(is_ratelimit_error)
                )
                def get_news():
                    for region in ['cn-zh', 'wt-wt', 'us-en']:
                        try:
                            res = list(ddgs.news(query, region=region, safesearch='moderate', max_results=max_results))
                            if res: return res
                        except Exception as e:
                            if is_ratelimit_error(e): raise e
                            continue
                    return []

                @retry(
                    stop=stop_after_attempt(5),
                    wait=wait_exponential(multiplier=1, min=2, max=10),
                    retry=retry_if_exception(is_ratelimit_error)
                )
                def get_images():
                    for region in ['wt-wt', 'cn-zh']:
                        try:
                            res = list(ddgs.images(query, region=region, safesearch='moderate', max_results=max_results))
                            if res: return res
                        except Exception as e:
                            if is_ratelimit_error(e): raise e
                            continue
                    return []

                @retry(
                    stop=stop_after_attempt(5),
                    wait=wait_exponential(multiplier=1, min=2, max=10),
                    retry=retry_if_exception(is_ratelimit_error)
                )
                def get_text():
                    for region in ['cn-zh', 'wt-wt', 'us-en']:
                        try:
                            res = list(ddgs.text(query, region=region, safesearch='moderate', max_results=max_results))
                            if res: return res
                        except Exception as e:
                            if is_ratelimit_error(e): raise e
                            continue
                    return []

                if search_type == 'news':
                    ddgs_results = get_news()
                    for r in ddgs_results:
                        results.append({
                            "title": r.get('title'),
                            "url": r.get('url'),
                            "content": r.get('body'),
                            "source": r.get('source'),
                            "date": r.get('date')
                        })
                elif search_type == 'images':
                    ddgs_results = get_images()
                    for r in ddgs_results:
                        results.append({
                            "title": r.get('title'),
                            "url": r.get('image'),
                            "thumbnail": r.get('thumbnail'),
                            "source": r.get('source')
                        })
                else:
                    ddgs_results = get_text()
                    for r in ddgs_results:
                        results.append({
                            "title": r.get('title'),
                            "url": r.get('href'),
                            "content": r.get('body')
                        })
        
        # 如果 text 搜索结果为空，尝试使用 news 搜索作为 fallback
        if not results and search_type == 'text':
            with DDGS() as ddgs:
                ddgs_results = get_news()
                for r in ddgs_results:
                    results.append({
                        "title": r.get('title'),
                        "url": r.get('url'),
                        "content": r.get('body')
                    })
        
        return jsonify({"results": results})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # You can change the port as needed
    app.run(host='0.0.0.0', port=5001, debug=False)
