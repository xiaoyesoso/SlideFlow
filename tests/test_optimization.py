import requests
import json
import os

BASE_URL = "http://127.0.0.1:5001"
INPUT_HTML_FILE = "/Users/souljoy/Documents/trae_projects/html2ppt/test_output.html"
OUTPUT_HTML_FILE = "/Users/souljoy/Documents/trae_projects/html2ppt/test_optimized.html"

def test_optimize_layout():
    if not os.path.exists(INPUT_HTML_FILE):
        print(f"Error: {INPUT_HTML_FILE} not found.")
        return

    with open(INPUT_HTML_FILE, "r", encoding="utf-8") as f:
        html_content = f.read()

    print("Sending optimization request...")
    try:
        r = requests.post(f"{BASE_URL}/optimize_layout", json={
            "html": html_content
        }, timeout=60) # Vision model might take longer
        
        if r.status_code == 200:
            optimized_html = r.json().get("html")
            if optimized_html:
                with open(OUTPUT_HTML_FILE, "w", encoding="utf-8") as f:
                    f.write(optimized_html)
                print(f"Success! Optimized HTML saved to {OUTPUT_HTML_FILE}")
            else:
                print("Error: No HTML returned in response.")
        else:
            print(f"Error: Status code {r.status_code}")
            print(r.text)
            
    except Exception as e:
        print(f"Exception: {str(e)}")

if __name__ == "__main__":
    test_optimize_layout()
