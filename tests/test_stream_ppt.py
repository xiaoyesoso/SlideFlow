import requests
import json
import sys

def test_full_ppt_stream():
    url = "http://localhost:5001/generate_full_ppt_stream"
    
    # Use a clear topic to test search and generation
    payload = {
        "topic": "2026年中国股市展望",
        "template": "/Users/souljoy/Documents/trae_projects/html2ppt/few_shot/company"
    }
    
    print(f"Sending streaming request to {url}")
    print(f"Topic: {payload['topic']}")
    print("-" * 50)
    
    try:
        # stream=True allows reading the response line by line
        response = requests.post(url, json=payload, stream=True, timeout=600)
        
        if response.status_code != 200:
            print(f"Error: {response.status_code}")
            print(response.text)
            return

        for line in response.iter_lines():
            if line:
                decoded_line = line.decode('utf-8')
                if decoded_line.startswith("RESULT_JSON:"):
                    print("\n" + "="*20 + " FINAL RESULT " + "="*20)
                    result_data = json.loads(decoded_line[12:])
                    print(json.dumps(result_data, indent=2, ensure_ascii=False))
                elif decoded_line.startswith("ERROR:"):
                    print(f"\n!!! {decoded_line}")
                else:
                    # Normal log line
                    print(decoded_line)
                    sys.stdout.flush()
            
    except Exception as e:
        print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    test_full_ppt_stream()
