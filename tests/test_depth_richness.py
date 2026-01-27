import asyncio
import os
import sys
import json
import logging
import traceback
from typing import List, Dict, Any, Optional

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.state import client, MODEL_ID, load_prompt
from mcp_server import (
    list_available_templates,
    get_template_reference,
    get_generation_guidelines,
    initialize_task_workspace,
    search_images,
    save_html_to_workspace,
    list_workspace_files,
    synthesize_final_documents,
    search_web
)

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger("DepthTest")

# Define available tools
TOOLS = [
    list_available_templates,
    get_template_reference,
    get_generation_guidelines,
    initialize_task_workspace,
    search_images,
    save_html_to_workspace,
    list_workspace_files,
    synthesize_final_documents,
    search_web
]

# Convert MCP tools to OpenAI tool definitions
def get_tool_definitions():
    definitions = []
    for tool in TOOLS:
        func = tool.fn if hasattr(tool, 'fn') else tool
        name = func.__name__
        doc = func.__doc__
        
        params = {"type": "object", "properties": {}, "required": []}
        
        if name == "search_web":
            params["properties"] = {"query": {"type": "string"}, "count": {"type": "integer"}}
            params["required"] = ["query"]
        elif name == "list_available_templates":
            pass
        elif name == "get_template_reference":
            params["properties"] = {"template_name": {"type": "string"}, "page_type": {"type": "string"}}
            params["required"] = ["template_name", "page_type"]
        elif name == "get_generation_guidelines":
            params["properties"] = {"page_type": {"type": "string"}}
            params["required"] = ["page_type"]
        elif name == "initialize_task_workspace":
            params["properties"] = {"task_id": {"type": "string"}}
            params["required"] = ["task_id"]
        elif name == "search_images":
            params["properties"] = {"query": {"type": "string"}, "count": {"type": "integer"}}
            params["required"] = ["query"]
        elif name == "save_html_to_workspace":
            params["properties"] = {"html_content": {"type": "string"}, "file_name": {"type": "string"}, "task_id": {"type": "string"}}
            params["required"] = ["html_content", "file_name", "task_id"]
        elif name == "list_workspace_files":
            params["properties"] = {"task_id": {"type": "string"}}
            params["required"] = ["task_id"]
        elif name == "synthesize_final_documents":
            params["properties"] = {"task_id": {"type": "string"}}
            params["required"] = ["task_id"]
            
        definitions.append({
            "type": "function",
            "function": {
                "name": name,
                "description": doc,
                "parameters": params
            }
        })
    return definitions

async def execute_tool(tool_call, tools_map):
    name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)
    print(f"\n[Tool Execution] {name} with args: {args}")
    
    try:
        tool_obj = tools_map[name]
        func_to_call = tool_obj.fn if hasattr(tool_obj, 'fn') else tool_obj
        if asyncio.iscoroutinefunction(func_to_call):
            result = await func_to_call(**args)
        else:
            result = func_to_call(**args)
            if asyncio.iscoroutine(result):
                result = await result
        
        result_str = str(result)
        if len(result_str) > 500:
            print(f"[Tool Result] {result_str[:200]}... (truncated)")
        else:
            print(f"[Tool Result] {result_str}")
        return result_str
    except Exception as e:
        return f"Error executing {name}: {str(e)}"

async def run_depth_test():
    task_id = "agent_depth_test_v1"
    topic = "量子计算的商业化道路"
    
    tools_map = {t.fn.__name__ if hasattr(t, 'fn') else t.__name__: t for t in TOOLS}
    tool_definitions = get_tool_definitions()
    
    system_prompt = """你是一个专业的 PPT 编排专家 (PPT Orchestrator)。
你的核心目标是制作结构完整、内容深度丰富的 PPT。

强制性结构要求：
1. 必须包含：封面 -> 目录 -> [章节页 -> 内容页1 -> 内容页2 -> ...] -> 封底。
2. 每个章节 (Chapter) 必须先有一个独立的“章节页”。
3. 每个章节下至少要生成 2-3 页详细的内容页，确保内容的深度和专业性。

操作流程：
1. 初始化工作区。
2. 研究并生成大纲。
3. 扩展内容：为大纲中的每个章节生成深度内容。
4. 视觉执行：选择模板，为每一页（包括章节页和多页内容页）生成 HTML 并保存。
5. 合成交付：合成后提供 Markdown 下载链接。

当前任务：制作关于“量子计算的商业化道路”的 PPT。要求至少包含 2 个章节，每个章节 2 页内容。
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"请开始制作任务 ID 为 {task_id} 的 PPT。"}
    ]
    
    step_count = 0
    while step_count < 40: # Higher limit for more content
        step_count += 1
        print(f"\n--- Step {step_count} ---")
        response = await client.chat.completions.create(
            model=MODEL_ID,
            messages=messages,
            tools=tool_definitions,
            tool_choice="auto"
        )
        message = response.choices[0].message
        if message.content:
            print(f"[Agent]: {message.content}")
            messages.append({"role": "assistant", "content": message.content})
            if "file://" in message.content and "pdf" in message.content:
                print("\n✅ Depth Test Complete!")
                break
        if message.tool_calls:
            messages.append(message)
            for tool_call in message.tool_calls:
                result = await execute_tool(tool_call, tools_map)
                messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": str(result)})

if __name__ == "__main__":
    asyncio.run(run_depth_test())
