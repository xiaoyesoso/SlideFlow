import asyncio
import os
import sys

# Add the project root to sys.path to import from parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ppt_graph import run_ppt_generation

async def generate_manus_ppt():
    topic = "Manus收购案深度分析：AI产业界的轰动与未来启示"
    template = "company_report"
    # PDF is in the same directory as this script now or relative to it
    pdf_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "199｜Manus收购案，为何让AI产业界轰动 - 得到APP.pdf")
    
    if not os.path.exists(pdf_path):
        print(f"错误: 找不到 PDF 文件: {pdf_path}")
        return

    print(f"正在基于 PDF 文件生成 PPT: {pdf_path}")
    print(f"主题: {topic}")
    
    try:
        # 运行完整的 PPT 生成流程
        result = await run_ppt_generation(
            topic=topic,
            template_name=template,
            pdf_paths=[pdf_path]
        )
        
        if result.get("error"):
            print(f"\n生成过程中出现错误: {result['error']}")
        else:
            print(f"\n✅ PPT 生成成功！")
            print(f"PDF 路径: {result.get('pdf_path')}")
            print(f"PPTX 路径: {result.get('pptx_path')}")
            print(f"输出目录: {result.get('output_dir')}")

    except Exception as e:
        print(f"\n执行过程中发生异常: {e}")

if __name__ == "__main__":
    asyncio.run(generate_manus_ppt())
