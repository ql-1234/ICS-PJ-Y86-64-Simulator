from flask import Flask, render_template, request, jsonify
import os
from cpu_simulator import Y86Simulator

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 全局模拟器实例
simulator = None
current_file_content = ""
execution_history = []
current_step = 0

@app.route('/')
def index():
    """主页面"""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """上传 Y86 文件"""
    global simulator, current_file_content, execution_history, current_step
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and file.filename.endswith('.yo'):
        # 读取文件内容
        content = file.read().decode('utf-8')
        current_file_content = content
        
        # 重置模拟器
        simulator = Y86Simulator()
        simulator.run(content)
        
        # 获取执行历史
        execution_history = simulator.get_output()
        current_step = 0
        
        return jsonify({'message': 'File uploaded successfully', 'history_length': len(execution_history)})
    
    return jsonify({'error': 'Invalid file format. Please upload a .yo file'}), 400

@app.route('/load_example', methods=['POST'])
def load_example():
    """加载示例文件"""
    global simulator, current_file_content, execution_history, current_step
    
    filename = request.json.get('filename')
    if not filename:
        return jsonify({'error': 'No filename provided'}), 400
    
    # 从 test 目录读取文件
    test_dir = '../test' if os.path.exists('../test') else 'test'
    filepath = os.path.join(test_dir, filename)
    
    if not os.path.exists(filepath):
        return jsonify({'error': f'File {filename} not found'}), 404
    
    try:
        with open(filepath, 'r') as f:
            content = f.read()
        
        current_file_content = content
        simulator = Y86Simulator()
        simulator.run(content)
        execution_history = simulator.get_output()
        current_step = 0
        
        return jsonify({
            'message': 'Example loaded successfully',
            'history_length': len(execution_history),
            'filename': filename
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get_state', methods=['POST'])
def get_state():
    """获取指定步骤的状态"""
    global execution_history, current_step
    
    data = request.json
    step = data.get('step', current_step)
    action = data.get('action', None)
    
    if action == 'next' and current_step < len(execution_history) - 1:
        current_step += 1
    elif action == 'prev' and current_step > 0:
        current_step -= 1
    elif action == 'first':
        current_step = 0
    elif action == 'last':
        current_step = len(execution_history) - 1
    elif isinstance(step, int) and 0 <= step < len(execution_history):
        current_step = step
    
    if not execution_history or current_step >= len(execution_history):
        return jsonify({'error': 'No execution history available'}), 404
    
    state = execution_history[current_step]
    
    # 获取原始汇编代码
    instructions = []
    if current_file_content:
        for line in current_file_content.strip().split('\n'):
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('|'):
                parts = line.split('|')
                if len(parts) > 0:
                    instructions.append(parts[0].strip())
    
    return jsonify({
        'state': state,
        'current_step': current_step,
        'total_steps': len(execution_history),
        'instructions': instructions[:50]  # 只返回前50行
    })

@app.route('/get_examples')
def get_examples():
    """获取可用的示例文件列表"""
    test_dir = '../test' if os.path.exists('../test') else 'test'
    examples = []
    
    if os.path.exists(test_dir):
        for filename in sorted(os.listdir(test_dir)):
            if filename.endswith('.yo'):
                examples.append(filename)
    
    return jsonify({'examples': examples})

@app.route('/get_raw_code')
def get_raw_code():
    """获取原始汇编代码"""
    return jsonify({'code': current_file_content})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)