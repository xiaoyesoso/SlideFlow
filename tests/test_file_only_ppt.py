import os
import asyncio
import sys
import queue
from core.ppt_graph import run_ppt_generation

async def test_file_only_ppt():
    # 1. 准备测试参数
    topic = "Manus 收购案分析"
    template_name = "company_report"
    language = "zh"
    enable_search = False  # 关闭互联网搜索
    
    # 使用项目中的现有测试 PDF
    pdf_path = os.path.abspath("tests/199｜Manus收购案，为何让AI产业界轰动 - 得到APP.pdf")
    
    if not os.path.exists(pdf_path):
        print(f"错误: 找不到测试 PDF 文件: {pdf_path}")
        return

    print(f"--- 开始测试生成 PPT ---")
    print(f"主题: {topic}")
    print(f"使用文件: {os.path.basename(pdf_path)}")
    print(f"互联网搜索: {'开启' if enable_search else '关闭'}")
    print(f"------------------------\n")

    # 2. 创建日志队列以观察进度
    log_queue = queue.Queue()

    # 3. 启动后台线程打印日志
    def log_reader():
        while True:
            try:
                msg = log_queue.get(timeout=10)
                if msg is None: break
                if isinstance(msg, dict):
                    # 过滤掉一些过于冗长的预览日志，只看进度
                    if msg.get('type') not in ['html_preview', 'hd_image']:
                        print(f"[LOG] {msg}")
                else:
                    # 只打印核心节点的日志，避免刷屏
                    if any(x in str(msg) for x in ["Node", "STARTING", "COMPLETED", "Generating", "Searching", "Indexing"]):
                        print(f"[LOG] {msg}")
            except queue.Empty:
                break

    import threading
    threading.Thread(target=log_reader, daemon=True).start()

    # 4. 运行生成流程
    try:
        result = await run_ppt_generation(
            topic=topic,
            template_name=template_name,
            language=language,
            log_queue=log_queue,
            pdf_paths=[pdf_path],
            enable_search=enable_search
        )

        print("\n" + "="*50)
        if result and not result.get('error'):
            print("PPT 生成成功！")
            print(f"PDF 路径: {result.get('pdf_path')}")
            print(f"PPTX 路径: {result.get('pptx_path')}")
            print(f"总页数: {len(result.get('pages', []))}")
            
            # 简单验证内容是否来自文件
            pages = result.get('pages', [])
            has_content = any(p.get('type') == 'content' for p in pages)
            if has_content:
                print("内容验证: 已生成正文页。")
            else:
                print("内容验证: 未生成正文页，请检查逻辑。")
        else:
            print(f"PPT 生成失败: {result.get('error') if result else '未知错误'}")
        print("="*50)

    except Exception as e:
        print(f"测试运行出错: {e}")
    finally:
        log_queue.put(None)

if __name__ == "__main__":
    # 确保当前路径在 sys.path 中
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.append(current_dir)
        
    asyncio.run(test_file_only_ppt())
