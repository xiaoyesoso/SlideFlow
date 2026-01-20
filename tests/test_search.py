import requests
import json

def test_search():
    url = "http://127.0.0.1:5001/search"
    payload = {
        "query": "latest technology trends 2026",
        "max_results": 5,
        "type": "news"
    }
    
    print(f"正在调用搜索接口，查询: {payload['query']}...")
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        results = response.json()
        
        print("搜索结果:")
        for i, res in enumerate(results.get('results', []), 1):
            print(f"{i}. {res.get('title')}")
            print(f"   URL: {res.get('url')}")
            print(f"   内容: {res.get('content', '')[:100]}...")
            if res.get('source'):
                print(f"   来源: {res.get('source')}")
            print("-" * 20)
            
    except Exception as e:
        print(f"调用失败: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"错误详情: {e.response.text}")

if __name__ == "__main__":
    test_search()
