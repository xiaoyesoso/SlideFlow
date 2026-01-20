import requests
import json

def test_generate_chapter():
    url = "http://127.0.0.1:5001/generate_chapter"
    
    # Test 1: Generate first chapter page
    payload1 = {
        "chapter_title": "第一章：人工智能的发展历程",
        "image_urls": ["https://images.unsplash.com/photo-1677442136019-21780ecad995"]
    }
    
    print("Testing Test 1: Generate first chapter page...")
    response1 = requests.post(url, json=payload1)
    if response1.status_code == 200:
        html1 = response1.json()['html']
        with open("test_chapter_1.html", "w") as f:
            f.write(html1)
        print("Success: test_chapter_1.html created.")
        
        # Test 2: Generate second chapter page with style consistency
        payload2 = {
            "chapter_title": "第二章：深度学习的核心算法",
            "existing_chapter_html": html1,
            "image_urls": ["https://images.unsplash.com/photo-1509228468518-180dd4864904"]
        }
        
        print("\nTesting Test 2: Generate second chapter page with style consistency...")
        response2 = requests.post(url, json=payload2)
        if response2.status_code == 200:
            html2 = response2.json()['html']
            with open("test_chapter_2.html", "w") as f:
                f.write(html2)
            print("Success: test_chapter_2.html created.")
        else:
            print(f"Error in Test 2: {response2.status_code} - {response2.text}")
    else:
        print(f"Error in Test 1: {response1.status_code} - {response1.text}")

if __name__ == "__main__":
    test_generate_chapter()
