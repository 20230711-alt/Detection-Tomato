import os
import cv2
import numpy as np
import matplotlib.pyplot as plt

IMAGE_PATH = r"E:/tomato_disease/benh-tren-cay-ca-chua-4.jpg"
OUTPUT_DIR = r"E:/tomato_disease/augmented_demo"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. Đọc ảnh gốc (BGR vì dùng cv2)
img = cv2.imread(IMAGE_PATH)
img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)  # chuyển sang RGB để hiển thị đúng màu
h, w = img.shape[:2]

results = {}

# 2. Xoay ảnh 20 độ
M_rotate = cv2.getRotationMatrix2D((w / 2, h / 2), angle=20, scale=1.0)
results["Xoay_20do"] = cv2.warpAffine(img, M_rotate, (w, h), borderMode=cv2.BORDER_REPLICATE)

# 3. Dịch sang trái 10% chiều rộng
tx_left = -int(0.1 * w)
M_left = np.float32([[1, 0, tx_left], [0, 1, 0]])
results["Dich_trai_10"] = cv2.warpAffine(img, M_left, (w, h), borderMode=cv2.BORDER_REPLICATE)

# 4. Dịch sang phải 10% chiều rộng
tx_right = int(0.1 * w)
M_right = np.float32([[1, 0, tx_right], [0, 1, 0]])
results["Dich_phai_10"] = cv2.warpAffine(img, M_right, (w, h), borderMode=cv2.BORDER_REPLICATE)

# 5. Dịch lên trên 10% chiều cao
ty_up = -int(0.1 * h)
M_up = np.float32([[1, 0, 0], [0, 1, ty_up]])
results["Dich_len_10"] = cv2.warpAffine(img, M_up, (w, h), borderMode=cv2.BORDER_REPLICATE)

# 6. Dịch xuống dưới 10% chiều cao
ty_down = int(0.1 * h)
M_down = np.float32([[1, 0, 0], [0, 1, ty_down]])
results["Dich_xuong_10"] = cv2.warpAffine(img, M_down, (w, h), borderMode=cv2.BORDER_REPLICATE)

# 7. Phóng to 20% (zoom in - crop vùng giữa rồi giãn ra full khung)
crop_ratio = 1 - 0.2
ch, cw = int(h * crop_ratio), int(w * crop_ratio)
y0, x0 = (h - ch) // 2, (w - cw) // 2
cropped = img[y0:y0 + ch, x0:x0 + cw]
results["Phong_to_20"] = cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)

# 8. Thu nhỏ 20% (zoom out - resize nhỏ lại rồi pad viền cho đủ khung)
small_ratio = 1 - 0.2
sh, sw = int(h * small_ratio), int(w * small_ratio)
small_img = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_LINEAR)
pad_top = (h - sh) // 2
pad_bottom = h - sh - pad_top
pad_left = (w - sw) // 2
pad_right = w - sw - pad_left
results["Thu_nho_20"] = cv2.copyMakeBorder(
    small_img, pad_top, pad_bottom, pad_left, pad_right,
    borderType=cv2.BORDER_REPLICATE
)

# 9. Lật ảnh theo chiều ngang
results["Lat_ngang"] = cv2.flip(img, 1)

# 3. Hiển thị lưới 3x3 - dùng subplots() để dễ chỉnh khoảng cách
all_items = [("Goc", img)] + list(results.items())

fig, axes = plt.subplots(3, 3, figsize=(15, 13))
axes = axes.flatten()

for idx, (name, im) in enumerate(all_items):
    axes[idx].imshow(im)
    axes[idx].set_title(name, fontsize=12, pad=8)
    axes[idx].axis('off')

    save_path = os.path.join(OUTPUT_DIR, f"{name}.jpg")
    cv2.imwrite(save_path, cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
    print(f"✅ Đã lưu: {save_path}")

fig.suptitle("Ảnh gốc và ảnh sau khi tăng cường", fontsize=16, y=0.99)

# Chỉnh khoảng cách: top dành chỗ cho suptitle, hspace dành chỗ giữa các dòng title/ảnh
plt.subplots_adjust(top=0.92, hspace=0.35, wspace=0.1)

plt.savefig(os.path.join(OUTPUT_DIR, "_tong_hop.jpg"), dpi=150, bbox_inches='tight')
plt.show()