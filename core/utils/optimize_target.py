import requests
import os

BASE_URL = "http://127.0.0.1:5001"
FILE_PATH = "/Users/souljoy/Documents/trae_projects/html2ppt/new_html/08_content_2_2.html"
OPTIMIZED_FILE_PATH = "/Users/souljoy/Documents/trae_projects/html2ppt/new_html/08_content_2_2_optimized.html"

def optimize_file():
    if not os.path.exists(FILE_PATH):
        print(f"Error: {FILE_PATH} not found.")
        return

    with open(FILE_PATH, "r", encoding="utf-8") as f:
        html_content = f.read()

    print(f"Optimizing {FILE_PATH}...")
    try:
        r = requests.post(f"{BASE_URL}/optimize_layout", json={
            "html": html_content
        }, timeout=120)
        
        if r.status_code == 200:
            optimized_html = r.json().get("html")
            if optimized_html:
                with open(OPTIMIZED_FILE_PATH, "w", encoding="utf-8") as f:
                    f.write(optimized_html)
                print(f"Optimization successful! Saved to: {OPTIMIZED_FILE_PATH}")
            else:
                print("Error: No HTML content returned.")
        else:
            print(f"Error: {r.status_code} - {r.text}")
            
    except Exception as e:
        print(f"Exception: {str(e)}")

if __name__ == "__main__":
    optimize_file()
