import requests
import json
import os

def test_generate_stock_ppt():
    url = "http://localhost:5001/generate_full_ppt_stream"
    
    topic = "2026年中国股市展望"
    template_path = "/Users/souljoy/Documents/trae_projects/html2ppt/few_shot/company"
    
    payload = {
        "topic": topic,
        "template_name": template_path
    }
    
    print(f"Sending request to {url} with topic: {topic}")
    print(f"Using template path: {template_path}")
    print("-" * 50)
    
    try:
        # Use stream=True to handle streaming response
        response = requests.post(url, json=payload, timeout=600, stream=True)
        
        if response.status_code == 200:
            final_result = None
            for line in response.iter_lines():
                if line:
                    decoded_line = line.decode('utf-8')
                    if decoded_line.startswith("RESULT_JSON:"):
                        json_str = decoded_line.replace("RESULT_JSON:", "")
                        final_result = json.loads(json_str)
                    elif decoded_line.startswith("ERROR:"):
                        print(f"\n[SERVER ERROR] {decoded_line.replace('ERROR:', '')}")
                    else:
                        print(decoded_line)
            
            if final_result:
                print("-" * 50)
                print("Success!")
                print(f"PDF Path: {final_result.get('pdf_path')}")
                print(f"Slides Count: {final_result.get('slides_count')}")
        else:
            print(f"Error: {response.status_code}")
            try:
                print(json.dumps(response.json(), indent=2, ensure_ascii=False))
            except:
                print(response.text)
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_generate_stock_ppt()
