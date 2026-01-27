import os
import json
import logging
from typing import List, Dict, Any, TypedDict, Annotated
import operator
from openai import AsyncOpenAI

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Setup logging
logger = logging.getLogger("ppt_graph")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)

# Global stop event dictionary to track running tasks
_stop_events = {}

# Load config
def load_config():
    path = os.path.join(ROOT_DIR, 'config', 'config.json')
    if not os.path.exists(path):
        return {}
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

config = load_config()
client = AsyncOpenAI(
    api_key=config.get("api_key"),
    base_url=config.get("base_url")
)
MODEL_ID = config.get("model")

class PPTState(TypedDict):
    topic: str
    template_name: str
    language: str
    outline: Dict[str, Any]
    pages: Annotated[List[Dict[str, Any]], operator.add]
    pdf_path: str
    pptx_path: str
    output_dir: str
    html_dir: str
    error: str
    log_queue: Any
    pdf_content: str
    pdf_paths: List[str]
    vector_manager: Any
    enable_search: bool
    task_id: str
    page_queue: Any

def stream_log(state: Dict[str, Any], message: Any):
    if isinstance(message, str):
        logger.info(message)
    log_queue = state.get('log_queue')
    if log_queue:
        try:
            log_queue.put(message)
        except Exception:
            pass

def log_prompt(state: Dict[str, Any], prompt: str, node_name: str = ""):
    header = f"\n{'='*20} PROMPT FOR {node_name} {'='*20}"
    logger.info(header)
    logger.info(prompt)
    footer = f"{'='*50}\n"
    logger.info(footer)

def log_llm_input(messages: List[Dict[str, str]], node_name: str = "", state: Dict[str, Any] = None):
    if state:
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

def load_prompt(name):
    path = os.path.join(ROOT_DIR, 'assets', 'prompts', f'{name}.txt')
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read().strip()

def extract_json(s):
    if not s: return {}
    import re
    s = re.sub(r'```json\s*', '', s)
    s = re.sub(r'```\s*', '', s).strip()
    
    try:
        return json.loads(s, strict=False)
    except:
        pass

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
        match = re.search(r'(\{.*\}|\[.*\])', s, re.DOTALL)
        if match:
            try: 
                content = match.group(1).replace('“', '"').replace('”', '"')
                return json.loads(content, strict=False)
            except: pass
        return {}
    
    if len(objs) == 1: return objs[0]
    
    if all(isinstance(o, dict) for o in objs):
        merged = {}
        for obj in objs:
            if 'chapters' in obj and 'chapters' in merged:
                if isinstance(obj['chapters'], list) and isinstance(merged['chapters'], list):
                    merged['chapters'].extend(obj['chapters'])
                for k, v in obj.items():
                    if k != 'chapters': merged[k] = v
            else:
                merged.update(obj)
        return merged
    
    combined_list = []
    for o in objs:
        if isinstance(o, list):
            combined_list.extend(o)
    
    if combined_list:
        return combined_list
            
    return objs[0] if objs else {}

def get_template_html(template_name, page_type, state: Dict[str, Any] = None):
    if not template_name:
        return ""
    
    def log(msg):
        if state:
            stream_log(state, msg)
        else:
            logger.info(msg)

    if os.path.isabs(template_name):
        template_dir = template_name
    else:
        template_dir = os.path.join(ROOT_DIR, 'assets', 'templates', template_name)
    
    if not os.path.exists(template_dir):
        log(f"Warning: Template directory not found: {template_dir}")
        return ""
    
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
