import requests
import json
import os

def test_full_ppt_with_absolute_path():
    url = "http://localhost:5001/generate_full_ppt"
    
    # Use the absolute path as requested by the user
    template_path = "/Users/souljoy/Documents/trae_projects/html2ppt/few_shot/english"
    
    payload = {
        "topic": "Python programming for beginners",
        "template": template_path
    }
    
    print(f"Sending request to {url} with topic: {payload['topic']}")
    print(f"Using template path: {template_path}")
    
    try:
        response = requests.post(url, json=payload, timeout=300)
        print(f"Status Code: {response.status_code}")
        
        result = response.json()
        if response.status_code == 200:
            print("Success!")
            print(f"PDF Path: {result.get('pdf_path')}")
            print(f"Slides Count: {result.get('slides_count')}")
            # print("Outline summary:")
            # print(json.dumps(result.get('outline'), indent=2, ensure_ascii=False))
        else:
            print("Error:")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_full_ppt_with_absolute_path()
