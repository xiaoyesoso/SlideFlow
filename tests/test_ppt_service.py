import requests
import json

def test_generate_cover():
    url = "http://localhost:5001/generate_cover"
    
    payload = {
        "main_title": "人工智能在医疗领域的应用与前景",
        "sub_title": "深度学习、影像识别与精准医疗的革命性变革",
        "signature": "智慧医疗研究院 - 张博士",
        "image_urls": [
            "https://images.unsplash.com/photo-1576091160550-2173dba999ef?ixlib=rb-1.2.1&auto=format&fit=crop&w=1350&q=80"
        ]
    }
    
    headers = {
        "Content-Type": "application/json"
    }
    
    print("Sending request to PPT Generator Service...")
    try:
        response = requests.post(url, data=json.dumps(payload), headers=headers)
        if response.status_code == 200:
            result = response.json()
            html_content = result.get("html", "")
            
            # Save the result to a file to check it
            with open("test_cover.html", "w", encoding="utf-8") as f:
                f.write(html_content)
            
            print("Successfully generated! Result saved to 'test_cover.html'")
            print("-" * 30)
            print("HTML Preview (first 200 chars):")
            print(html_content[:200] + "...")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)
    except Exception as e:
        print(f"Connection failed: {e}")
        print("Make sure the service is running on http://localhost:5001")

if __name__ == "__main__":
    test_generate_cover()
