import os
import json

def load_prompt(name):
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    path = os.path.join(root_dir, 'assets', 'prompts', f'{name}.txt')
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()

def get_reference_html(data):
    """从请求数据中获取参考 HTML。支持：1. reference_html: 直接传递 HTML 字符串 2. reference_html_path: 传递本地文件路径"""
    ref_html = data.get('reference_html', '')
    ref_path = data.get('reference_html_path', '')
    
    if ref_path and os.path.exists(ref_path):
        try:
            with open(ref_path, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except Exception as e:
            print(f"Error reading reference_html_path: {e}")
            
    return ref_html

def get_template_html(template_name, page_type):
    """根据模板名称和页面类型获取 Few-shot HTML。"""
    if not template_name:
        return ""
    
    root_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    template_dir = os.path.join(root_dir, 'assets', 'templates', template_name)
    if not os.path.exists(template_dir):
        return ""
    
    ref_contents = []
    files = [f for f in os.listdir(template_dir) if f.startswith(page_type) and f.endswith('.html')]
    files.sort()
    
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

def format_image_assets(image_data):
    """将图片素材列表转换为 Prompt 字符串。"""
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

def log_llm_input(messages, endpoint_name=""):
    print(f"\n{'='*20} LLM INPUT ({endpoint_name}) {'='*20}")
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        print(f"[{role.upper()}]:\n{content}\n")
    print(f"{'='*50}\n")
