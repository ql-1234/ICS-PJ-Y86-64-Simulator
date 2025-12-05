// 全局变量
let currentStep = 0;
let totalSteps = 0;
let currentState = null;
let previousState = null;

// DOM 元素
const stepInfo = document.getElementById('step-info');
const currentStepSpan = document.getElementById('current-step');
const totalStepsSpan = document.getElementById('total-steps');
const stepSlider = document.getElementById('step-slider');
const pcValue = document.getElementById('pc-value');
const statValue = document.getElementById('stat-value');
const ccValues = document.getElementById('cc-values');
const registersGrid = document.querySelector('.registers-grid');
const memoryTableBody = document.querySelector('#memory-table tbody');
const memoryCount = document.getElementById('memory-count');

const codeModal = document.getElementById('code-modal');
const closeBtn = document.querySelector('.close-btn');
const rawCodePre = document.getElementById('raw-code');

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    // 加载示例文件列表
    loadExamples();
    
    // 绑定事件监听器
    bindEvents();
});

// 加载示例文件列表
async function loadExamples() {
    try {
        const response = await fetch('/get_examples');
        const data = await response.json();
        
        const select = document.getElementById('example-select');
        data.examples.forEach(filename => {
            const option = document.createElement('option');
            option.value = filename;
            option.textContent = filename;
            select.appendChild(option);
        });
    } catch (error) {
        console.error('Error loading examples:', error);
    }
}

// 绑定事件监听器
function bindEvents() {
    // 文件上传
    document.getElementById('upload-btn').addEventListener('click', uploadFile);
    document.getElementById('load-example-btn').addEventListener('click', loadExample);
    document.getElementById('show-code-btn').addEventListener('click', showRawCode);
    
    // 执行控制
    document.getElementById('first-btn').addEventListener('click', () => navigateStep('first'));
    document.getElementById('prev-btn').addEventListener('click', () => navigateStep('prev'));
    document.getElementById('next-btn').addEventListener('click', () => navigateStep('next'));
    document.getElementById('last-btn').addEventListener('click', () => navigateStep('last'));
    
    // 滑块控制
    stepSlider.addEventListener('input', function() {
        const step = parseInt(this.value);
        updateStep(step);
    });
    
    // 内存搜索
    document.getElementById('search-btn').addEventListener('click', searchMemory);
    document.getElementById('memory-search').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            searchMemory();
        }
    });
    
    // 模态框
    closeBtn.addEventListener('click', () => {
        codeModal.style.display = 'none';
    });
    
    window.addEventListener('click', (e) => {
        if (e.target === codeModal) {
            codeModal.style.display = 'none';
        }
    });
}

// 上传文件
async function uploadFile() {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('请先选择一个文件');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert(data.message);
            updateStep(0);
        } else {
            alert('错误: ' + data.error);
        }
    } catch (error) {
        alert('上传失败: ' + error.message);
    }
}

// 加载示例
async function loadExample() {
    const select = document.getElementById('example-select');
    const filename = select.value;
    
    if (!filename) {
        alert('请选择一个示例程序');
        return;
    }
    
    try {
        const response = await fetch('/load_example', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ filename: filename })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert('成功加载: ' + data.filename);
            updateStep(0);
        } else {
            alert('错误: ' + data.error);
        }
    } catch (error) {
        alert('加载失败: ' + error.message);
    }
}

// 导航步骤
async function navigateStep(action) {
    try {
        const response = await fetch('/get_state', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ action: action })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            updateDisplay(data);
        } else {
            alert('错误: ' + data.error);
        }
    } catch (error) {
        alert('获取状态失败: ' + error.message);
    }
}

// 更新步骤
async function updateStep(step) {
    try {
        const response = await fetch('/get_state', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ step: step })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            updateDisplay(data);
        } else {
            alert('错误: ' + data.error);
        }
    } catch (error) {
        alert('获取状态失败: ' + error.message);
    }
}

// 更新显示
function updateDisplay(data) {
    previousState = currentState;
    currentState = data.state;
    currentStep = data.current_step;
    totalSteps = data.total_steps;
    
    // 更新步骤信息
    currentStepSpan.textContent = currentStep;
    totalStepsSpan.textContent = totalSteps;
    stepSlider.max = totalSteps - 1;
    stepSlider.value = currentStep;
    
    // 更新状态信息
    updateStatusInfo();
    
    // 更新寄存器显示
    updateRegisters();
    
    // 更新内存显示
    updateMemory();
    
    // 更新条件码
    updateConditionCodes();
}

// 更新状态信息
function updateStatusInfo() {
    if (!currentState) return;
    
    // 更新PC
    const pcHex = '0x' + currentState.PC.toString(16).padStart(3, '0');
    pcValue.textContent = pcHex + ` (${currentState.PC})`;
    
    // 更新状态
    let statText = '';
    let statDetails = '';
    switch(currentState.STAT) {
        case 1:
            statText = '正常';
            statDetails = '程序正常执行';
            statValue.style.color = '#4caf50';
            break;
        case 2:
            statText = '暂停 (HALT)';
            statDetails = '程序执行完成';
            statValue.style.color = '#ff9800';
            break;
        case 3:
            statText = '异常';
            // 根据PC地址判断可能的异常原因
            if (currentState.PC === 0x00c) {
                statDetails = 'pushq指令访问无效地址 (rsp=0)';
            } else {
                statDetails = '地址异常或非法指令';
            }
            statValue.style.color = '#f44336';
            break;
        default:
            statText = '未知';
            statDetails = '未知状态';
            statValue.style.color = '#9e9e9e';
    }
    statValue.textContent = statText;
    // 可以添加提示信息
    statValue.title = statDetails;
    
    // 更新条件码文本
    ccValues.textContent = `ZF: ${currentState.CC.ZF}, SF: ${currentState.CC.SF}, OF: ${currentState.CC.OF}`;
}

// 更新寄存器显示
function updateRegisters() {
    if (!currentState || !currentState.REG) return;
    
    registersGrid.innerHTML = '';
    
    // 寄存器顺序
    const registerOrder = ['rax', 'rcx', 'rdx', 'rbx', 'rsp', 'rbp', 'rsi', 'rdi',
                          'r8', 'r9', 'r10', 'r11', 'r12', 'r13', 'r14'];
    
    registerOrder.forEach(regName => {
        const value = currentState.REG[regName];
        const prevValue = previousState ? previousState.REG[regName] : null;
        
        const registerItem = document.createElement('div');
        registerItem.className = 'register-item';
        
        // 检查值是否发生变化
        if (previousState && value !== prevValue) {
            registerItem.classList.add('changed');
            
            // 1秒后移除高亮
            setTimeout(() => {
                registerItem.classList.remove('changed');
            }, 1000);
        }
        
        const nameSpan = document.createElement('span');
        nameSpan.className = 'register-name';
        nameSpan.textContent = regName;
        
        const valueSpan = document.createElement('span');
        valueSpan.className = 'register-value';
        
        // 显示十进制和十六进制值
        const hexValue = value.toString(16).toUpperCase();
        valueSpan.textContent = `${value} (0x${hexValue})`;
        
        registerItem.appendChild(nameSpan);
        registerItem.appendChild(valueSpan);
        registersGrid.appendChild(registerItem);
    });
}

// 更新内存显示
function updateMemory() {
    if (!currentState || !currentState.MEM) return;
    
    memoryTableBody.innerHTML = '';
    
    const memoryEntries = Object.entries(currentState.MEM);
    memoryCount.textContent = `${memoryEntries.length} 个条目`;
    
    // 按地址排序
    memoryEntries.sort((a, b) => parseInt(a[0]) - parseInt(b[0]));
    
    memoryEntries.forEach(([address, value]) => {
        const row = document.createElement('tr');
        
        // 地址 (十进制)
        const addrDecCell = document.createElement('td');
        addrDecCell.className = 'address-cell';
        addrDecCell.textContent = address;
        
        // 地址 (十六进制)
        const addrHexCell = document.createElement('td');
        addrHexCell.className = 'address-cell';
        addrHexCell.textContent = '0x' + parseInt(address).toString(16).toUpperCase();
        
        // 值 (十进制)
        const valueDecCell = document.createElement('td');
        valueDecCell.className = 'value-cell';
        valueDecCell.textContent = value;
        
        // 值 (十六进制)
        const valueHexCell = document.createElement('td');
        valueHexCell.className = 'value-cell';
        
        // 处理负数的十六进制表示
        let hexValue;
        if (value < 0) {
            // 转换为补码表示
            const unsigned = (BigInt(value) + BigInt(2)**BigInt(64)) % BigInt(2)**BigInt(64);
            hexValue = unsigned.toString(16).toUpperCase().padStart(16, '0');
        } else {
            hexValue = value.toString(16).toUpperCase();
        }
        
        valueHexCell.textContent = '0x' + hexValue;
        
        row.appendChild(addrDecCell);
        row.appendChild(addrHexCell);
        row.appendChild(valueDecCell);
        row.appendChild(valueHexCell);
        memoryTableBody.appendChild(row);
    });
}

// 更新条件码
function updateConditionCodes() {
    if (!currentState || !currentState.CC) return;
    
    const ccItems = ['ZF', 'SF', 'OF'];
    const prevCC = previousState ? previousState.CC : null;
    
    ccItems.forEach(ccName => {
        const element = document.getElementById(`cc-${ccName.toLowerCase()}`);
        const valueElement = element.querySelector('.cc-value');
        const value = currentState.CC[ccName];
        const prevValue = prevCC ? prevCC[ccName] : null;
        
        valueElement.textContent = value;
        
        // 检查值是否发生变化
        if (prevCC && value !== prevValue) {
            element.classList.add('changed');
            
            // 1秒后移除高亮
            setTimeout(() => {
                element.classList.remove('changed');
            }, 1000);
        }
        
        // 设置颜色
        if (value === 1) {
            valueElement.style.color = '#4caf50'; // 绿色表示真
        } else {
            valueElement.style.color = '#f44336'; // 红色表示假
        }
    });
}

// 搜索内存
function searchMemory() {
    const searchInput = document.getElementById('memory-search');
    const searchTerm = searchInput.value.trim();
    
    if (!searchTerm) {
        // 重置显示
        updateMemory();
        return;
    }
    
    // 清空表格
    memoryTableBody.innerHTML = '';
    
    let filteredCount = 0;
    
    // 过滤内存条目
    const memoryEntries = Object.entries(currentState.MEM);
    
    memoryEntries.forEach(([address, value]) => {
        const addrHex = '0x' + parseInt(address).toString(16).toUpperCase();
        const valueHex = value < 0 ? 
            '0x' + ((BigInt(value) + BigInt(2)**BigInt(64)) % BigInt(2)**BigInt(64)).toString(16).toUpperCase().padStart(16, '0') :
            '0x' + value.toString(16).toUpperCase();
        
        // 检查是否匹配搜索条件
        if (address.includes(searchTerm) || 
            addrHex.includes(searchTerm) || 
            value.toString().includes(searchTerm) || 
            valueHex.includes(searchTerm)) {
            
            const row = document.createElement('tr');
            
            // 地址 (十进制)
            const addrDecCell = document.createElement('td');
            addrDecCell.className = 'address-cell';
            addrDecCell.textContent = address;
            
            // 地址 (十六进制)
            const addrHexCell = document.createElement('td');
            addrHexCell.className = 'address-cell';
            addrHexCell.textContent = addrHex;
            
            // 值 (十进制)
            const valueDecCell = document.createElement('td');
            valueDecCell.className = 'value-cell';
            valueDecCell.textContent = value;
            
            // 值 (十六进制)
            const valueHexCell = document.createElement('td');
            valueHexCell.className = 'value-cell';
            valueHexCell.textContent = valueHex;
            
            row.appendChild(addrDecCell);
            row.appendChild(addrHexCell);
            row.appendChild(valueDecCell);
            row.appendChild(valueHexCell);
            memoryTableBody.appendChild(row);
            
            filteredCount++;
        }
    });
    
    memoryCount.textContent = `${filteredCount} 个匹配项`;
}

// 显示原始代码
async function showRawCode() {
    try {
        const response = await fetch('/get_raw_code');
        const data = await response.json();
        
        rawCodePre.textContent = data.code || '没有可用的代码';
        codeModal.style.display = 'flex';
    } catch (error) {
        console.error('Error loading raw code:', error);
        rawCodePre.textContent = '加载代码失败: ' + error.message;
        codeModal.style.display = 'flex';
    }
}