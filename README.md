#  DETECTION TOMATO – NHẬN DIỆN BỆNH TRÊN LÁ CÀ CHUA

## 1. Giới thiệu dự án

**Detection Tomato** là dự án ứng dụng trí tuệ nhân tạo (AI) và thị giác máy tính (Computer Vision) nhằm phát hiện và phân loại bệnh trên lá cà chua thông qua hình ảnh.

Dự án kết hợp hai hướng tiếp cận:
- **Object Detection:** Sử dụng YOLO để phát hiện vùng lá bị bệnh và xác định vị trí đối tượng.
- **Image Classification:** Sử dụng các mô hình CNN để phân loại hình ảnh lá cà chua theo từng nhóm bệnh.

Mục tiêu là xây dựng hệ thống nhận diện bệnh trên lá cà chua, đồng thời thực nghiệm và so sánh hiệu quả giữa các kiến trúc mô hình học sâu.

## 2. Các mô hình sử dụng

### 2.1. Object Detection – YOLO

Các mô hình được sử dụng để thực nghiệm:
- YOLOv8s
- YOLO11s
- YOLO26n

### 2.2. Image Classification – CNN

Các mô hình phân loại được triển khai và so sánh:
- EfficientNet-B0
- EfficientNetV2-B0
- EfficientFormer-L1

Các mô hình CNN được huấn luyện trên cùng bộ dữ liệu và cùng hệ thống nhãn nhằm đảm bảo tính công bằng khi đánh giá và so sánh.

## 3. Công nghệ sử dụng

| Thành phần | Công nghệ |
|---|---|
| Ngôn ngữ lập trình | Python |
| Object Detection | YOLO |
| Image Classification | PyTorch, CNN |
| Backend | Python |
| Giao diện | HTML, CSS, JavaScript |
| Xử lý ảnh | OpenCV |
| Môi trường thực nghiệm | Google Colab / GPU |

## 4. Cấu trúc dự án

```text
## 4. Cấu trúc dự án

```text
Detection-Tomato/
│
├── .idea/                       # Cấu hình dự án IDE
├── .venv/                       # Môi trường ảo Python
│
├── backend/                     # Backend xử lý và dự đoán
├── cnn_dataset/                 # Bộ dữ liệu huấn luyện CNN
├── runs/                        # Kết quả huấn luyện và đánh giá
├── static/                      # Tài nguyên giao diện
├── yolo_aug_data/               # Dữ liệu YOLO sau tăng cường
│
├── .env                         # Các biến môi trường
├── .gitignore                   # Cấu hình loại trừ Git
├── requirements-cnn-torch.txt   # Danh sách thư viện Python
├── run.py                       # File khởi chạy hệ thống
├── train_efficientnet_again.py  # Script huấn luyện CNN
├── train_yolo_again.py          # Script huấn luyện YOLO
└── yolo26s.pt                   # Trọng số mô hình YOLO
```

**Chức năng các thư mục chính:**
- `backend/`: Chứa các thành phần backend phục vụ xử lý ảnh và dự đoán.
- `cnn_dataset/`: Lưu trữ dữ liệu ảnh phục vụ huấn luyện và đánh giá mô hình CNN.
- `runs/`: Lưu kết quả, thông tin và các tệp sinh ra trong quá trình thực nghiệm.
- `static/`: Chứa tài nguyên phục vụ giao diện hệ thống.
- `yolo_aug_data/`: Chứa dữ liệu YOLO đã qua xử lý và tăng cường dữ liệu.
```

## 5. Kết quả thực nghiệm

### 5.1. Kết quả YOLO

| Mô hình | mAP@50 | mAP@50-95 | Thời gian suy luận |
|---|---:|---:|---:|
| YOLOv8s | 98.83% | 94.63% | 9.8 ms |
| YOLO11s | 98.41% | 94.46% | 8.9 ms |
| YOLO26n | 99.54% | 95.76% | 4.4 ms |

### 5.2. Kết quả CNN

| Mô hình | Accuracy | Precision | Recall | F1-score |
|---|---:|---:|---:|---:|
| EfficientNet-B0 | 95.25% | 94.98% | 95.44% | 95.13% |
| EfficientNetV2-B0 | 96.13% | 95.64% | 95.68% | 95.64% |
| EfficientFormer-L1 | 96.51% | 96.54% | 96.26% | 96.36% |

*Lưu ý: Các chỉ số YOLO và CNN thuộc hai bài toán khác nhau nên không so sánh trực tiếp mAP với Accuracy.*

## 6. Chức năng chính

- Tải hình ảnh lá cà chua lên hệ thống.
- Nhận diện và phát hiện vùng bệnh bằng YOLO.
- Phân loại bệnh bằng các mô hình CNN.
- Hiển thị kết quả dự đoán và độ tin cậy.
- So sánh kết quả giữa các mô hình phân loại.
- Hỗ trợ thực nghiệm và đánh giá hiệu suất mô hình.

## 7. Cài đặt và sử dụng

### Bước 1: Clone repository

```bash
git clone https://github.com/20230711-alt/Detection-Tomato.git
cd Detection-Tomato
```

### Bước 2: Tạo môi trường ảo

```bash
python -m venv .venv
```

Kích hoạt môi trường trên Windows:

```bash
.venv\Scripts\activate
```

### Bước 3: Cài đặt thư viện

```bash
pip install -r requirements-cnn-torch.txt
```

### Bước 4: Khởi chạy chương trình

```bash
python run.py
```

*Lưu ý: Cần chuẩn bị đầy đủ các file trọng số mô hình và cấu hình cần thiết trước khi chạy hệ thống.*

## 8. Định hướng phát triển

- Mở rộng bộ dữ liệu với nhiều điều kiện ánh sáng và môi trường khác nhau.
- Bổ sung thêm các loại bệnh trên cây cà chua.
- Tối ưu tốc độ suy luận và độ chính xác.
- Phát triển ứng dụng trên thiết bị di động.
- Nghiên cứu triển khai hệ thống nhận diện bệnh trong môi trường nông nghiệp thực tế.

---

**Project:** Detection Tomato

**Topic:** Tomato Leaf Disease Detection Using YOLO and CNN

**Repository:** https://github.com/20230711-alt/Detection-Tomato
