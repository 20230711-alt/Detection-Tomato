/**
 * header.js — Khởi tạo header dùng chung
 * Dùng chung: hiển thị username, nút admin, logout, model selector
 */

(function initHeader() {
  const username = localStorage.getItem('username') || '';
  const role     = localStorage.getItem('role');

  const navUsername = document.getElementById('nav-username');
  if (navUsername) navUsername.textContent = username;

  const navAdmin = document.getElementById('nav-admin');
  if (navAdmin && role === 'admin') navAdmin.style.display = 'inline-block';

  // Khởi tạo model mặc định (lưu vào localStorage)
  if (!localStorage.getItem('currentModel')) {
    localStorage.setItem('currentModel', 'yolo');
  }
})();

function logout() {
  localStorage.clear();
  window.location.href = '/login';
}

// ── Dropdown click ──
document.addEventListener('DOMContentLoaded', () => {

  // Xử lý dropdown toggle
  document.querySelectorAll('.dropdown-toggle').forEach(toggle => {
    toggle.addEventListener('click', e => {
      e.stopPropagation();
      const menu = toggle.nextElementSibling;
      const isOpen = menu.classList.contains('show');
      // Đóng tất cả dropdown khác
      document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('show'));
      // Mở/đóng dropdown hiện tại
      if (!isOpen) menu.classList.add('show');
    });
  });

  // Nhấn ra ngoài thì đóng
  document.addEventListener('click', () => {
    document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('show'));
  });

  // Nhấn vào link trong dropdown thì đóng
  document.querySelectorAll('.dropdown-menu a').forEach(link => {
    link.addEventListener('click', e => {
      e.stopPropagation();
      document.querySelectorAll('.dropdown-menu').forEach(m => m.classList.remove('show'));
    });
  });

  // Highlight nav-admin nếu là admin
  const role = localStorage.getItem('role');
  const adminEl = document.getElementById('nav-admin');
  if (role === 'admin' && adminEl) adminEl.style.display = 'inline-block';

  // Hiển thị username
  const usernameEl = document.getElementById('nav-username');
  if (usernameEl) usernameEl.textContent = localStorage.getItem('username') || '';

  // ========== THÊM: Khởi tạo model selector nếu có trên trang ==========
  initModelSelector();
});

// ── Logout ──
function logout() {
  localStorage.clear();
  window.location.href = '/login';
}

// ── Cart count ──
function updateCartCount() {
  const cart = JSON.parse(localStorage.getItem('cart') || '[]');
  const count = cart.reduce((s, i) => s + i.quantity, 0);
  document.querySelectorAll('.cart-count').forEach(el => el.textContent = count);
}

// ========== THÊM MỚI: Quản lý model (YOLO/CNN) ==========

/**
 * Lấy model hiện tại
 * @returns {string} 'yolo' hoặc 'cnn'
 */
function getCurrentModel() {
  return localStorage.getItem('currentModel') || 'yolo';
}

/**
 * Set model hiện tại
 * @param {string} model 'yolo' hoặc 'cnn'
 */
function setCurrentModel(model) {
  if (model !== 'yolo' && model !== 'cnn') return;
  localStorage.setItem('currentModel', model);

  // Cập nhật UI nếu có model selector
  updateModelSelectorUI(model);

  // Trigger event để các component khác biết
  window.dispatchEvent(new CustomEvent('modelChanged', { detail: { model } }));
}

/**
 * Cập nhật giao diện model selector
 * @param {string} model 'yolo' hoặc 'cnn'
 */
function updateModelSelectorUI(model) {
  const btnYolo = document.getElementById('btn-yolo');
  const btnCnn = document.getElementById('btn-cnn');

  if (btnYolo && btnCnn) {
    btnYolo.classList.toggle('active', model === 'yolo');
    btnCnn.classList.toggle('active', model === 'cnn');
  }
}

/**
 * Khởi tạo model selector (gọi khi DOM ready)
 */
function initModelSelector() {
  const btnYolo = document.getElementById('btn-yolo');
  const btnCnn = document.getElementById('btn-cnn');

  if (!btnYolo || !btnCnn) return; // Không có model selector trên trang này

  const currentModel = getCurrentModel();

  // Cập nhật UI
  updateModelSelectorUI(currentModel);

  // Gắn sự kiện click
  btnYolo.addEventListener('click', () => {
    setCurrentModel('yolo');
    showToast('🎯 Đã chuyển sang YOLO Detection', 'success');

    // Reset file input và kết quả
    resetUploadAndResult();
  });

  btnCnn.addEventListener('click', () => {
    setCurrentModel('cnn');
    showToast('🧠 Đã chuyển sang CNN Classification', 'success');

    // Reset file input và kết quả
    resetUploadAndResult();
  });
}

/**
 * Reset file input và kết quả hiển thị
 */
function resetUploadAndResult() {
  const fileInput = document.getElementById('file-input');
  const previewImg = document.getElementById('preview-img');
  const btnPredict = document.getElementById('btn-predict');
  const resultSection = document.getElementById('result-section');
  const emptyState = document.getElementById('empty-state');

  if (fileInput) fileInput.value = '';
  if (previewImg) {
    previewImg.style.display = 'none';
    previewImg.src = '';
  }
  if (btnPredict) btnPredict.style.display = 'none';
  if (resultSection) resultSection.style.display = 'none';
  if (emptyState) emptyState.style.display = 'block';
}

/**
 * Hiển thị toast thông báo
 * @param {string} message Nội dung thông báo
 * @param {string} type 'success', 'error', 'info'
 */
function showToast(message, type = 'success') {
  // Xóa toast cũ nếu có
  const oldToast = document.querySelector('.custom-toast');
  if (oldToast) oldToast.remove();

  const toast = document.createElement('div');
  toast.className = 'custom-toast';

  const colors = {
    success: '#16a34a',
    error: '#dc2626',
    info: '#3b82f6'
  };

  toast.style.cssText = `
    position: fixed;
    bottom: 2rem;
    left: 50%;
    transform: translateX(-50%);
    background: ${colors[type] || colors.success};
    color: white;
    padding: 0.75rem 1.5rem;
    border-radius: 10px;
    font-size: 0.9rem;
    z-index: 9999;
    animation: slideUpFade 0.3s ease, fadeOut 2s ease 1.7s forwards;
    white-space: nowrap;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
  `;

  toast.textContent = message;
  document.body.appendChild(toast);

  setTimeout(() => {
    if (toast.parentNode) toast.remove();
  }, 2500);
}

/**
 * Lấy endpoint API dựa trên model hiện tại
 * @returns {string} URL endpoint
 */
function getPredictEndpoint() {
  const model = getCurrentModel();
  return model === 'yolo' ? '/predict' : '/predict-cnn';
}

/**
 * Kiểm tra CNN có sẵn sàng không (gọi API /cnn-status)
 */
async function isCNNAvailable() {
  try {
    const token = localStorage.getItem('token');
    if (!token) return false;

    const res = await fetch('/cnn-status', {
      headers: { 'Authorization': 'Bearer ' + token }
    });
    const data = await res.json();
    return data.available === true;
  } catch {
    return false;
  }
}

/**
 * Cập nhật trạng thái nút CNN (disable nếu không có model)
 */
async function updateCNNButtonStatus() {
  const btnCnn = document.getElementById('btn-cnn');
  if (!btnCnn) return;

  const available = await isCNNAvailable();
  if (!available) {
    btnCnn.disabled = true;
    btnCnn.title = 'CNN model chưa được cài đặt. Vui lòng upload best_model.h5 vào thư mục backend/';
    btnCnn.style.opacity = '0.5';
    btnCnn.style.cursor = 'not-allowed';
  } else {
    btnCnn.disabled = false;
    btnCnn.title = 'Phân loại bệnh bằng CNN (EfficientNet)';
    btnCnn.style.opacity = '1';
    btnCnn.style.cursor = 'pointer';
  }
}

// Thêm animation CSS cho toast
const style = document.createElement('style');
style.textContent = `
  @keyframes slideUpFade {
    from {
      opacity: 0;
      transform: translateX(-50%) translateY(20px);
    }
    to {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }
  }

  @keyframes fadeOut {
    to {
      opacity: 0;
      visibility: hidden;
    }
  }
`;
document.head.appendChild(style);

// Export các hàm để sử dụng ở nơi khác (nếu cần)
window.TomatoAI = {
  getCurrentModel,
  setCurrentModel,
  getPredictEndpoint,
  showToast,
  isCNNAvailable,
  updateCNNButtonStatus
};
// Alias cho tương thích HTML (onclick="setModel('yolo')")
function setModel(model) {
  setCurrentModel(model);
}