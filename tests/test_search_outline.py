import requests
import json

def test_search_outline():
    url = "http://127.0.0.1:5001/generate_outline"
    payload = {
        "query": "2026年全球半导体行业展望",
        "enable_search": True  # 启用联网搜索
    }
    
    print(f"正在生成联网搜索增强的大纲，查询: {payload['query']}...")
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        outline = response.json()
        
        print("\n生成的大纲 JSON:")
        print(json.dumps(outline, indent=2, ensure_ascii=False))
            
    except Exception as e:
        print(f"调用失败: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"错误详情: {e.response.text}")

if __name__ == "__main__":
    test_search_outline()
