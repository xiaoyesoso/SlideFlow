import asyncio
import os
import sys
import json
import queue

# Add project root to sys.path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from core.ppt_graph import run_ppt_generation

async def test_full_flow():
    topic = "测试生成PPT"
    template = "company_report"
    language = "zh"
    
    # Mock log queue
    log_q = queue.Queue()
    
    print(f"Starting generation for topic: {topic}")
    
    # Run generation
    try:
        print("Invoking run_ppt_generation...")
        final_state = await run_ppt_generation(
            topic=topic,
            template_name=template,
            language=language,
            log_queue=log_q,
            enable_search=True,
            task_id="test_task_1"
        )
        print(f"run_ppt_generation returned. Type: {type(final_state)}")
        
        print("\n--- Final State Inspection ---")
        if hasattr(final_state, 'keys'):
            print(f"Keys: {list(final_state.keys())}")
        print(f"Topic: {final_state.get('topic')}")
        print(f"Error: {final_state.get('error')}")
        print(f"PPTX Path: {final_state.get('pptx_path')}")
        print(f"PDF Path: {final_state.get('pdf_path')}")
    except Exception as e:
        print(f"ERROR during test execution: {e}")
        import traceback
        traceback.print_exc()

    print("\n--- Summary of Logs ---")
    log_count = 0
    while not log_q.empty():
        log_q.get()
        log_count += 1
    print(f"Total log events: {log_count}")

if __name__ == "__main__":
    asyncio.run(test_full_flow())
