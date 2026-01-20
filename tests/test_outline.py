import requests
import json

def test_generate_outline():
    url = "http://127.0.0.1:5001/generate_outline"
    
    payload = {
        "query": "请帮我写一份关于 2026 年低空经济发展趋势的 PPT 大纲",
        "reference_data": "低空经济是指以各种有人驾驶和无人驾驶航空器的低空飞行活动为牵引，辐射带动相关领域融合发展的综合性经济形态。2024年被视为低空经济元年。关键技术包括：eVTOL（电动垂直起降飞行器）、低空空域管理系统、5G-A通信技术等。应用场景涵盖物流配送、城市空中交通、农林植保、应急救援等。"
    }
    
    print("Testing /generate_outline endpoint...")
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        outline = response.json()
        print("\nSuccessfully generated outline JSON:")
        print(json.dumps(outline, indent=2, ensure_ascii=False))
        
        # Verify structure
        required_keys = ["cover", "chapters", "end"]
        if all(key in outline for key in required_keys):
            print("\nValidation: All required keys present.")
        else:
            print("\nValidation Failed: Missing keys.")
    else:
        print(f"Error: {response.status_code} - {response.text}")

if __name__ == "__main__":
    test_generate_outline()
