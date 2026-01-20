import requests
import json

def test_generate_end():
    # 1. First generate a cover to use as reference
    cover_url = "http://127.0.0.1:5001/generate_cover"
    cover_payload = {
        "main_title": "AI 赋能未来：2026 技术展望",
        "sub_title": "探索人工智能在各行各业的深度应用",
        "signature": "主讲人：Souljoy",
        "image_urls": ["https://images.unsplash.com/photo-1451187580459-43490279c0fa"]
    }
    
    print("Generating cover for reference...")
    cover_response = requests.post(cover_url, json=cover_payload)
    if cover_response.status_code != 200:
        print("Failed to generate cover")
        return
    
    cover_html = cover_response.json()['html']
    with open("test_cover_for_end.html", "w") as f:
        f.write(cover_html)

    # 2. Now generate the end page using the cover as style reference
    end_url = "http://127.0.0.1:5001/generate_end"
    end_payload = {
        "title": "感谢聆听，欢迎提问",
        "signature": "联系邮箱：souljoy@example.com",
        "cover_html": cover_html,
        "image_urls": ["https://images.unsplash.com/photo-1451187580459-43490279c0fa"]
    }
    
    print("\nGenerating end page with cover style reference...")
    end_response = requests.post(end_url, json=end_payload)
    if end_response.status_code == 200:
        end_html = end_response.json()['html']
        with open("test_end.html", "w") as f:
            f.write(end_html)
        print("Success: test_end.html created.")
    else:
        print(f"Error: {end_response.status_code} - {end_response.text}")

if __name__ == "__main__":
    test_generate_end()
