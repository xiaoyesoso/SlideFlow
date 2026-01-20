import requests
import json
import os

def test_generate_content():
    url = "http://127.0.0.1:5001/generate_content"
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    outline = """
    1. 人工智能简介
    2. 深度学习的发展
    3. 核心算法解析
    4. 未来展望
    """
    
    # Test 1: Generate first content page
    payload1 = {
        "outline": outline,
        "title": "人工智能的核心定义与分类",
        "background_info": "人工智能（AI）是模拟、延伸和扩展人的智能的理论、方法、技术及应用系统的一门新的技术科学。主要分类包括：弱人工智能（ANI）、强人工智能（AGI）和超人工智能（ASI）。目前我们处于弱人工智能阶段。",
        "image_urls": ["https://images.unsplash.com/photo-1555255707-c07966088b7b"],
        "existing_content_html": [], # Start with an empty list
        "reference_html_path": os.path.join(os.path.dirname(os.path.dirname(__file__)), "html/reference_layout.html")
    }
    
    print("Testing Test 1: Generate first content page...")
    response1 = requests.post(url, json=payload1)
    if response1.status_code == 200:
        html1 = response1.json()['html']
        with open(os.path.join(output_dir, "test_content_1.html"), "w") as f:
            f.write(html1)
        print("Success: test_content_1.html created.")
        
        # Test 2: Generate second content page with style consistency
        payload2 = {
            "outline": outline,
            "title": "深度学习的演进历程",
            "background_info": "深度学习起源于人工神经网络的研究。2006年，Hinton提出了深度置信网络（DBN），开启了深度学习的新时代。关键里程碑包括：AlexNet在ImageNet大赛的突破、AlphaGo战胜李世石等。",
            "existing_content_html": [html1], # Pass the first page as a list
            "image_urls": ["https://images.unsplash.com/photo-1507413245164-6160d8298b31"]
        }
        
        print("\nTesting Test 2: Generate second content page with one reference...")
        response2 = requests.post(url, json=payload2)
        if response2.status_code == 200:
            html2 = response2.json()['html']
            with open(os.path.join(output_dir, "test_content_2.html"), "w") as f:
                f.write(html2)
            print("Success: test_content_2.html created.")

            # Test 3: Generate third content page with multiple references and multiple images
            payload3 = {
                "outline": outline,
                "title": "人工智能的行业应用",
                "background_info": "AI已广泛应用于多个领域：医疗（辅助诊断）、金融（风控控诈）、交通（自动驾驶）和教育（个性化学习）。医疗领域可以通过AI识别影像，金融领域利用AI分析交易行为，自动驾驶则依赖实时传感器数据。",
                "existing_content_html": [html1, html2],
                "image_urls": [
                    "https://images.unsplash.com/photo-1485827404703-89b55fcc595e",
                    "https://images.unsplash.com/photo-1576091160550-2173dad99901", # Medical AI
                    "https://images.unsplash.com/photo-1551288049-bebda4e38f71"  # Data/Finance
                ]
            }
            
            print("\nTesting Test 3: Generate third content page with multiple images and references...")
            response3 = requests.post(url, json=payload3)
            if response3.status_code == 200:
                html3 = response3.json()['html']
                with open(os.path.join(output_dir, "test_content_3.html"), "w") as f:
                    f.write(html3)
                print("Success: test_content_3.html created.")
            else:
                print(f"Error in Test 3: {response3.status_code} - {response3.text}")
            # Test 4: Generate content page with data for charts and tables
            payload4 = {
                "outline": outline,
                "title": "全球人工智能市场规模与预测",
                "background_info": """
                全球人工智能市场正在快速增长。根据最新数据显示：
                2021年市场规模为 935 亿美元，
                2022年达到 1366 亿美元，
                2023年预计为 1966 亿美元，
                2024年预测将达到 2800 亿美元。
                
                各地区市场份额对比：
                - 北美：40%
                - 欧洲：25%
                - 亚太：20%
                - 其他：15%
                
                关键驱动因素包括：生成式AI的爆发、算力成本下降、行业数字化转型加速。
                """,
                "existing_content_html": [html1, html2, html3],
                "image_urls": ["https://images.unsplash.com/photo-1551288049-bebda4e38f71"]
            }
            
            print("\nTesting Test 4: Generate content page with data for charts and tables...")
            response4 = requests.post(url, json=payload4)
            if response4.status_code == 200:
                html4 = response4.json()['html']
                with open(os.path.join(output_dir, "test_content_4.html"), "w") as f:
                    f.write(html4)
                print("Success: test_content_4.html created.")
            else:
                print(f"Error in Test 4: {response4.status_code} - {response4.text}")
        else:
            print(f"Error in Test 2: {response2.status_code} - {response2.text}")
    else:
        print(f"Error in Test 1: {response1.status_code} - {response1.text}")


if __name__ == "__main__":
    test_generate_content()
