import requests
import json
import os

def test_generate_chinese_cover():
    url = "http://127.0.0.1:5001/generate_cover"
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    reference_path = "/Users/souljoy/Documents/trae_projects/html2ppt/html/englishhtmlPPTpage01.html"
    
    payload = {
        "main_title": "小学1年级语文",
        "sub_title": "第一课：有趣的大自然",
        "signature": "主讲人：张老师",
        "template": "english",  # 使用模板名，会自动参考 few_shot/english/ 目录下的文件
        # "reference_html_path": reference_path, # 如果传了此参数，优先级高于 template
        "image_urls": [
            {
                "url": "https://images.unsplash.com/photo-1503676260728-1c00da094a0b?q=80&w=1280&auto=format&fit=crop",
                "description": "一个正在认真读书的小学生，背景明亮，适合作为教育主题封面",
                "size": "1280x853"
            },
            {
                "url": "https://images.unsplash.com/photo-1497633762265-9d179a990aa6?q=80&w=1280&auto=format&fit=crop",
                "description": "整齐摆放的彩色书籍，适合作为背景或边角装饰",
                "size": "1280x853"
            },
            {
                "url": "https://images.unsplash.com/photo-1491309055486-24ae511c15c7?q=80&w=1280&auto=format&fit=crop",
                "description": "充满阳光的教室课桌椅，适合展示学习环境",
                "size": "1280x853"
            }
        ]
    }
    
    print(f"正在调用接口生成封面，参考文件: {reference_path}...")
    response = requests.post(url, json=payload)
    
    if response.status_code == 200:
        html = response.json()['html']
        output_file = os.path.join(output_dir, "test_chinese_cover.html")
        with open(output_file, "w", encoding='utf-8') as f:
            f.write(html)
        print(f"成功：文件已保存至 {output_file}")
    else:
        print(f"错误：{response.status_code} - {response.text}")

if __name__ == "__main__":
    test_generate_chinese_cover()
