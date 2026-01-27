const translations = {
    zh: {
        title: 'AI PPT 生成器',
        subtitle: '一键从主题或 PDF 生成精美的专业 PPT',
        labelTopic: 'PPT 主题',
        placeholderTopic: '例如：2025年中国低空经济发展深度分析',
        labelPdf: '上传参考 PDF (可选)',
        clickUpload: '点击上传',
        dragDrop: '或拖拽文件到这里',
        pdfHint: '仅支持 PDF 文件 (最大 16MB)',
        labelSearch: '开启联网搜索',
        labelTemplate: '选择模板',
        btnGenerate: '开始制作 PPT',
        progressTitle: '正在为您精心制作中...',
        progressStatusInit: '初始化...',
        waitStart: '等待开始...',
        resultTitle: '✨ 制作完成！请下载您的文件：',
        dlPptx: '下载 PPTX',
        dlPdf: '下载 PDF',
        dlZip: '下载 HTML 源码',
        btnRestart: '制作另一个 PPT',
        stopMsg: '已停止制作',
        alertTopic: '请输入 PPT 主题',
        uploadSuccess: '文件上传成功',
        selected: '已选择',
        nodeInit: '初始化...',
        nodeComplete: '制作完成',
        nodeError: '出错了',
        connError: '❌ 连接中断，请检查服务器状态',
        completeMsg: '✅ 制作完成！',
        uploadingMsg: '正在上传文件并初始化...',
        optCompany: '公司报告',
        optSales: '销售报告',
        optUni: '大学课题项目演讲',
        optMath: '初中一年级数学',
        optEng: '小学一年级英语',
        optTraffic: '交通法规培训',
        labelHtmlPreview: '实时生成预览',
        labelTimeline: '生成全旅程',
        timelineEmpty: '等待开始生成...',
        labelPptProgress: 'PPT 页面生成进度',
        pptProgressWait: '等待开始...',
        pptProgressComplete: '已完成',
        pptProgressGenerating: '生成中',
        pptProgressPending: '待生成',
        pptProgressStepResearching: '内容挖掘中',
        pptProgressStepSearching: '素材搜索中',
        pptProgressStepWaiting: '等待渲染',
        pptProgressStepHtml: '预览生成中',
        btnStop: '停止',
        stepInitializing: '初始化环境',
        stepInitializingDesc: '准备 AI 模型与系统资源...',
        stepIndexing: '解析参考文档',
        stepIndexingDesc: '提取并索引您上传的 PDF 文件内容...',
        stepStructuring: '规划 PPT 架构',
        stepStructuringDesc: '通过全网搜索与资料分析，构建大纲与核心观点...',
        stepDeepSearch: '深度内容挖掘',
        stepDeepSearchDesc: '针对各章节进行针对性检索，填充详细论据...',
        stepImageSearch: '搜索高清图片素材',
        stepImageSearchDesc: '为每一页幻灯片匹配最合适的视觉素材...',
        stepHtmlGeneration: '生成预览页面',
        stepHtmlGenerationDesc: '实时构建 HTML 幻灯片并渲染视觉效果...',
        stepExporting: '导出最终文档',
        stepExportingDesc: '正在编译 PDF 与 PPTX 文件...'
    },
    en: {
        title: 'AI PPT Generator',
        subtitle: 'One-click professional PPT generation from topics or PDFs',
        labelTopic: 'PPT Topic',
        placeholderTopic: 'e.g., Deep analysis of low-altitude economy in 2025',
        labelPdf: 'Upload Reference PDF (Optional)',
        clickUpload: 'Click to upload',
        dragDrop: 'or drag and drop files here',
        pdfHint: 'PDF files only (max 16MB)',
        labelSearch: 'Enable Web Search',
        labelTemplate: 'Select Template',
        btnGenerate: 'Start Generating PPT',
        progressTitle: 'Crafting your presentation...',
        progressStatusInit: 'Initializing...',
        waitStart: 'Waiting to start...',
        resultTitle: '✨ Finished! Download your files:',
        dlPptx: 'Download PPTX',
        dlPdf: 'Download PDF',
        dlZip: 'Download HTML Source',
        btnRestart: 'Create Another PPT',
        stopMsg: 'Generation stopped',
        alertTopic: 'Please enter a PPT topic',
        uploadSuccess: 'File uploaded successfully',
        selected: 'Selected',
        nodeInit: 'Initializing...',
        nodeComplete: 'Completed',
        nodeError: 'Error occurred',
        connError: '❌ Connection interrupted, please check server status',
        completeMsg: '✅ Generation complete!',
        uploadingMsg: 'Uploading files and initializing...',
        optCompany: 'Company Report',
        optSales: 'Sales Report',
        optUni: 'University Project',
        optMath: 'Junior High Math',
        optEng: 'Primary English',
        optTraffic: 'Traffic Rules Training',
        labelHtmlPreview: 'Real-time Preview',
        labelTimeline: 'Generation Journey',
        timelineEmpty: 'Waiting to start...',
        labelPptProgress: 'Slide Progress',
        pptProgressWait: 'Waiting...',
        pptProgressComplete: 'Done',
        pptProgressGenerating: 'In Progress',
        pptProgressPending: 'Pending',
        pptProgressStepResearching: 'Researching',
        pptProgressStepSearching: 'Searching',
        pptProgressStepWaiting: 'Waiting',
        pptProgressStepHtml: 'Rendering',
        btnStop: 'Stop',
        stepInitializing: 'Initializing Environment',
        stepInitializingDesc: 'Preparing AI models and system resources...',
        stepIndexing: 'Analyzing Documents',
        stepIndexingDesc: 'Extracting and indexing content from your PDFs...',
        stepStructuring: 'Planning Structure',
        stepStructuringDesc: 'Building outline and core points via web search...',
        stepDeepSearch: 'Deep Content Mining',
        stepDeepSearchDesc: 'Targeted research for each chapter for details...',
        stepImageSearch: 'Search HD Assets',
        stepImageSearchDesc: 'Matching the best visual assets for each slide...',
        stepHtmlGeneration: 'Generate Preview Slides',
        stepHtmlGenerationDesc: 'Building real-time HTML slides and rendering...',
        stepExporting: 'Exporting Documents',
        stepExportingDesc: 'Compiling final PDF and PPTX files...'
    }
};

let currentLang = 'zh';

function updateUI() {
    const t = translations[currentLang];
    // Safe UI update helpers
    const setText = (id, text) => {
        const el = document.getElementById(id);
        if (el) el.textContent = text;
    };
    const setPlaceholder = (id, text) => {
        const el = document.getElementById(id);
        if (el) el.placeholder = text;
    };

    setText('ui-title', t.title);
    setText('ui-subtitle', t.subtitle);
    setText('ui-label-topic', t.labelTopic);
    setPlaceholder('topic', t.placeholderTopic);
    setText('ui-label-pdf', t.labelPdf);
    setText('ui-click-upload', t.clickUpload);
    setText('ui-drag-drop', t.dragDrop);
    setText('ui-pdf-hint', t.pdfHint);
    setText('ui-label-search', t.labelSearch);
    setText('ui-label-template', t.labelTemplate);
    setText('ui-btn-generate', t.btnGenerate);
    setText('ui-progress-title', t.progressTitle);
    setText('progress-status', t.progressStatusInit);
    setText('ui-wait-start', t.waitStart);
    setText('ui-result-title', t.resultTitle);
    setText('ui-dl-pptx', t.dlPptx);
    setText('ui-dl-pdf', t.dlPdf);
    setText('ui-dl-zip', t.dlZip);
    setText('ui-btn-restart', t.btnRestart);

    // Update template options
    setText('opt-company', t.optCompany);
    setText('opt-sales', t.optSales);
    setText('opt-uni', t.optUni);
    setText('opt-math', t.optMath);
    setText('opt-eng', t.optEng);
    setText('opt-traffic', t.optTraffic);
    
    setText('ui-label-html-preview', t.labelHtmlPreview);
    setText('ui-label-timeline', t.labelTimeline);
    setText('ui-timeline-empty', t.timelineEmpty);
    setText('ui-label-ppt-progress', t.labelPptProgress);
    setText('ui-btn-stop', t.btnStop);

    // Update language toggle styles
    if (currentLang === 'zh') {
        document.getElementById('lang-zh').classList.add('text-blue-600', 'bg-gray-100');
        document.getElementById('lang-zh').classList.remove('text-gray-900');
        document.getElementById('lang-en').classList.add('text-gray-900');
        document.getElementById('lang-en').classList.remove('text-blue-600', 'bg-gray-100');
    } else {
        document.getElementById('lang-en').classList.add('text-blue-600', 'bg-gray-100');
        document.getElementById('lang-en').classList.remove('text-gray-900');
        document.getElementById('lang-zh').classList.add('text-gray-900');
        document.getElementById('lang-zh').classList.remove('text-blue-600', 'bg-gray-100');
    }
}

document.getElementById('lang-zh').addEventListener('click', () => {
    currentLang = 'zh';
    updateUI();
});

document.getElementById('lang-en').addEventListener('click', () => {
    currentLang = 'en';
    updateUI();
});

const topicInput = document.getElementById('topic');
const pdfUpload = document.getElementById('pdf-upload');
const fileList = document.getElementById('file-list');
const enableSearch = document.getElementById('enable-search');
const templateSelect = document.getElementById('template');
const generateBtn = document.getElementById('generate-btn');
const formSection = document.getElementById('form-section');
const progressSection = document.getElementById('progress-section');
const resultSection = document.getElementById('result-section');
const statusText = document.getElementById('progress-status');
const restartBtn = document.getElementById('restart-btn');
const stopBtn = document.getElementById('stop-btn');
const journeySteps = document.getElementById('ui-journey-steps');

let uploadedFiles = [];
let currentEventSource = null;
let htmlPages = {};
let htmlCurrentPage = 0;
let currentStepId = null;
let pptPages = [];
let totalPptPages = 0;

const STAGES = [
    { id: 'initializing', icon: 'settings', titleKey: 'stepInitializing', descKey: 'stepInitializingDesc' },
    { id: 'indexing', icon: 'description', titleKey: 'stepIndexing', descKey: 'stepIndexingDesc' },
    { id: 'structuring', icon: 'schema', titleKey: 'stepStructuring', descKey: 'stepStructuringDesc' },
    { id: 'deepsearch', icon: 'manage_search', titleKey: 'stepDeepSearch', descKey: 'stepDeepSearchDesc' },
    { id: 'image_search', icon: 'image', titleKey: 'stepImageSearch', descKey: 'stepImageSearchDesc' },
    { id: 'html_generation', icon: 'web', titleKey: 'stepHtmlGeneration', descKey: 'stepHtmlGenerationDesc' },
    { id: 'exporting', icon: 'file_download', titleKey: 'stepExporting', descKey: 'stepExportingDesc' }
];

function initJourneyUI() {
    const t = translations[currentLang];
    journeySteps.innerHTML = '';
    
    // Add PPT Pages Progress Section at the top
    const pptProgressSection = document.createElement('div');
    pptProgressSection.id = 'ppt-progress-section';
    pptProgressSection.className = 'bg-gradient-to-r from-blue-50 to-purple-50 p-4 rounded-xl border border-blue-100 shadow-sm mb-4';
    pptProgressSection.innerHTML = `
        <div class="flex items-center justify-between mb-3">
            <h3 class="text-sm font-bold text-gray-800 flex items-center">
                <i class="material-icons text-blue-500 mr-1" style="font-size: 18px;">slideshow</i>
                <span id="ui-label-ppt-progress">${t.labelPptProgress}</span>
            </h3>
            <div class="flex items-center space-x-2">
                <span id="ppt-progress-text" class="text-xs font-medium text-gray-600">${t.pptProgressWait}</span>
                <div class="flex items-center space-x-1">
                    <span class="w-2 h-2 rounded-full bg-green-500"></span>
                    <span class="text-xs text-gray-500">${t.pptProgressComplete}</span>
                </div>
                <div class="flex items-center space-x-1">
                    <span class="w-2 h-2 rounded-full bg-blue-500 animate-pulse"></span>
                    <span class="text-xs text-gray-500">${t.pptProgressGenerating}</span>
                </div>
                <div class="flex items-center space-x-1">
                    <span class="w-2 h-2 rounded-full bg-gray-300"></span>
                    <span class="text-xs text-gray-500">${t.pptProgressPending}</span>
                </div>
            </div>
        </div>
        <div id="ppt-pages-grid" class="grid grid-cols-4 sm:grid-cols-6 md:grid-cols-8 lg:grid-cols-10 gap-2">
            <!-- PPT page indicators will be added here -->
        </div>
    `;
    journeySteps.appendChild(pptProgressSection);
    
    STAGES.forEach(stage => {
        const step = document.createElement('div');
        step.id = `step-${stage.id}`;
        step.className = 'journey-step pending';
        
        let detailsContent = `
            <div class="inner-timeline" id="timeline-${stage.id}">
                <!-- Detailed nodes will be injected here -->
            </div>
        `;
        
        if (stage.id === 'image_search') {
            detailsContent += `
                <!-- Image Gallery Section -->
                <div id="image-gallery-section" class="bg-white p-4 rounded-lg border border-gray-200 shadow-sm hidden mt-4 flex flex-col">
                    <div class="flex items-center justify-between mb-3">
                        <h3 class="text-sm font-bold text-gray-800 flex items-center">
                            <i class="material-icons text-blue-500 mr-1" style="font-size: 16px;">collections</i>
                            <span>搜集到的图片素材</span>
                        </h3>
                    </div>
                    <div id="image-gallery-grid" class="flex flex-col max-h-[400px] overflow-y-auto p-1">
                        <!-- Images will be added here, grouped by page -->
                    </div>
                </div>
            `;
        }
        
        if (stage.id === 'html_generation') {
            detailsContent += `
                <!-- HTML Preview Section -->
                <div id="html-preview-section" class="bg-white p-4 rounded-lg border border-gray-200 shadow-sm hidden mt-4 flex flex-col">
                    <div class="flex items-center justify-between mb-3">
                        <h3 id="ui-html-preview-title" class="text-sm font-bold text-gray-800 flex items-center">
                            <i class="material-icons text-purple-500 mr-1" style="font-size: 16px;">web</i>
                            <span id="ui-label-html-preview">${t.labelHtmlPreview}</span>
                            <span id="preview-header-info" class="ml-2 text-xs font-normal text-gray-500"></span>
                        </h3>
                        <div class="flex items-center space-x-1" id="html-pagination">
                            <button id="html-prev" class="p-1 hover:bg-gray-100 rounded disabled:opacity-30 disabled:cursor-not-allowed">
                                <i class="material-icons" style="font-size: 16px;">chevron_left</i>
                            </button>
                            <span id="html-page-info" class="text-xs font-medium text-gray-500">Slide 1 / 1</span>
                            <button id="html-next" class="p-1 hover:bg-gray-100 rounded disabled:opacity-30 disabled:cursor-not-allowed">
                                <i class="material-icons" style="font-size: 16px;">chevron_right</i>
                            </button>
                        </div>
                    </div>
                    <div id="html-preview-container" class="w-full overflow-hidden rounded-lg bg-gray-100 border border-gray-200 relative h-[400px]">
                        <!-- Sorted HTML previews will be added here -->
                    </div>
                </div>
            `;
        }
        
        step.innerHTML = `
            <div class="journey-step-header" data-stage="${stage.id}">
                <div class="journey-icon-wrapper">
                    <i class="material-icons">${stage.icon}</i>
                    <div class="spinner-ring hidden"></div>
                </div>
                <div class="journey-step-info">
                    <div class="journey-step-title">${t[stage.titleKey]}</div>
                    <div class="journey-step-desc">${t[stage.descKey]}</div>
                </div>
                <i class="material-icons journey-chevron">expand_more</i>
            </div>
            <div class="journey-details" id="details-${stage.id}">
                ${detailsContent}
            </div>
        `;
        
        // Add click listener
        step.querySelector('.journey-step-header').addEventListener('click', () => {
            toggleStep(stage.id);
        });
        
        journeySteps.appendChild(step);
        
        // Bind HTML pagination events for html_generation stage
        if (stage.id === 'html_generation') {
            const htmlPrev = document.getElementById('html-prev');
            const htmlNext = document.getElementById('html-next');
            if (htmlPrev) {
                htmlPrev.addEventListener('click', () => {
                    if (htmlCurrentPage > 0) {
                        htmlCurrentPage--;
                        renderHtmlPreview();
                    }
                });
            }
            if (htmlNext) {
                htmlNext.addEventListener('click', () => {
                    const sortedIndices = Object.keys(htmlPages)
                        .map(Number)
                        .filter(n => !isNaN(n))
                        .sort((a, b) => a - b);
                    if (htmlCurrentPage < sortedIndices.length - 1) {
                        htmlCurrentPage++;
                        renderHtmlPreview();
                    }
                });
            }
        }
    });
    currentStepId = null;
}

function toggleStep(stageId) {
    const step = document.getElementById(`step-${stageId}`);
    if (step) {
        step.classList.toggle('expanded');
    }
}

function initPptPages(totalPages, pagesInfo = []) {
    // Keep track of existing statuses to avoid wiping progress
    const existingStatuses = {};
    pptPages.forEach(p => {
        existingStatuses[p.index] = { status: p.status, step: p.step };
    });

    totalPptPages = totalPages;
    pptPages = [];
    const grid = document.getElementById('ppt-pages-grid');
    if (!grid) return;
    
    grid.innerHTML = '';
    for (let i = 0; i < totalPages; i++) {
        const title = pagesInfo[i] ? pagesInfo[i].title : '';
        const type = pagesInfo[i] ? pagesInfo[i].type : '';
        
        // Restore status if we already had it
        const status = (existingStatuses[i] && existingStatuses[i].status) ? existingStatuses[i].status : 'pending';
        const step = (existingStatuses[i] && existingStatuses[i].step) ? existingStatuses[i].step : '';
        
        pptPages.push({ index: i, status: status, title: title, type: type, step: step });
        
        const pageIndicator = document.createElement('div');
        pageIndicator.id = `ppt-page-${i}`;
        // Re-use updatePptPageStatus logic to render correctly
        grid.appendChild(pageIndicator);
        updatePptPageStatus(i, status, title, type, step);
    }
    
    updatePptProgressText();
}

function updatePptPageStatus(index, status, title = '', type = '', step = '') {
    if (index < 0) return;
    
    // Ensure pptPages is large enough and totalPptPages is updated
    if (index >= totalPptPages) {
        totalPptPages = index + 1;
    }
    
    while (pptPages.length <= index) {
        pptPages.push({ index: pptPages.length, status: 'pending', title: '', type: '' });
    }
    
    pptPages[index].status = status;
    if (title) pptPages[index].title = title;
    if (type) pptPages[index].type = type;
    if (step) pptPages[index].step = step;
    
    const grid = document.getElementById('ppt-pages-grid');
    if (!grid) return;

    let indicator = document.getElementById(`ppt-page-${index}`);
    if (!indicator) {
        // If it doesn't exist yet, create it (handles dynamic growth)
        indicator = document.createElement('div');
        indicator.id = `ppt-page-${index}`;
        grid.appendChild(indicator);
    }
    
    indicator.className = `ppt-page-indicator ${status}`;
    
    const t = translations[currentLang];
    let stepLabel = '';
    let iconName = 'hourglass_empty';
    
    if (status === 'completed') {
        iconName = 'check_circle';
        stepLabel = t.pptProgressComplete;
    } else if (status === 'generating') {
        iconName = 'sync';
        if (step === 'researching') stepLabel = t.pptProgressStepResearching;
        else if (step === 'searching_images') stepLabel = t.pptProgressStepSearching;
        else if (step === 'waiting_html') stepLabel = t.pptProgressStepWaiting;
        else if (step === 'generating_html') stepLabel = t.pptProgressStepHtml;
        else stepLabel = t.pptProgressGenerating;
    } else {
        stepLabel = t.pptProgressPending;
    }

    const displayTitle = pptPages[index].title || `页面 ${index + 1}`;
    indicator.title = `${displayTitle} (${pptPages[index].type || '...'}) - ${stepLabel}`;
    
    indicator.innerHTML = `
        <div class="ppt-page-number">${index + 1}</div>
        <div class="ppt-page-status">
            <i class="material-icons" style="font-size: 12px;">${iconName}</i>
        </div>
        ${status === 'generating' ? `<div class="ppt-page-step-tag">${stepLabel}</div>` : ''}
    `;
    
    updatePptProgressText();
}

function updatePptProgressText() {
    const progressText = document.getElementById('ppt-progress-text');
    if (!progressText) return;
    
    const completed = pptPages.filter(p => p.status === 'completed').length;
    const generating = pptPages.filter(p => p.status === 'generating').length;
    const pending = pptPages.filter(p => p.status === 'pending').length;
    
    if (totalPptPages === 0) {
        progressText.textContent = '等待开始...';
    } else if (completed === totalPptPages) {
        progressText.textContent = `全部完成 (${totalPptPages}/${totalPptPages})`;
    } else {
        progressText.textContent = `已完成 ${completed}/${totalPptPages}，生成中 ${generating}，待生成 ${pending}`;
    }
}

function addInnerNode(stageId, label, content, type = 'process') {
    const timeline = document.getElementById(`timeline-${stageId}`);
    if (!timeline) return;

    const node = document.createElement('div');
    node.className = 'inner-node active';
    
    let icon = 'settings';
    if (type === 'input') icon = 'login';
    else if (type === 'output') icon = 'auto_awesome';
    
    node.innerHTML = `
        <div class="node-card">
            <div class="node-label label-${type}">
                <i class="material-icons" style="font-size: 14px;">${icon}</i>
                ${label}
            </div>
            <div class="node-content">${content}</div>
        </div>
    `;
    
    // Mark previous nodes as completed
    const prevNodes = timeline.querySelectorAll('.inner-node.active');
    prevNodes.forEach(n => {
        n.classList.remove('active');
        n.classList.add('completed');
    });
    
    timeline.appendChild(node);
    
    // Auto-expand the step if it's the first node
    const step = document.getElementById(`step-${stageId}`);
    if (step && !step.classList.contains('expanded')) {
        step.classList.add('expanded');
    }
}

function updateStepStatus(stageId, status, result = null, immediate = false) {
    const step = document.getElementById(`step-${stageId}`);
    if (!step) return;

    const spinner = step.querySelector('.spinner-ring');
    const icon = step.querySelector('.journey-icon-wrapper i');

    // Define parallel stages that can stay active together
    const parallelStages = ['deepsearch', 'image_search', 'html_generation'];

    if (status === 'active') {
        const activeIdx = STAGES.indexOf(STAGES.find(x => x.id === stageId));
        
        // Update currentStepId 
        currentStepId = stageId;

        // Update other stages
        STAGES.forEach(s => {
            const sStep = document.getElementById(`step-${s.id}`);
            if (!sStep) return;

            const sIdx = STAGES.indexOf(s);
            if (s.id !== stageId) {
                // If this stage is BEFORE the current active stage
                if (sIdx < activeIdx) {
                    // Only mark as completed if it's NOT a parallel stage OR if the current stage is AFTER all parallel stages
                    const isCurrentParallel = parallelStages.includes(stageId);
                    const isSParallel = parallelStages.includes(s.id);
                    
                    if (!isSParallel || (isSParallel && !isCurrentParallel && activeIdx > STAGES.indexOf(STAGES.find(x => x.id === 'html_generation')))) {
                        sStep.classList.remove('active', 'pending');
                        sStep.classList.add('completed');
                        const sIcon = sStep.querySelector('.journey-icon-wrapper i');
                        if (sIcon) {
                            sIcon.textContent = 'check';
                            sIcon.style.opacity = '1';
                        }
                        const sSpinner = sStep.querySelector('.spinner-ring');
                        if (sSpinner) sSpinner.classList.add('hidden');
                    }
                }
            }
        });
        
        const activate = () => {
            // Re-check if the status hasn't changed to completed in the meantime
            if (step.classList.contains('completed')) return;
            
            step.classList.remove('pending');
            step.classList.add('active');
            
            spinner.classList.remove('hidden');
            icon.style.opacity = '0'; 
        };

        if (immediate) {
            activate();
        } else {
            // Using a very small delay to allow DOM updates, but check state
            setTimeout(activate, 10);
        }
    } else if (status === 'completed') {
        // Also ensure all previous stages are completed
        const compIdx = STAGES.indexOf(STAGES.find(x => x.id === stageId));
        STAGES.forEach((s, idx) => {
            if (idx <= compIdx) {
                const sStep = document.getElementById(`step-${s.id}`);
                if (sStep) {
                    sStep.classList.remove('active', 'pending');
                    sStep.classList.add('completed');
                    const sSpinner = sStep.querySelector('.spinner-ring');
                    if (sSpinner) sSpinner.classList.add('hidden');
                    const sIcon = sStep.querySelector('.journey-icon-wrapper i');
                    if (sIcon) {
                        sIcon.textContent = 'check';
                        sIcon.style.opacity = '1';
                    }
                }
            }
        });
    }
}

function appendLog(message, type = 'info', results = null, immediate = false) {
    // Handle both string and object logs
    let logContent = message;
    let logResults = results;
    
    if (typeof message === 'object' && message !== null) {
        logContent = message.content;
        logResults = message.results || null;
    }

    // Filter out technical prompts or extremely long content
    if (typeof logContent === 'string') {
        if (logContent.includes('====================') || 
            logContent.includes('PROMPT FOR') || 
            logContent.startsWith('[SYSTEM]:') || 
            logContent.startsWith('[USER]:') ||
            logContent.length > 500) {
            return;
        }
    }

    // Technical log to Journey Node mapping
    let targetStage = null;
    let nodeLabel = "执行过程";
    let nodeType = "process";
    let nodeContent = logContent;

    if (logContent.includes('Initializing') || logContent.includes('Preparing')) {
        targetStage = 'initializing';
        nodeLabel = "环境准备";
    } else if (logContent.includes('Node 1') || logContent.includes('search_outline_node') || logContent.includes('Generating outline')) {
        targetStage = 'structuring';
        if (logContent.includes('Starting') || logContent.includes('Generating outline')) {
            nodeLabel = "大纲规划";
            nodeType = "input";
        } else if (logContent.includes('Retrieving relevant content from PDFs') || logContent.includes('Searching text in region')) {
            nodeLabel = "检索参考";
            nodeType = "input";
        } else if (logResults) {
            nodeLabel = "规划产出";
            nodeType = "output";
            nodeContent = `生成章节: ${logResults.join(', ')}`;
        }
    } else if (logContent.includes('Node 2') || logContent.includes('chapter_content_node') || logContent.includes('Researching content')) {
        targetStage = 'deepsearch';
        if (logContent.includes('Retrieving') || logContent.includes('Focus') || logContent.includes('Searching vector database') || logContent.includes('Found relevant PDF chunks')) {
            nodeLabel = "章节检索";
            nodeType = "input";
        } else if (logResults) {
            nodeLabel = "挖掘结果";
            nodeType = "output";
            nodeContent = `获取参考来源: ${logResults.join(', ')}`;
        } else {
            nodeLabel = "内容深度挖掘";
        }
    } else if (logContent.includes('Processing PDF') || logContent.includes('Adding PDF') || logContent.includes('Indexing PDF') || logContent.includes('Split') || logContent.includes('Inserted')) {
        targetStage = 'indexing';
        if (logContent.includes('Split') || logContent.includes('Inserted')) {
            nodeLabel = "索引进度";
            nodeType = "process";
        } else if (logResults) {
            nodeLabel = "索引结果";
            nodeType = "output";
            nodeContent = `已成功索引文件: ${logResults.join(', ')}`;
        } else {
            nodeLabel = "解析进度";
        }
    } else if (logContent.includes('Node 3+4') || logContent.includes('Parallel Image Search & HTML Generation')) {
        // Parallel node execution - we want to show activity in both stages
        targetStage = 'image_search'; 
        nodeLabel = "并行生成";
        // Also activate html_generation
        updateStepStatus('html_generation', 'active', null, immediate);
    } else if (logContent.includes('Node 3') || logContent.includes('image_search_node') || logContent.includes('Searching images') || logContent.includes('searching_images')) {
        targetStage = 'image_search';
        if (logContent.includes('Searching images')) {
            nodeLabel = "素材搜索";
            nodeType = "input";
        } else if (logResults) {
            nodeLabel = "搜索完成";
            nodeType = "output";
            nodeContent = `已获取高清图片: ${logResults.length} 张`;
        }
    } else if (logContent.includes('Node 4') || logContent.includes('html_generation_node') || logContent.includes('Generating HTML') || logContent.includes('generating_html')) {
        targetStage = 'html_generation';
        if (logContent.includes('Generating HTML')) {
            nodeLabel = "页面生成";
            nodeType = "input";
        } else if (logResults) {
            nodeLabel = "渲染完成";
            nodeType = "output";
            nodeContent = `已生成 HTML 幻灯片: ${logResults.join(', ')}`;
        }
    } else if (logContent.includes('Node 5') || logContent.includes('pdf_synthesis_node') || logContent.includes('Synthesizing PDF')) {
        targetStage = 'exporting';
        nodeLabel = "PDF 合成";
        if (logContent.includes('Synthesizing')) nodeType = "input";
    } else if (logContent.includes('Node 6') || logContent.includes('html_to_pptx_node') || logContent.includes('Converting to PPTX')) {
        targetStage = 'exporting';
        nodeLabel = "PPTX 转换";
        if (logContent.includes('Converting')) nodeType = "input";
    }

    // 处理节点完成状态
    if (logContent.includes('Node 2 Completed')) {
        updateStepStatus('deepsearch', 'completed');
    } else if (logContent.includes('Node 3+4 Completed')) {
        updateStepStatus('image_search', 'completed');
        updateStepStatus('html_generation', 'completed');
    } else if (logContent.includes('Node 5 Completed')) {
        addInnerNode('exporting', "PDF 合成完成", "PDF 文件已生成", 'output');
    } else if (logContent.includes('Node 6 Completed')) {
        addInnerNode('exporting', "PPTX 转换完成", "PPTX 文件已生成", 'output');
        updateStepStatus('exporting', 'completed');
    }

    if (targetStage) {
        updateStepStatus(targetStage, 'active', null, immediate);
        addInnerNode(targetStage, nodeLabel, nodeContent, nodeType);
    }
}

// File Selection Handling
pdfUpload.addEventListener('change', (e) => {
    const files = Array.from(e.target.files);
    uploadedFiles = files;
    const t = translations[currentLang];
    if (files.length > 0) {
        fileList.textContent = `${t.selected}: ${files.map(f => f.name).join(', ')}`;
    } else {
        fileList.textContent = '';
    }
});

// Drop Zone Handling
const dropZone = document.getElementById('drop-zone');
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, preventDefaults, false);
});
function preventDefaults (e) {
    e.preventDefault();
    e.stopPropagation();
}
function highlight(e) {
    dropZone.classList.add('border-blue-400');
}
function unhighlight(e) {
    dropZone.classList.remove('border-blue-400');
}
['dragenter', 'dragover'].forEach(eventName => {
    dropZone.addEventListener(eventName, highlight, false);
});
['dragleave', 'drop'].forEach(eventName => {
    dropZone.addEventListener(eventName, unhighlight, false);
});
dropZone.addEventListener('drop', (e) => {
    const dt = e.dataTransfer;
    const files = Array.from(dt.files).filter(f => f.type === 'application/pdf');
    uploadedFiles = files;
    const t = translations[currentLang];
    if (files.length > 0) {
        fileList.textContent = `${t.selected}: ${files.map(f => f.name).join(', ')}`;
    }
});

function renderHtmlPreview() {
    const container = document.getElementById('html-preview-container');
    const placeholder = document.getElementById('preview-placeholder');
    
    // Convert keys to numbers and filter out any NaN
    const sortedIndices = Object.keys(htmlPages)
        .map(Number)
        .filter(n => !isNaN(n))
        .sort((a, b) => a - b);
        
    if (sortedIndices.length === 0) {
        if (placeholder) placeholder.style.display = 'block';
        container.innerHTML = '';
        return;
    }

    if (placeholder) placeholder.style.display = 'none';
    container.innerHTML = '';

    // Ensure current page is within bounds
    if (htmlCurrentPage >= sortedIndices.length) htmlCurrentPage = sortedIndices.length - 1;
    if (htmlCurrentPage < 0) htmlCurrentPage = 0;

    const pageIdx = sortedIndices[htmlCurrentPage];
    const pageData = htmlPages[pageIdx];

    if (!pageData) {
        if (placeholder) {
            placeholder.style.display = 'block';
            placeholder.textContent = `Slide ${pageIdx} not found`;
        }
        return;
    }
    
    const html = typeof pageData === 'string' ? pageData : pageData.content;
    
    // Show page title if available
    const previewHeader = document.querySelector('#preview-header-info');
    if (previewHeader && typeof pageData !== 'string' && pageData.title) {
        previewHeader.textContent = `${pageData.title} (${pageData.type || 'Content'})`;
    }

    const slideContainer = document.createElement('div');
    slideContainer.className = 'w-full h-full relative flex flex-col';
    
    const previewWrapper = document.createElement('div');
    previewWrapper.className = 'preview-wrapper flex-grow bg-white';
    
    const iframe = document.createElement('iframe');
    iframe.className = 'preview-content absolute';
    iframe.width = "1280";
    iframe.height = "720";
    iframe.style.border = 'none';
    iframe.srcdoc = html;
    iframe.setAttribute('scrolling', 'no');
    
    previewWrapper.appendChild(iframe);
    slideContainer.appendChild(previewWrapper);
    container.appendChild(slideContainer);

    // Calculate scale to fit container
    function updateScale() {
        const wrapperWidth = previewWrapper.offsetWidth;
        const wrapperHeight = previewWrapper.offsetHeight;
        if (wrapperWidth === 0 || wrapperHeight === 0) return;
        
        // Target content size is 1280x720
        // Use a slightly smaller ratio to ensure padding/borders don't cause overflow
        const scale = Math.min((wrapperWidth - 20) / 1280, (wrapperHeight - 20) / 720);
        
        // Use 0,0 as origin and calculate offsets manually for more reliable centering
        iframe.style.position = 'absolute';
        iframe.style.transformOrigin = '0 0';
        const offsetX = (wrapperWidth - 1280 * scale) / 2;
        const offsetY = (wrapperHeight - 720 * scale) / 2;
        
        iframe.style.left = '0';
        iframe.style.top = '0';
        iframe.style.margin = '0';
        iframe.style.transform = `translate(${offsetX}px, ${offsetY}px) scale(${scale})`;
    }

    // Observer for resize
    const ro = new ResizeObserver(() => updateScale());
    ro.observe(previewWrapper);
    
    // Initial scale
    setTimeout(updateScale, 50);

    // Update pagination UI
    const totalPages = sortedIndices.length;
    const lastIndex = sortedIndices[sortedIndices.length - 1];
    const htmlPageInfo = document.getElementById('html-page-info');
    if (htmlPageInfo) {
        htmlPageInfo.textContent = `Slide ${pageIdx} / ${lastIndex}`;
    }
    const htmlPrev = document.getElementById('html-prev');
    if (htmlPrev) {
        htmlPrev.disabled = htmlCurrentPage === 0;
    }
    const htmlNext = document.getElementById('html-next');
    if (htmlNext) {
        htmlNext.disabled = htmlCurrentPage >= totalPages - 1;
    }
}

function updateHtmlPreview(index, html, title = '', type = '') {
    // Force index to be a number
    const numIndex = parseInt(index);
    if (isNaN(numIndex)) {
        console.error("Invalid slide index received:", index);
        return;
    }

    const section = document.getElementById('html-preview-section');
    if (section) {
        section.classList.remove('hidden');
    }
    htmlPages[numIndex] = html;
    
    // Also add to timeline as an inner node for better tracking
    const displayTitle = title || `页面 ${numIndex + 1}`;
    addInnerNode('html_generation', `预览生成: ${displayTitle}`, `HTML 页面生成完成 (${type})`, 'output');
    
    // When a new page arrives, if we were at the end, jump to it
    const sortedIndices = Object.keys(htmlPages)
        .map(Number)
        .filter(n => !isNaN(n))
        .sort((a, b) => a - b);
        
    if (htmlCurrentPage === Math.max(0, sortedIndices.length - 2)) {
        htmlCurrentPage = sortedIndices.length - 1;
    }
    renderHtmlPreview();
}

function addHdImage(url, pageIndex, title = '', type = '') {
    const section = document.getElementById('image-gallery-section');
    const grid = document.getElementById('image-gallery-grid');
    if (!section || !grid) return;

    section.classList.remove('hidden');

    const imgWrapper = document.createElement('div');
    imgWrapper.className = 'group relative aspect-video bg-gray-100 rounded-lg overflow-hidden border border-gray-200 hover:border-blue-400 transition-all cursor-pointer';
    
    const displayTitle = title || `页面 ${pageIndex + 1}`;
    imgWrapper.title = `${displayTitle} (${type || '素材'})`;

    imgWrapper.innerHTML = `
        <img src="${url}" class="w-full h-full object-cover" loading="lazy" onerror="this.src='https://via.placeholder.com/300x200?text=Image+Load+Failed'">
        <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-40 transition-all flex items-center justify-center">
            <div class="opacity-0 group-hover:opacity-100 text-white text-[10px] font-medium px-2 py-1 bg-black bg-opacity-50 rounded">
                ${displayTitle}
            </div>
        </div>
        <a href="${url}" target="_blank" class="absolute top-1 right-1 p-1 bg-white bg-opacity-80 rounded-full shadow-sm opacity-0 group-hover:opacity-100 transition-all hover:bg-white">
            <i class="material-icons text-gray-700" style="font-size: 14px;">open_in_new</i>
        </a>
    `;

    // 移除冗余的时间轴日志，保持界面清爽
    // addInnerNode('image_search', `获取素材: ${displayTitle}`, `成功匹配高清图片`, 'output');

    // 如果没有为该页面创建特定的容器，创建一个
    let pageContainer = document.getElementById(`page-images-${pageIndex}`);
    if (!pageContainer) {
        pageContainer = document.createElement('div');
        pageContainer.id = `page-images-${pageIndex}`;
        pageContainer.className = 'mb-4';
        
        const pageHeader = document.createElement('h4');
        pageHeader.className = 'text-xs font-bold text-gray-500 mb-2 border-b border-gray-100 pb-1';
        pageHeader.textContent = `第 ${pageIndex + 1} 页: ${title || '未命名'} (${type || '页面'})`;
        
        pageContainer.appendChild(pageHeader);
        
        const pageImagesGrid = document.createElement('div');
        pageImagesGrid.className = 'grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3';
        pageContainer.appendChild(pageImagesGrid);
        
        grid.appendChild(pageContainer);
    }
    
    // 将图片添加到对应页面的网格中
    const pageImagesGrid = pageContainer.querySelector('div');
    pageImagesGrid.appendChild(imgWrapper);
    
    // Auto-scroll to bottom of grid
    grid.scrollTop = grid.scrollHeight;
}

function handleSseMessage(data, t) {
    if (data.type === 'log') {
        appendLog(data.content, 'info', data.results);
    } else if (data.type === 'ppt_init') {
        // 初始化 PPT 页面进度
        initPptPages(data.total, data.pages);
    } else if (data.type === 'ppt_page_status') {
        // 更新具体页面的细分步骤状态
        updatePptPageStatus(data.index, data.status, data.title, data.type, data.step);
        
        // 根据细分步骤同步激活时间轴节点
        if (data.step === 'searching_images') {
            updateStepStatus('image_search', 'active');
        } else if (data.step === 'generating_html') {
            updateStepStatus('html_generation', 'active');
        }
    } else if (data.type === 'hd_image') {
        // 关联到具体 PPT 页面
        let imgUrl = data.content || data.url;
        if (imgUrl) {
             // 确保“搜索高清图片素材”节点处于激活状态
             updateStepStatus('image_search', 'active');
             
             addHdImage(imgUrl, data.page_index, data.page_title, data.page_type);
             // 如果该页面还没完成 HTML 生成，标记为正在生成（匹配素材中）
             const currentPage = pptPages[data.page_index];
             if (currentPage && currentPage.status !== 'completed') {
                 updatePptPageStatus(data.page_index, 'generating', data.page_title, data.page_type, 'searching_images');
             }
        }
    } else if (data.type === 'html_preview') {
        // 更新 PPT 页面进度为已完成
        updatePptPageStatus(data.index, 'completed', data.page_title, data.page_type);
        updateHtmlPreview(data.index, data.content, data.page_title, data.page_type);
    } else if (data.type === 'complete') {
        // 只有在导出完成时才显示结果（防止预览页面还在生成时就显示下载按钮）
        updateStepStatus('exporting', 'completed');
        appendLog(t.completeMsg);
        statusText.textContent = t.nodeComplete;
        document.querySelector('.dot-flashing').classList.add('hidden');
        stopBtn.classList.add('hidden');
        if (currentEventSource) currentEventSource.close();
        
        // 延迟显示结果，确保 UI 状态已同步
        setTimeout(() => {
            showResults(data.result);
        }, 500);
        
        localStorage.removeItem('active_task');
        return true; // isCompleted
    } else if (data.type === 'error') {
        appendLog(`❌ ${t.nodeError}: ${data.content}`);
        statusText.textContent = t.nodeError;
        document.querySelector('.dot-flashing').classList.add('hidden');
        stopBtn.classList.add('hidden');
        if (currentEventSource) currentEventSource.close();
        generateBtn.disabled = false;
        localStorage.removeItem('active_task');
        return true; // isCompleted
    }
    return false; // not completed
}

async function startGeneration() {
    const topic = topicInput.value.trim();
    const t = translations[currentLang];
    if (!topic) {
        alert(t.alertTopic);
        return;
    }

    // UI Switch
    generateBtn.disabled = true;
    initJourneyUI();
    updateStepStatus('initializing', 'active');
    progressSection.classList.remove('hidden');
    document.getElementById('ui-progress-title').textContent = t.progressTitle;
    document.querySelector('.dot-flashing').classList.remove('hidden');
    stopBtn.classList.remove('hidden');
    resultSection.classList.add('hidden');
    
    // Save task to localStorage for recovery on refresh
    const taskData = {
        topic: topic,
        template: templateSelect.value,
        enable_search: enableSearch.checked,
        language: currentLang
    };
    localStorage.setItem('active_task', JSON.stringify(taskData));

    try {
        // 1. Upload PDFs first if any
        const pdfPaths = [];
        if (uploadedFiles.length > 0) {
            for (const file of uploadedFiles) {
                const formData = new FormData();
                formData.append('file', file);
                const uploadResp = await fetch('/upload_pdf', { method: 'POST', body: formData });
                const uploadResult = await uploadResp.json();
                if (uploadResult.pdf_path) {
                    pdfPaths.push(uploadResult.pdf_path);
                    appendLog(`${t.uploadSuccess}: ${file.name}`);
                }
            }
        }

        // 2. Start Generation with SSE
        const params = new URLSearchParams();
        params.append('topic', topic);
        params.append('template', templateSelect.value);
        params.append('enable_search', enableSearch.checked);
        params.append('language', currentLang); // Pass language to backend
        pdfPaths.forEach(path => params.append('pdf_paths', path));

        currentEventSource = new EventSource(`/stream_generate_ppt?${params.toString()}`);
        
        let isCompleted = false;

        currentEventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            const completed = handleSseMessage(data, translations[currentLang]);
            if (completed) isCompleted = true;
        };

        currentEventSource.onerror = (err) => {
            if (!isCompleted) {
                // Only re-enable button if it was a genuine error that stopped the stream, 
                // not just a closed connection after completion
                console.error('SSE Error:', err);
                // Don't show connection error immediately, as it might be a temporary hiccup or end of stream
                if (currentEventSource.readyState === EventSource.CLOSED) {
                     appendLog(t.connError);
                     generateBtn.disabled = false;
                }
            }
            currentEventSource.close();
        };

    } catch (error) {
        appendLog(`❌ 发生异常: ${error.message}`);
        generateBtn.disabled = false;
    }
}

function showResults(result) {
    const topic = topicInput.value.trim();
    resultSection.classList.remove('hidden');
    
    const pptxLink = document.getElementById('download-pptx');
    const pdfLink = document.getElementById('download-pdf');
    const zipLink = document.getElementById('download-zip');

    if (result.pptx_path) {
        pptxLink.href = `/download?path=${encodeURIComponent(result.pptx_path)}`;
    } else {
        pptxLink.href = `/download?topic=${encodeURIComponent(topic)}&type=pptx`;
    }

    if (result.pdf_path) {
        pdfLink.href = `/download?path=${encodeURIComponent(result.pdf_path)}`;
    } else {
        pdfLink.href = `/download?topic=${encodeURIComponent(topic)}&type=pdf`;
    }

    if (result.output_dir) {
        zipLink.href = `/download_zip?dir=${encodeURIComponent(result.output_dir)}`;
    } else {
        zipLink.href = `/download_zip?topic=${encodeURIComponent(topic)}`;
    }

    generateBtn.disabled = false;
}

generateBtn.addEventListener('click', startGeneration);

stopBtn.addEventListener('click', async () => {
    const topic = topicInput.value.trim();
    if (!topic || !currentEventSource) return;
    
    try {
        // UI feedback for stopping immediately
        const t = translations[currentLang];
        document.getElementById('ui-progress-title').textContent = t.stopMsg;
        document.querySelector('.dot-flashing').classList.add('hidden');
        statusText.textContent = t.nodeComplete;
        stopBtn.classList.add('hidden');
        
        // Stop timeline animations
        STAGES.forEach(stage => {
            const step = document.getElementById(`step-${stage.id}`);
            if (step) {
                const spinner = step.querySelector('.spinner-ring');
                const icon = step.querySelector('.journey-icon-wrapper i');
                if (spinner) spinner.classList.add('hidden');
                if (icon) {
                    icon.style.opacity = '1';
                    if (!step.classList.contains('completed')) {
                        icon.textContent = stage.icon;
                    }
                }
                step.classList.remove('active');
            }
        });

        const resp = await fetch('/stop_generation', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ topic: topic })
        });
        const result = await resp.json();
        appendLog(`🛑 ${result.message}`);

        if (currentEventSource) {
            currentEventSource.close();
            currentEventSource = null;
        }
        generateBtn.disabled = false;
        localStorage.removeItem('active_task');
    } catch (error) {
        appendLog(`❌ 停止失败: ${error.message}`);
        generateBtn.disabled = false;
    }
});

restartBtn.addEventListener('click', () => {
    progressSection.classList.add('hidden');
    const imageGallerySection = document.getElementById('image-gallery-section');
    if (imageGallerySection) {
        imageGallerySection.classList.add('hidden');
    }
    const imageGalleryGrid = document.getElementById('image-gallery-grid');
    if (imageGalleryGrid) {
        imageGalleryGrid.innerHTML = '';
    }
    const htmlSection = document.getElementById('html-preview-section');
    if (htmlSection) {
        htmlSection.classList.add('hidden');
    }
    const htmlContainer = document.getElementById('html-preview-container');
    if (htmlContainer) {
        htmlContainer.innerHTML = '';
    }
    initJourneyUI();
    htmlPages = {};
    topicInput.value = '';
    fileList.textContent = '';
    uploadedFiles = [];
    htmlCurrentPage = 0;
    localStorage.removeItem('active_task');
});

async function restoreTask() {
    const savedTask = localStorage.getItem('active_task');
    
    if (!savedTask) return;

    const taskData = JSON.parse(savedTask);
    const topic = taskData.topic;
    const t = translations[currentLang];

    // Update UI to reflect ongoing task
    topicInput.value = topic;
    templateSelect.value = taskData.template;
    enableSearch.checked = taskData.enable_search;
    generateBtn.disabled = true;
    initJourneyUI();
    progressSection.classList.remove('hidden');

    try {
        const resp = await fetch(`/get_task_status?topic=${encodeURIComponent(topic)}`);
        const data = await resp.json();

        if (data.status === 'not_found') {
            localStorage.removeItem('active_task');
            generateBtn.disabled = false;
            progressSection.classList.add('hidden');
            return;
        }

        // Restore logs
        if (data.logs) {
            data.logs.forEach(log => {
                if (typeof log === 'string') {
                    appendLog(log, 'info', null, true);
                } else if (log.type === 'log') {
                    appendLog(log.content, 'info', log.results, true);
                }
            });
        }

        // Restore PPT init info
        if (data.ppt_init) {
            initPptPages(data.ppt_init.total, data.ppt_init.pages);
        }

        // Restore images
        if (data.images) {
            data.images.forEach(img => {
                if (typeof img === 'string') {
                    addHdImage(img);
                } else {
                    addHdImage(img.url, img.page_index, img.page_title, img.page_type);
                    // Update indicator status if restored
                    if (img.page_index !== undefined) {
                         const currentPage = pptPages[img.page_index];
                         if (currentPage && currentPage.status !== 'completed') {
                             updatePptPageStatus(img.page_index, 'generating', img.page_title, img.page_type);
                         }
                    }
                }
            });
        }

        // Restore previews
        if (data.previews && data.previews.length > 0) {
            data.previews.forEach(p => {
                updatePptPageStatus(p.index, 'completed', p.page_title, p.page_type);
                updateHtmlPreview(p.index, p.content, p.page_title, p.page_type);
            });
        }

        if (data.status === 'running') {
            // Reconnect SSE
            const params = new URLSearchParams();
            params.append('topic', topic);
            params.append('template', taskData.template);
            params.append('enable_search', taskData.enable_search);
            params.append('language', taskData.language);
            
            currentEventSource = new EventSource(`/stream_generate_ppt?${params.toString()}`);
            
            let isCompleted = false;
            currentEventSource.onmessage = (event) => {
                const sseData = JSON.parse(event.data);
                const completed = handleSseMessage(sseData, translations[currentLang]);
                if (completed) isCompleted = true;
            };

            currentEventSource.onerror = (err) => {
                if (!isCompleted) {
                    console.error('SSE Reconnect Error:', err);
                    appendLog(t.connError);
                    generateBtn.disabled = false;
                }
                currentEventSource.close();
            };
        } else if (data.status === 'completed' && data.result) {
            showResults(data.result);
            updateStepStatus('exporting', 'completed');
            localStorage.removeItem('active_task');
        }
    } catch (error) {
        console.error('Restore Error:', error);
        appendLog(`❌ 恢复任务失败: ${error.message}`);
        generateBtn.disabled = false;
    }
}

// Initialize on load
window.addEventListener('load', () => {
    updateUI();
    restoreTask();
});
