/* ── Tab switching ──────────────────────────── */
function switchTab(index) {
document.querySelectorAll('.tab-btn').forEach((b, i) => {
    b.classList.toggle('active', i === index);
});
document.querySelectorAll('.tab-panel').forEach((p, i) => {
    p.classList.toggle('active', i === index);
});
}

/* ── Upload handler ─────────────────────────── */
function handleUpload(e) {
const file = e.target.files[0];
if (!file) return;

const preview = document.getElementById('uploadPreview');
const icon    = document.getElementById('dropzoneIcon');
const text    = document.getElementById('dropzoneText');

const url = URL.createObjectURL(file);
preview.src = url;
preview.style.display = 'block';
icon.style.display    = 'none';
text.style.display    = 'none';
}

/* Drag-over styling */
const dz = document.getElementById('dropzone');
dz.addEventListener('dragover',  e => { e.preventDefault(); dz.classList.add('drag-over'); });
dz.addEventListener('dragleave', ()  => dz.classList.remove('drag-over'));
dz.addEventListener('drop',      e => { e.preventDefault(); dz.classList.remove('drag-over'); });

/* ── Detection call ─────────────────────────── */
async function runDetection() {

    const btn        = document.getElementById('detectBtn');
    const btnText    = document.getElementById('detectBtnText');
    const statusText = document.getElementById('statusText');

    btn.disabled = true;

    btnText.innerHTML =
        '<span class="spinner"></span> Processing…';

    statusText.className =
        'status-text loading';

    statusText.textContent =
        'Running detection pipeline';

    try {

        const fileInput =
            document.getElementById('imageUpload');

        const formData = new FormData();

        // ===== IMAGE OR DEFAULT =====

        if (fileInput.files.length > 0) {

            formData.append(
                'image',
                fileInput.files[0]
            );

        } else {

            formData.append(
                'use_default',
                'true'
            );
        }

        // ===== API REQUEST =====

        const response = await fetch(
            '/api/detect-plate',
            {
                method: 'POST',
                body: formData
            }
        );

        // ===== HANDLE HTTP ERRORS =====

        if (!response.ok) {

            const errorText =
                await response.text();

            throw new Error(
                `Server error: ${response.status} ${errorText}`
            );
        }

        // ===== PARSE RESPONSE =====

        const data = await response.json();

        // ===== HANDLE AI FAILURES =====

        if (!data.success) {

            statusText.className =
                'status-text';

            statusText.textContent =
                data.error || 'Detection failed';

            return;
        }

        // ===== SHOW RESULTS =====

        showResults(data);

        statusText.className =
            'status-text success';

        statusText.textContent =
            'Detection complete';

    } catch (err) {

        statusText.className =
            'status-text error';

        statusText.textContent =
            `Error: ${err.message}`;

        console.error(err);

    } finally {

        btn.disabled = false;

        btnText.innerHTML =
            '⬡ &nbsp; Detect Plate';
    }
}

/* ── Render results ─────────────────────────── */
function showResults(data) {
document.getElementById('beforeImg').src   = data.original_image_url;
document.getElementById('afterImg').src    = data.annotated_image_url;
document.getElementById('plateText').textContent = data.plate_text  || '— Not detected —';
document.getElementById('plateConf').textContent = data.confidence
    ? (data.confidence * 100).toFixed(0) + '%'
    : '—';

document.getElementById('resultsSection').classList.add('visible');
document.getElementById('resultsSection').scrollIntoView({ behavior: 'smooth', block: 'start' });
}


/* ── Model 02: Car Detection ────────────────── */
function handleCarUpload(e) {
const file = e.target.files[0];
if (!file) return;
const preview = document.getElementById('carUploadPreview');
const icon    = document.getElementById('carDropzoneIcon');
const text    = document.getElementById('carDropzoneText');
preview.src = URL.createObjectURL(file);
preview.style.display = 'block';
icon.style.display    = 'none';
text.style.display    = 'none';
}

const carDz = document.getElementById('carDropzone');
if (carDz) {
carDz.addEventListener('dragover',  e => { e.preventDefault(); carDz.classList.add('drag-over'); });
carDz.addEventListener('dragleave', ()  => carDz.classList.remove('drag-over'));
carDz.addEventListener('drop',      e => { e.preventDefault(); carDz.classList.remove('drag-over'); });
}

async function runCarDetection() {
const btn        = document.getElementById('carDetectBtn');
const btnText    = document.getElementById('carDetectBtnText');
const statusText = document.getElementById('carStatusText');

btn.disabled          = true;
btnText.innerHTML     = '<span class="spinner"></span> Processing…';
statusText.className  = 'status-text loading';
statusText.textContent = 'Running vehicle detection';

try {
    const fileInput = document.getElementById('carImageUpload');
    const formData  = new FormData();

    if (fileInput.files.length > 0) {
    formData.append('image', fileInput.files[0]);
    } else {
    formData.append('use_default', 'true');
    }

    const response = await fetch('/api/detect-cars', {
    method: 'POST',
    body: formData
    });

    if (!response.ok) throw new Error(`Server error: ${response.status}`);

    const data = await response.json();
    /*
    Expected response shape from FastAPI:
    {
        original_image_url  : "/static/results/original_xxx.jpg",
        annotated_image_url : "/static/results/annotated_xxx.jpg",
        total_count         : 7,
        car_count           : 5,
        bus_count           : 1,
        truck_count         : 1,
        avg_confidence      : 0.82
    }
    */

    showCarResults(data);
    statusText.className   = 'status-text';
    statusText.textContent = 'Detection complete';

} catch (err) {
    statusText.className   = 'status-text';
    statusText.textContent = `Error: ${err.message}`;
    console.error(err);
} finally {
    btn.disabled      = false;
    btnText.innerHTML = '⬡ &nbsp; Detect Vehicles';
}
}

function showCarResults(data) {
document.getElementById('carBeforeImg').src    = data.original_image_url;
document.getElementById('carAfterImg').src     = data.annotated_image_url;
document.getElementById('carCountText').textContent   = data.total_count ?? '0';
document.getElementById('carCountCars').textContent   = data.car_count   ?? '0';
document.getElementById('carCountBuses').textContent  = data.bus_count   ?? '0';
document.getElementById('carCountTrucks').textContent = data.truck_count ?? '0';
document.getElementById('carAvgConf').textContent     = data.avg_confidence
    ? (data.avg_confidence * 100).toFixed(0) + '%'
    : '—';

const sec = document.getElementById('carResultsSection');
sec.classList.add('visible');
sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
}


function resetCarDetection() {
document.getElementById('carImageUpload').value              = '';
document.getElementById('carUploadPreview').style.display   = 'none';
document.getElementById('carDropzoneIcon').style.display    = 'flex';
document.getElementById('carDropzoneText').style.display    = 'block';
document.getElementById('carResultsSection').classList.remove('visible');
document.getElementById('carStatusText').textContent        = '';
document.getElementById('carCountText').textContent         = '—';
document.getElementById('carCountCars').textContent         = '—';
document.getElementById('carCountBuses').textContent        = '—';
document.getElementById('carCountTrucks').textContent       = '—';
document.getElementById('carAvgConf').textContent           = '—';
}

/* ── Model 03: Chatbot ──────────────────────── */
let chatHistory = [];

function autoResizeTextarea(el) {
el.style.height = 'auto';
el.style.height = Math.min(el.scrollHeight, 140) + 'px';
}

function handleChatKey(e) {
if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendChatMessage();
}
}

function appendMessage(role, text, intent = null) {
const window   = document.getElementById('chatWindow');
const empty    = document.getElementById('chatEmpty');
if (empty) empty.remove();

const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
const intentTag = (role === 'bot' && intent)
    ? ` &nbsp;·&nbsp; <span class="chat-intent">Intent: ${intent}</span>`
    : '';

const wrapper = document.createElement('div');
wrapper.className = `chat-message ${role}`;
wrapper.innerHTML = `
    <div class="chat-bubble">${text.replace(/\n/g, '<br>')}</div>
    <div class="chat-meta">${role === 'user' ? 'You' : 'Assistant'} &nbsp;·&nbsp; ${time}${intentTag}</div>
`;
window.appendChild(wrapper);
window.scrollTop = window.scrollHeight;
return wrapper;
}

function showTyping() {
const win = document.getElementById('chatWindow');
const el  = document.createElement('div');
el.className = 'chat-message bot';
el.id        = 'typingIndicator';
el.innerHTML = `<div class="typing-indicator">
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
    <div class="typing-dot"></div>
</div>`;
win.appendChild(el);
win.scrollTop = win.scrollHeight;
}

function removeTyping() {
const el = document.getElementById('typingIndicator');
if (el) el.remove();
}

async function sendChatMessage() {
const input  = document.getElementById('chatInput');
const btn    = document.getElementById('chatSendBtn');
const status = document.getElementById('chatStatusText');
const text   = input.value.trim();

if (!text) return;

// Render user message
appendMessage('user', text);
chatHistory.push({ role: 'user', content: text });

// Reset input
input.value    = '';
input.style.height = 'auto';
btn.disabled   = true;
status.className  = 'status-text loading';
status.textContent = 'Thinking…';

showTyping();

try {
    const response = await fetch('/api/v1/chatbot/send_message', {
    method : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body   : JSON.stringify({ message: text})
    });

    if (!response.ok) throw new Error(`Server error: ${response.status}`);

    const data = await response.json();
    const message = data.response;
    const intent  = data.intent;

    removeTyping();
    appendMessage('bot', message, intent);
    chatHistory.push({ role: 'assistant', content: message });

    status.className   = 'status-text';
    status.textContent = '';

} catch (err) {
    removeTyping();
    appendMessage('bot', `⚠ Error: ${err.message}`);
    status.className   = 'status-text';
    status.textContent = '';
    console.error(err);
} finally {
    btn.disabled = false;
    input.focus();
}
}

function clearChat() {
chatHistory = [];
const win = document.getElementById('chatWindow');
win.innerHTML = `
    <div class="chat-empty" id="chatEmpty">
    <div class="chat-empty-icon">
        <svg viewBox="0 0 24 24" fill="none" stroke="#BFA765" stroke-width="1.2">
        <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>
        </svg>
    </div>
    <p>Start the conversation</p>
    <span>Type a message below and press Send</span>
    </div>`;
document.getElementById('chatStatusText').textContent = '';
}


function resetDetection() {

    // ===== CLEAR FILE INPUT =====

    document.getElementById('imageUpload').value = '';

    // ===== RESET PREVIEW =====

    document.getElementById('uploadPreview').style.display = 'none';

    // ===== SHOW DEFAULT DROPZONE UI =====

    document.getElementById('dropzoneIcon').style.display = 'flex';

    document.getElementById('dropzoneText').style.display = 'block';

    // ===== HIDE RESULTS =====

    document.getElementById('resultsSection')
        .classList.remove('visible');

    // ===== RESET STATUS =====

    document.getElementById('statusText')
        .textContent = '';

    // ===== RESET TEXT =====

    document.getElementById('plateText')
        .textContent = '—';

    document.getElementById('plateConf')
        .textContent = '—';

    // ===== RESET IMAGES =====

    document.getElementById('beforeImg').src = '';

    document.getElementById('afterImg').src = '';
}