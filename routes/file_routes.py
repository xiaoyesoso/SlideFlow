from flask import Blueprint, request, jsonify, send_file
import os
import zipfile
import datetime
from werkzeug.utils import secure_filename

file_bp = Blueprint('file', __name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'uploads')

@file_bp.route('/download')
def download():
    file_path = request.args.get('path')
    topic = request.args.get('topic')
    file_type = request.args.get('type') # 'pptx' or 'pdf'

    # 1. 优先使用显式路径
    if file_path and os.path.exists(file_path):
        return send_file(file_path, as_attachment=True)
    
    # 2. 备选方案：通过 topic 和 type 在 output 目录查找
    if topic:
        output_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
        if os.path.exists(output_base):
            # 查找匹配 topic 的最新文件夹
            matching_dirs = [d for d in os.listdir(output_base) if d.startswith(topic)]
            if matching_dirs:
                # 按修改时间排序，取最新的
                matching_dirs.sort(key=lambda x: os.path.getmtime(os.path.join(output_base, x)), reverse=True)
                latest_dir = os.path.join(output_base, matching_dirs[0])
                
                ext = f".{file_type}" if file_type else ".pptx"
                files = [f for f in os.listdir(latest_dir) if f.endswith(ext)]
                if files:
                    target_file = os.path.join(latest_dir, files[0])
                    return send_file(target_file, as_attachment=True)

    return "File not found", 404

@file_bp.route('/download_zip')
def download_zip():
    dir_path = request.args.get('dir')
    topic = request.args.get('topic')

    # 1. 优先使用显式路径
    target_dir = None
    if dir_path and os.path.exists(dir_path):
        target_dir = dir_path
    elif topic:
        output_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'output')
        if os.path.exists(output_base):
            matching_dirs = [d for d in os.listdir(output_base) if d.startswith(topic)]
            if matching_dirs:
                matching_dirs.sort(key=lambda x: os.path.getmtime(os.path.join(output_base, x)), reverse=True)
                target_dir = os.path.join(output_base, matching_dirs[0])

    if not target_dir or not os.path.exists(target_dir):
        return "Directory not found", 404
    
    zip_filename = f"{os.path.basename(target_dir)}_html_assets.zip"
    zip_path = os.path.join(os.path.dirname(target_dir), zip_filename)
    
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(dir_path):
            for file in files:
                if file.endswith('.html') or file.endswith('.png') or file.endswith('.jpg'):
                    file_full_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_full_path, dir_path)
                    zipf.write(file_full_path, arcname)
    
    return send_file(zip_path, as_attachment=True)

@file_bp.route('/upload_pdf', methods=['POST'])
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    if file and file.filename.endswith('.pdf'):
        filename = secure_filename(file.filename)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)
        return jsonify({
            "message": "File uploaded successfully",
            "pdf_path": os.path.abspath(file_path)
        })
    return jsonify({"error": "Invalid file type, only PDF allowed"}), 400
