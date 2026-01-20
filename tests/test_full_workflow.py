import requests
import json
import os

def test_full_workflow():
    url = "http://127.0.0.1:5001/generate_full_ppt"
    payload = {
        "topic": "DeepSeek R1 核心技术原理解析",
        "template": "template1"
    }
    
    print(f"正在发起完整 PPT 生成请求，主题: {payload['topic']}...")
    try:
        # 设置较长的超时时间，因为完整流程包含多次 AI 调用和 PDF 合成
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
        
        result = response.json()
        print("\n生成成功！")
        print(f"PDF 路径: {result.get('pdf_path')}")
        print(f"幻灯片数量: {result.get('slides_count')}")
        print("\n生成的大纲:")
        print(json.dumps(result.get('outline'), indent=2, ensure_ascii=False))
        
        if result.get('pdf_path') and os.path.exists(result.get('pdf_path')):
            print(f"\n文件已确认存在于: {result.get('pdf_path')}")
        else:
            print("\n警告: 返回了路径但文件似乎不存在或路径不可访问。")
            
    except Exception as e:
        print(f"\n请求失败: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"错误详情: {e.response.text}")

if __name__ == "__main__":
    test_full_workflow()
