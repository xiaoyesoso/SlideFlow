from flask import Flask, request, jsonify, Response, render_template
import os
import json
import asyncio
import threading
import queue
import time
import shutil
from core.ppt_graph import run_ppt_generation
from routes.llm_routes import llm_bp
from routes.file_routes import file_bp

app = Flask(__name__, template_folder='web/templates', static_folder='web/static')
app.register_blueprint(llm_bp)
app.register_blueprint(file_bp)

# Startup cleanup
def startup_cleanup():
    """Clear uploads folder and remove temporary databases on startup."""
    print("--- Running startup cleanup ---")
    root_dir = os.path.dirname(os.path.abspath(__file__))
    upload_dir = os.path.join(root_dir, 'uploads')
    if os.path.exists(upload_dir):
        for filename in os.listdir(upload_dir):
            if filename == '.gitkeep': continue
            file_path = os.path.join(upload_dir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print(f'Failed to delete {file_path}. Reason: {e}')
    
    for db_file in ['milvus_demo.db', 'test_milvus.db']:
        db_path = os.path.join(root_dir, db_file)
        if os.path.exists(db_path):
            try:
                os.remove(db_path)
                print(f"Removed temporary database: {db_file}")
            except Exception as e:
                print(f"Failed to remove {db_file}: {e}")
    print("-------------------------------\n")

startup_cleanup()

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(ROOT_DIR, 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

def cleanup_old_uploads(folder, timeout_seconds=3600):
    """Delete files older than timeout_seconds in the given folder."""
    while True:
        try:
            now = time.time()
            for filename in os.listdir(folder):
                file_path = os.path.join(folder, filename)
                if os.path.isfile(file_path):
                    if now - os.path.getmtime(file_path) > timeout_seconds:
                        try:
                            os.remove(file_path)
                            print(f"Cleaned up old upload: {file_path}")
                        except Exception as e:
                            print(f"Error deleting {file_path}: {e}")
        except Exception as e:
            print(f"Error in cleanup task: {e}")
        time.sleep(600)

threading.Thread(target=cleanup_old_uploads, args=(UPLOAD_FOLDER, 3600), daemon=True).start()

@app.route('/')
def index():
    return render_template('index.html')

active_tasks = {}
task_history = {}

@app.route('/get_task_status', methods=['GET'])
def get_task_status():
    topic = request.args.get('topic')
    if not topic:
        return jsonify({"error": "Topic is required"}), 400
        
    if topic in task_history:
        history = task_history[topic]
        is_active = topic in active_tasks
        return jsonify({
            "status": "running" if is_active else "completed",
            "logs": history.get('logs', []),
            "images": history.get('images', []),
            "previews": history.get('previews', []),
            "result": history.get('result', None),
            "ppt_init": history.get('ppt_init', None)
        })
    
    return jsonify({"status": "not_found", "message": "Task not found"}), 404

@app.route('/stop_generation', methods=['POST'])
def stop_generation():
    topic = request.json.get('topic')
    if not topic:
        return jsonify({"error": "Topic is required"}), 400
    
    if topic in active_tasks:
        active_tasks[topic]['stop_event'].set()
        return jsonify({"message": "Stop signal sent"})
    return jsonify({"message": "Task not found or already completed"}), 404

@app.route('/stream_generate_ppt')
def stream_generate_ppt():
    topic = request.args.get('topic', '')
    template = request.args.get('template', 'company_report')
    language = request.args.get('language', 'zh')
    enable_search = request.args.get('enable_search', 'true') == 'true'
    pdf_paths = request.args.getlist('pdf_paths')

    if not topic:
        return jsonify({"error": "Topic is required"}), 400

    # Check if task is already running
    if topic in active_tasks:
        print(f"--- Task for topic '{topic}' is already running. Attaching to existing task. ---")
        # If it's already running, we don't want to start a new run_ppt_generation thread.
        # But we still need a way to stream new logs to this new connection.
        # For simplicity in this fix, we will just allow the connection but NOT start a new run_task.
        is_new_task = False
    else:
        is_new_task = True
        stop_event = asyncio.Event()
        active_tasks[topic] = {
            'stop_event': stop_event,
            'queues': [] # List of queues for all active connections for this topic
        }

    log_queue = queue.Queue()
    if topic in active_tasks:
        active_tasks[topic]['queues'].append(log_queue)
    
    if topic not in task_history:
        task_history[topic] = {
            "logs": [], "images": [], "previews": [], "result": None, "start_time": time.time(),
            "ppt_init": None
        }

    def generate():
        result_container = {"data": None, "error": None}
        
        if is_new_task:
            def run_task():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    
                    # Create a custom log_queue that broadcasts to all queues in active_tasks[topic]['queues']
                    class BroadcastQueue:
                        def put(self, msg):
                            if topic in active_tasks:
                                for q in active_tasks[topic]['queues']:
                                    q.put(msg)
                        def get(self, *args, **kwargs):
                            return log_queue.get(*args, **kwargs)

                    broadcast_queue = BroadcastQueue()
                    
                    res = loop.run_until_complete(run_ppt_generation(
                        topic=topic, template_name=template, language=language,
                        log_queue=broadcast_queue, pdf_paths=pdf_paths, enable_search=enable_search,
                        stop_event=active_tasks[topic]['stop_event'], task_id=topic
                    ))
                    result_container["data"] = res
                except Exception as e:
                    import traceback
                    traceback.print_exc()
                    result_container["error"] = str(e)
                    if topic in active_tasks:
                        for q in active_tasks[topic]['queues']:
                            q.put(f"CRITICAL ERROR: {str(e)}")
                finally:
                    if topic in active_tasks:
                        for q in active_tasks[topic]['queues']:
                            q.put("STOP_SIGNAL")

            threading.Thread(target=run_task).start()

        while True:
            try:
                message = log_queue.get(timeout=300)
                if message == "STOP_SIGNAL":
                    # Remove this queue from active_tasks
                    if topic in active_tasks:
                        if log_queue in active_tasks[topic]['queues']:
                            active_tasks[topic]['queues'].remove(log_queue)
                        if not active_tasks[topic]['queues']:
                            del active_tasks[topic]
                    
                    if result_container["error"]:
                        yield f"data: {json.dumps({'type': 'error', 'content': result_container['error']})}\n\n"
                    else:
                        # For re-attached connections, result_container["data"] might be None 
                        # because the run_task thread is not the one we started here.
                        # We should fetch result from task_history if available.
                        res_data = result_container["data"]
                        if res_data is None:
                            res_data = task_history.get(topic, {}).get('result')
                        
                        print(f"DEBUG: Processing result for topic '{topic}'")
                        if res_data:
                            print(f"DEBUG: res_data type: {type(res_data)}")
                            # print(f"DEBUG: res_data full: {res_data}") # Careful with size, but useful
                            if hasattr(res_data, 'get'): # It might be a TypedDict or dict
                                print(f"DEBUG: res_data keys: {list(res_data.keys()) if hasattr(res_data, 'keys') else 'no keys'}")
                                pptx_path = res_data.get("pptx_path", "")
                                pdf_path = res_data.get("pdf_path", "")
                                output_dir = res_data.get("output_dir", "")
                                html_dir = res_data.get("html_dir", "")
                                
                                print(f"DEBUG: Values from state - PPTX: '{pptx_path}', PDF: '{pdf_path}', output_dir: '{output_dir}', html_dir: '{html_dir}'")
                                
                                # If output_dir is empty but html_dir exists, use it
                                if not output_dir and html_dir:
                                    output_dir = html_dir
                                    print(f"DEBUG: Using html_dir as output_dir: {output_dir}")
                                
                                # If paths are empty in the state, try to find them in the output_dir
                                if not pptx_path or not pdf_path:
                                    print("DEBUG: Paths empty in res_data, attempting to find in output_dir")
                                    if output_dir and os.path.exists(output_dir):
                                        import glob
                                        pptx_files = glob.glob(os.path.join(output_dir, "*.pptx"))
                                        pdf_files = glob.glob(os.path.join(output_dir, "*.pdf"))
                                        print(f"DEBUG: Found in output_dir - PPTX files: {pptx_files}, PDF files: {pdf_files}")
                                        if pptx_files and not pptx_path:
                                            pptx_path = os.path.abspath(pptx_files[0])
                                        if pdf_files and not pdf_path:
                                            pdf_path = os.path.abspath(pdf_files[0])
                                
                                safe_result = {
                                    "pptx_path": pptx_path,
                                    "pdf_path": pdf_path,
                                    "output_dir": output_dir
                                }
                                # 调试日志：输出生成的路径
                                print(f"DEBUG: Final paths - PPTX: '{safe_result['pptx_path']}', PDF: '{safe_result['pdf_path']}'")
                                
                                if topic in task_history: task_history[topic]['result'] = safe_result
                                yield f"data: {json.dumps({'type': 'complete', 'result': safe_result})}\n\n"
                            else:
                                print(f"DEBUG: res_data is not a dict: {res_data}")
                                yield f"data: {json.dumps({'type': 'error', 'content': 'Internal error: invalid result format'})}\n\n"
                        else:
                            print("DEBUG: res_data is None")
                            # If it was a re-attached connection and it finished, just close it
                            pass
                    break
                else:
                    if isinstance(message, dict):
                        if topic in task_history:
                            if message.get('type') == 'log':
                                task_history[topic]['logs'].append(message)
                            elif message.get('type') == 'ppt_init':
                                task_history[topic]['ppt_init'] = message
                            elif message.get('type') == 'hd_image':
                                task_history[topic]['images'].append({
                                    'url': message.get('content') or message.get('url'),
                                    'page_index': message.get('page_index'),
                                    'page_title': message.get('page_title'),
                                    'page_type': message.get('page_type')
                                })
                            elif message.get('type') == 'html_preview':
                                task_history[topic]['previews'].append({
                                    'index': message.get('index'),
                                    'content': message.get('content'),
                                    'page_title': message.get('page_title'),
                                    'page_type': message.get('page_type')
                                })
                        yield f"data: {json.dumps(message)}\n\n"
                    else:
                        if topic in task_history: task_history[topic]['logs'].append(str(message))
                        yield f"data: {json.dumps({'type': 'log', 'content': str(message)})}\n\n"
            except queue.Empty:
                if topic in active_tasks:
                    if log_queue in active_tasks[topic]['queues']:
                        active_tasks[topic]['queues'].remove(log_queue)
                    if not active_tasks[topic]['queues']:
                        del active_tasks[topic]
                yield f"data: {json.dumps({'type': 'error', 'content': 'Generation timed out'})}\n\n"
                break

    return Response(generate(), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False)

if __name__ == '__main__':
    # You can change the port as needed
    app.run(host='0.0.0.0', port=5001, debug=False)
