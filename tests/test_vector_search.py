import asyncio
import os
import sys
from core.utils.vector_utils import VectorSearchManager

async def test_search():
    print("正在初始化 VectorSearchManager...")
    # 使用测试数据库文件，避免污染正式数据
    test_db = "test_milvus.db"
    if os.path.exists(test_db):
        os.remove(test_db)
        
    manager = VectorSearchManager(db_path=test_db)
    
    # 1. 准备测试数据
    test_contents = [
        {
            "filename": "ai_ppt_intro.pdf",
            "text": "SlideFlow 是一款基于人工智能的 PPT 自动生成工具。它利用大语言模型和向量检索技术，能够根据用户输入的文档或主题，自动生成结构完整、设计美观的幻灯片。该工具支持 PDF 解析、多语言翻译和实时预览功能。"
        },
        {
            "filename": "milvus_guide.pdf",
            "text": "Milvus 是一款开源的向量数据库，专门用于存储、索引和管理海量的维度向量。Milvus Lite 是其轻量级版本，可以直接在本地 Python 环境中运行，无需复杂的 Docker 或 Kubernetes 部署，非常适合小型项目和原型开发。"
        },
        {
            "filename": "openai_embedding.pdf",
            "text": "OpenAI 的 Embedding 模型可以将文本转换为高维向量，捕捉文本的语义信息。通过统一的 OpenAI SDK，开发者可以轻松调用远程 API 获取文本嵌入，并将其用于相似度搜索、聚类 and 推荐系统等场景。"
        }
    ]
    
    print("\n正在添加测试内容到向量数据库...")
    for item in test_contents:
        print(f"正在索引: {item['filename']}")
        await manager.add_pdf_content(item['text'], item['filename'])
    
    # 2. 进行搜索测试
    queries = [
        "什么是 SlideFlow？",
        "Milvus Lite 有什么特点？",
        "如何获取文本的语义向量？"
    ]
    
    print("\n" + "="*50)
    print("开始搜索测试")
    print("="*50)
    
    for query in queries:
        print(f"\n查询: '{query}'")
        results = await manager.search(query, top_k=2)
        
        if not results:
            print("未找到匹配结果。")
            continue
            
        for i, res in enumerate(results):
            print(f"结果 {i+1} (评分: {res['score']:.4f}):")
            print(f"  来源文件: {res['metadata']['filename']}")
            print(f"  内容片段: {res['text'][:150]}...")
            print("-" * 30)

if __name__ == "__main__":
    # 确保当前路径在 sys.path 中，以便导入 utils
    ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if ROOT_DIR not in sys.path:
        sys.path.append(ROOT_DIR)
        
    try:
        asyncio.run(test_search())
    except Exception as e:
        import traceback
        print(f"\n测试过程中出现错误: {e}")
        traceback.print_exc()
