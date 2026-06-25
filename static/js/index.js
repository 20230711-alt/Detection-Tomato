// static/js/index.js
// Trang chủ - Nhận diện bệnh lá cà chua

const token = localStorage.getItem('token');
const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');
let capturedBlob = null, currentHistoryId = null, currentCNNHistoryId = null, currentDiseases = [], stream = null;
let currentModel = 'yolo';

// ── Auth guard ──
if (!token) {
    document.getElementById('nav-username').textContent = 'Khách';
    uploadArea.addEventListener('click', e => {
        e.preventDefault();
        e.stopImmediatePropagation();
        document.getElementById('login-overlay').classList.add('show');
    }, true);
} else {
    uploadArea.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', e => {
        const file = e.target.files[0];
        if (!file) return;
        capturedBlob = null;
        const previewImg = document.getElementById('preview-img');
        previewImg.src = URL.createObjectURL(file);
        previewImg.style.display = 'block';
        document.getElementById('btn-predict').style.display = 'block';
        document.getElementById('result-section').style.display = 'none';
        document.getElementById('empty-state').style.display = 'block';
        document.getElementById('btn-pdf-cnn').style.display = 'none';
        document.getElementById('btn-pdf').style.display = 'none';
    });
}

document.getElementById('login-overlay').addEventListener('click', function(e) {
    if (e.target === this) this.classList.remove('show');
});

// ── Set Model ──
function setModel(model) {
    currentModel = model;
    document.getElementById('btn-yolo').classList.toggle('active', model === 'yolo');
    document.getElementById('btn-cnn').classList.toggle('active', model === 'cnn');

    document.getElementById('result-section').style.display = 'none';
    document.getElementById('empty-state').style.display = 'block';
    document.getElementById('preview-img').style.display = 'none';
    document.getElementById('btn-predict').style.display = 'none';
    document.getElementById('btn-pdf').style.display = 'none';
    document.getElementById('btn-pdf-cnn').style.display = 'none';
    if (fileInput) fileInput.value = '';
    capturedBlob = null;

    showToast(`Đã chuyển sang ${model === 'yolo' ? 'YOLO Detection' : 'CNN Classification'}`, 'success');
}

function showToast(message, type = 'success') {
    const toast = document.createElement('div');
    const colors = { success: '#16a34a', error: '#dc2626', info: '#3b82f6' };
    toast.style.cssText = `
        position: fixed; bottom: 2rem; left: 50%; transform: translateX(-50%);
        background: ${colors[type]}; color: white; padding: 0.75rem 1.5rem;
        border-radius: 10px; font-size: 0.9rem; z-index: 9999;
        animation: slideUpFade 0.3s ease, fadeOut 2s ease 1.7s forwards;
        white-space: nowrap; box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    `;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2500);
}

// ── Tab upload / camera ──
function switchInputTab(tab) {
    document.querySelectorAll('.tab-btn').forEach((b, i) =>
        b.classList.toggle('active', ['upload', 'camera'][i] === tab));
    document.getElementById('tab-upload').style.display = tab === 'upload' ? 'block' : 'none';
    document.getElementById('tab-camera').style.display = tab === 'camera' ? 'block' : 'none';
    if (tab === 'upload') stopCamera();
}

// ── Camera ──
async function openCamera() {
    if (!token) {
        document.getElementById('login-overlay').classList.add('show');
        return;
    }
    try {
        stream = await navigator.mediaDevices.getUserMedia({ video: true });
        const video = document.getElementById('camera-video');
        video.srcObject = stream;
        video.style.display = 'block';
        document.getElementById('camera-placeholder').style.display = 'none';
        document.getElementById('btn-open').style.display = 'none';
        document.getElementById('btn-capture').style.display = 'flex';
        document.getElementById('btn-stop').style.display = 'flex';
    } catch (err) {
        alert('Không thể mở camera: ' + err.message);
    }
}

function capturePhoto() {
    const video = document.getElementById('camera-video');
    const canvas = document.getElementById('camera-canvas');
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    canvas.toBlob(blob => {
        capturedBlob = blob;
        const previewImg = document.getElementById('preview-img');
        previewImg.src = URL.createObjectURL(blob);
        previewImg.style.display = 'block';
        document.getElementById('btn-predict').style.display = 'block';
        document.getElementById('result-section').style.display = 'none';
        document.getElementById('empty-state').style.display = 'block';
        document.getElementById('btn-pdf-cnn').style.display = 'none';
        document.getElementById('btn-pdf').style.display = 'none';
    }, 'image/jpeg');
}

function stopCamera() {
    if (stream) {
        stream.getTracks().forEach(t => t.stop());
        stream = null;
    }
    document.getElementById('camera-video').style.display = 'none';
    document.getElementById('camera-placeholder').style.display = 'block';
    document.getElementById('btn-open').style.display = 'block';
    document.getElementById('btn-capture').style.display = 'none';
    document.getElementById('btn-stop').style.display = 'none';
}

// ── Predict ──
async function predict() {
    const file = capturedBlob || fileInput.files[0];
    if (!file) return;
    if (!token) {
        document.getElementById('login-overlay').classList.add('show');
        return;
    }

    document.getElementById('btn-predict').disabled = true;
    document.getElementById('loading').style.display = 'block';
    document.getElementById('empty-state').style.display = 'none';
    document.getElementById('result-section').style.display = 'none';
    document.getElementById('btn-pdf-cnn').style.display = 'none';
    document.getElementById('btn-pdf').style.display = 'none';

    const formData = new FormData();
    formData.append('file', file);

    const endpoint = currentModel === 'yolo' ? '/predict' : '/predict-cnn';

    try {
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: { 'Authorization': 'Bearer ' + token },
            body: formData
        });

        if (res.status === 401) {
            localStorage.clear();
            window.location.href = '/login';
            return;
        }

        const data = await res.json();

        if (currentModel === 'yolo') {
            displayYOLOResult(data);
        } else {
            displayCNNResult(data, file);
        }

    } catch (err) {
        alert('Lỗi kết nối server: ' + err.message);
    } finally {
        document.getElementById('loading').style.display = 'none';
        document.getElementById('btn-predict').disabled = false;
    }
}

// Hiển thị kết quả YOLO
function displayYOLOResult(data) {
    currentHistoryId = data.history_id;
    currentDiseases = data.detections.filter(d => d.class !== 'Healthy').map(d => d.class);

    document.getElementById('result-img').src = data.image_url + '?t=' + Date.now();
    document.getElementById('result-img').style.display = 'block';

    const dc = currentDiseases.length;
    document.getElementById('summary-bar').innerHTML = `
        <div class="summary-item"><div class="num">${data.total}</div><div class="label">Phát hiện</div></div>
        <div class="summary-item"><div class="num" style="color:${data.has_disease ? '#ef4444' : '#22c55e'}">${dc}</div><div class="label">Bệnh</div></div>
        <div class="summary-item"><div class="num" style="color:#22c55e">${data.total - dc}</div><div class="label">Khỏe mạnh</div></div>`;

    document.getElementById('detection-list').innerHTML = data.detections.length === 0
        ? '<p style="color:var(--slate-500);text-align:center;padding:1rem">Không phát hiện đối tượng nào.</p>'
        : data.detections.map(d => `
            <div class="det-card" style="border-left-color:${d.color}">
                <div>
                    <div class="name">
                        ${d.class}
                        <span class="source-badge source-yolo">YOLO</span>
                    </div>
                    <div class="name-vi">${d.class_vi}</div>
                    <div class="advice">${d.advice}</div>
                </div>
                <span class="det-badge" style="background:${d.color}">${d.confidence}%</span>
            </div>`).join('');

    document.getElementById('btn-pdf').style.display = 'block';
    document.getElementById('btn-pdf-cnn').style.display = 'none';
    document.getElementById('result-section').style.display = 'block';

    if (currentDiseases.length > 0) {
        loadHomeProducts(currentDiseases);
        document.querySelector('.shop-section').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    if (data.has_disease && currentDiseases.length > 0) {
        addBotMessage(`Tôi vừa phát hiện: ${currentDiseases.join(', ')}. Bạn muốn tôi tư vấn thêm về cách xử lý không?`);
    }
}

// Hiển thị kết quả CNN
function displayCNNResult(data, file) {
    if (!data || !data.result) {
        console.error("Invalid CNN data:", data);
        showToast("Lỗi: Không nhận được kết quả từ server!", "error");
        return;
    }

    const result = data.result;

    if (data.history_id) {
        currentCNNHistoryId = data.history_id;
        console.log("CNN History ID saved:", currentCNNHistoryId);
    } else {
        console.warn("No history_id in CNN response");
    }

    if (file) {
        const reader = new FileReader();
        reader.onload = function(e) {
            document.getElementById('result-img').src = e.target.result;
            document.getElementById('result-img').style.display = 'block';
        };
        reader.readAsDataURL(file);
    }

    document.getElementById('summary-bar').innerHTML = `
        <div class="summary-item">
            <div class="num" style="color: ${result.confidence > 70 ? '#ef4444' : '#f59e0b'}">
                ${result.confidence}%
            </div>
            <div class="label">Độ tin cậy</div>
        </div>
        <div class="summary-item">
            <div class="num" style="font-size: 1rem;">${result.class}</div>
            <div class="label">Bệnh phát hiện</div>
        </div>
        <div class="summary-item">
            <div class="num">CNN</div>
            <div class="label">Model</div>
        </div>
    `;

    let html = `
        <div class="det-card" style="border-left-color: #22c55e">
            <div style="flex: 1">
                <div class="name">
                    🧠 Kết quả phân tích CNN
                    <span class="source-badge source-cnn">EfficientNet</span>
                </div>
                <div class="name-vi" style="font-size: 1.2rem; font-weight: 700; margin: 0.5rem 0">
                    ${result.class_vi}
                </div>
                <div class="advice">
                    <strong>${result.class}</strong><br>
                    Độ tin cậy: ${result.confidence}%<br>
                    ${result.advice || 'Tham khảo ý kiến chuyên gia để có biện pháp xử lý phù hợp.'}
                </div>
            </div>
            <span class="det-badge" style="background: #22c55e">${result.confidence}%</span>
        </div>
    `;

    if (result.top_3 && result.top_3.length > 0) {
        html += `
            <div class="det-card" style="border-left-color: #f59e0b">
                <div style="flex: 1">
                    <div class="name">📊 Top 3 dự đoán</div>
                    ${result.top_3.map((p, i) => `
                        <div style="margin: 0.5rem 0; padding: 0.5rem 0; border-bottom: 1px solid var(--slate-700)">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <span style="font-weight: 700">${i + 1}.</span>
                                    <strong>${p.class_vi}</strong>
                                    <span style="font-size: 0.8rem; color: var(--slate-400)">(${p.class})</span>
                                </div>
                                <span style="color: var(--green-500); font-weight: 700">${p.confidence}%</span>
                            </div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }

    html += `
        <div class="det-card" style="border-left-color: #6b7280">
            <div>
                <div class="name">ℹ️ Thông tin</div>
                <div class="advice">
                    • CNN phân tích toàn bộ ảnh, không chỉ các vùng bounding box<br>
                    • Phù hợp để phát hiện bệnh ở giai đoạn sớm<br>
                    • Kết quả dựa trên model EfficientNetB0 đã train với 9 classes
                </div>
            </div>
        </div>
    `;

    document.getElementById('detection-list').innerHTML = html;
    document.getElementById('btn-pdf').style.display = 'none';
    document.getElementById('btn-pdf-cnn').style.display = 'block';
    document.getElementById('result-section').style.display = 'block';
}

// ── PDF cho YOLO ──
async function exportPDF() {
    if (!currentHistoryId) return;
    const res = await fetch(`/api/export-pdf/${currentHistoryId}`, {
        headers: { 'Authorization': 'Bearer ' + token }
    });
    if (!res.ok) {
        alert('Lỗi xuất PDF!');
        return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `baocao_yolo_${currentHistoryId}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
}

// ── PDF cho CNN ──
async function exportCNNPdf() {
    if (!currentCNNHistoryId) {
        alert('❌ Không có dữ liệu để xuất PDF!\n\nVui lòng phân tích ảnh bằng CNN trước.');
        return;
    }
    try {
        const res = await fetch(`/api/export-cnn-pdf/${currentCNNHistoryId}`, {
            headers: { 'Authorization': 'Bearer ' + token }
        });
        if (!res.ok) {
            alert('Lỗi xuất PDF CNN!');
            return;
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `baocao_cnn_${currentCNNHistoryId}.pdf`;
        a.click();
        URL.revokeObjectURL(url);
    } catch (err) {
        alert('Lỗi: ' + err.message);
    }
}

// ── Shop ──
async function loadHomeProducts(diseases = []) {
    const grid = document.getElementById('home-product-grid');
    if (!grid) return;
    try {
        const url = diseases.length > 0 ? `/api/products?disease=${encodeURIComponent(diseases[0])}` : '/api/products';
        const headers = token ? { 'Authorization': 'Bearer ' + token } : {};
        const res = await fetch(url, { headers });
        const products = await res.json();
        if (products.length === 0) {
            grid.innerHTML = '<div class="loading-products">Không có sản phẩm nào</div>';
            return;
        }
        grid.innerHTML = products.slice(0, 8).map(p => `
            <div class="p-card" onclick="showProductDetail(${p.id})" style="cursor:pointer">
                <div class="p-card-img">
                    ${p.image_url
                        ? `<img src="${p.image_url}" alt="${p.name}" onerror="this.parentElement.innerHTML='<div class=\\'no-img\\'>🧴</div>'">`
                        : '<div class="no-img">🧴</div>'}
                    ${p.stock < 10 && p.stock > 0 ? '<span class="p-card-badge">Sắp hết</span>' : ''}
                    ${p.stock === 0 ? '<span class="p-card-badge">Hết hàng</span>' : ''}
                </div>
                <div class="p-card-body">
                    <div class="p-card-origin">🇻🇳 Việt Nam</div>
                    <div class="p-card-name">${p.name}</div>
                    <div class="p-card-desc">${p.description || ''}</div>
                    <div class="p-card-price">${p.price.toLocaleString('vi-VN')}đ</div>
                    <div class="p-card-unit">/ ${p.unit}</div>
                    <div class="p-card-tags">
                        ${p.diseases ? p.diseases.split(',').filter(d => d.trim()).slice(0, 2).map(d => `<span class="p-card-tag">${d.trim()}</span>`).join('') : ''}
                    </div>
                    <button class="btn-buy" ${p.stock === 0 ? 'disabled' : ''} onclick="event.stopPropagation(); buyNow(${p.id},'${p.name.replace(/'/g, "\\'")}',${p.price},'${p.unit}')">
                        ${p.stock === 0 ? 'Hết hàng' : '🛒 Chọn mua'}
                    </button>
                </div>
            </div>`).join('');
    } catch {
        grid.innerHTML = '<div class="loading-products">Không thể tải sản phẩm</div>';
    }
}

function buyNow(id, name, price, unit, qty = 1) {
    if (!token) {
        document.getElementById('login-overlay').classList.add('show');
        return;
    }
    let cart = JSON.parse(localStorage.getItem('cart') || '[]');
    const existing = cart.find(i => i.id === id);
    if (existing) {
        existing.quantity += qty;
    } else {
        cart.push({ id, name, price, unit, quantity: qty });
    }
    localStorage.setItem('cart', JSON.stringify(cart));
    if (typeof updateNavCartBadge === 'function') updateNavCartBadge();
    showToast('✅ Đã thêm vào giỏ hàng!', 'success');
}

// ── Chatbot ──
function addUserMessage(t) {
    document.getElementById('chat-box').innerHTML += `<div class="chat-msg user"><div class="chat-avatar">👤</div><div class="bubble">${t}</div></div>`;
    scrollChat();
}

function addBotMessage(t) {
    document.getElementById('chat-box').innerHTML += `<div class="chat-msg bot"><div class="chat-avatar">🤖</div><div class="bubble">${t}</div></div>`;
    document.getElementById('chat-popup').classList.add('open');
    document.getElementById('chat-fab').textContent = '✕';
    scrollChat();
}

function scrollChat() {
    const b = document.getElementById('chat-box');
    b.scrollTop = b.scrollHeight;
}

async function sendChat() {
    if (!token) {
        document.getElementById('login-overlay').classList.add('show');
        return;
    }
    const input = document.getElementById('chat-input');
    const msg = input.value.trim();
    if (!msg) return;
    input.value = '';
    addUserMessage(msg);
    document.getElementById('typing').style.display = 'block';
    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
            body: JSON.stringify({ message: msg, diseases: currentDiseases || [] })
        });
        const data = await res.json();
        addBotMessage(data.reply || 'Xin lỗi, có lỗi xảy ra!');
    } catch {
        addBotMessage('Xin lỗi, có lỗi xảy ra. Vui lòng thử lại!');
    } finally {
        document.getElementById('typing').style.display = 'none';
    }
}

function toggleChat() {
    const popup = document.getElementById('chat-popup');
    const fab = document.getElementById('chat-fab');
    const isOpen = popup.classList.toggle('open');
    fab.textContent = isOpen ? '✕' : '🤖';
    if (isOpen) {
        setTimeout(() => document.getElementById('chat-input').focus(), 300);
        scrollChat();
    }
}

// ── Modal chi tiết sản phẩm ──
let currentProduct = null;

async function showProductDetail(id) {
    if (!token) {
        document.getElementById('login-overlay').classList.add('show');
        return;
    }
    try {
        const res = await fetch(`/api/products/${id}`, { headers: { 'Authorization': 'Bearer ' + token } });
        currentProduct = await res.json();
        const p = currentProduct;
        document.getElementById('modal-body').innerHTML = `
            <div class="modal-grid" style="margin-bottom:0">
                <div>
                    ${p.image_url
                        ? `<img class="modal-img" src="${p.image_url}" alt="${p.name}" onerror="this.outerHTML='<div class=\\'modal-no-img\\'>🧴</div>'">`
                        : '<div class="modal-no-img">🧴</div>'}
                </div>
                <div>
                    <h2 style="font-size:1.15rem;margin-bottom:0.75rem;line-height:1.4">${p.name}</h2>
                    <div style="font-size:1.6rem;font-weight:700;color:var(--green-500)">
                        ${p.price.toLocaleString('vi-VN')}đ
                        <span style="font-size:0.85rem;color:var(--slate-500);font-weight:400">/${p.unit}</span>
                    </div>
                    <div style="font-size:0.85rem;color:var(--slate-500);margin:0.5rem 0 1rem">
                        Còn lại: <b style="color:var(--slate-200)">${p.stock} ${p.unit}</b>
                    </div>
                    <div class="qty-row">
                        <button class="btn-qty" onclick="changeModalQty(-1)">−</button>
                        <span class="qty-num" id="modal-qty">1</span>
                        <button class="btn-qty" onclick="changeModalQty(1)">+</button>
                        <span style="font-size:0.82rem;color:var(--slate-500)">× ${p.price.toLocaleString('vi-VN')}đ</span>
                    </div>
                    <button class="btn-add-modal" id="btn-add-modal" ${p.stock === 0 ? 'disabled' : ''} onclick="addFromModal()">
                        ${p.stock === 0 ? 'Hết hàng' : '🛒 Thêm vào giỏ hàng'}
                    </button>
                </div>
            </div>
            <hr class="modal-divider">
            <p class="modal-section-title">📋 Mô tả sản phẩm</p>
            <p class="modal-desc">${p.description || 'Chưa có mô tả.'}</p>
            <hr class="modal-divider">
            <p class="modal-section-title">🍃 Bệnh áp dụng</p>
            <div class="modal-tags">
                ${p.diseases ? p.diseases.split(',').filter(d => d.trim()).map(d => `<span class="modal-tag">${d.trim()}</span>`).join('') : '<span class="modal-tag">Tất cả bệnh</span>'}
            </div>`;
        document.getElementById('product-modal').classList.add('show');
    } catch {
        alert('Lỗi tải sản phẩm!');
    }
}

function changeModalQty(delta) {
    const el = document.getElementById('modal-qty');
    const val = parseInt(el.textContent) + delta;
    if (val >= 1 && val <= (currentProduct?.stock || 99)) el.textContent = val;
}

function addFromModal() {
    if (!currentProduct) return;
    const qty = parseInt(document.getElementById('modal-qty').textContent);
    buyNow(currentProduct.id, currentProduct.name, currentProduct.price, currentProduct.unit, qty);
    closeProductModal();
}

function closeProductModal() {
    document.getElementById('product-modal').classList.remove('show');
    currentProduct = null;
}

document.getElementById('product-modal').addEventListener('click', function(e) {
    if (e.target === this) closeProductModal();
});

// Khởi tạo
loadHomeProducts();