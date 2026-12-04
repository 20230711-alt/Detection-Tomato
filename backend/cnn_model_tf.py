# backend/cnn_model_tf.py
import os
import json
import time
import numpy as np
from PIL import Image

os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

import tensorflow as tf
from tensorflow.keras.applications.efficientnet import preprocess_input

tf.get_logger().setLevel('ERROR')


class TomatoCNNClassifier:
    def __init__(self, model_path=None, class_names_path=None, model_name="efficientnet_b0"):
        self.model = None
        self.class_names = []
        self.model_name = model_name
        self.checkpoint_path = model_path
        self.architecture_name = "EfficientNetB0"

        if model_path and os.path.exists(model_path):
            self.load_model(model_path, class_names_path)
        else:
            print(f"⚠️ CNN model not found at {model_path}")

    def load_model(self, model_path, class_names_path=None):
        try:
            # Load model - hỗ trợ cả .h5 và .keras
            self.model = tf.keras.models.load_model(model_path, compile=False)
            self._validate_architecture()
            self.parameter_count = int(self.model.count_params())
            print(f"✅ CNN model loaded from {model_path}")

            # Load class names
            if class_names_path and os.path.exists(class_names_path):
                with open(class_names_path, 'r', encoding='utf-8') as f:
                    self.class_names = json.load(f)
            else:
                # Class names mới từ dataset đã train
                self.class_names = [
                    'Early Blight', 'Healthy', 'Late Blight',
                    'Leaf Miner', 'Leaf Mold', 'Mosaic Virus',
                    'Septoria', 'Spider Mites', 'Yellow Leaf Curl Virus'
                ]

            print(f"   Classes: {self.class_names}")

        except Exception as e:
            print(f"❌ CNN load error: {e}")
            self.model = None

    def _validate_architecture(self):
        expected_markers = {
            "efficientnet_b0": ("efficientnetb0", "efficientnet-b0"),
        }
        model_text = (self.model.to_json() + " " + self.model.name).lower()
        if not any(marker in model_text for marker in expected_markers[self.model_name]):
            raise ValueError(f"Checkpoint architecture does not match {self.model_name}")

    def map_to_yolo_class(self, cnn_class):
        """Class names mới đã khớp với YOLO, không cần map"""
        return cnn_class

    def get_vietnamese_name(self, yolo_class):
        """Get Vietnamese name for display"""
        vi_mapping = {
            'Early Blight': 'Bệnh đốm sớm',
            'Healthy': 'Lá khỏe mạnh',
            'Late Blight': 'Bệnh mốc sương',
            'Leaf Miner': 'Sâu vẽ bùa',
            'Leaf Mold': 'Bệnh mốc lá',
            'Mosaic Virus': 'Virus khảm',
            'Septoria': 'Bệnh đốm Septoria',
            'Spider Mites': 'Nhện đỏ',
            'Yellow Leaf Curl Virus': 'Virus xoăn vàng lá'
        }
        return vi_mapping.get(yolo_class, yolo_class)

    def get_advice(self, yolo_class):
        """Get advice for the disease"""
        advice_mapping = {
            'Early Blight': 'Phun Mancozeb hoặc Chlorothalonil. Cắt bỏ lá bệnh ngay.',
            'Healthy': 'Không phát hiện bệnh. Tiếp tục chăm sóc tốt!',
            'Late Blight': 'Nguy hiểm! Phun Metalaxyl ngay. Có thể lây lan nhanh.',
            'Leaf Miner': 'Phun thuốc Abamectin hoặc Spinosad. Loại bỏ lá bị hại.',
            'Leaf Mold': 'Tăng thông gió, giảm độ ẩm. Phun Chlorothalonil.',
            'Mosaic Virus': 'Không có thuốc trị! Nhổ bỏ cây bệnh. Kiểm soát rệp.',
            'Septoria': 'Loại bỏ lá bệnh. Phun thuốc trừ nấm định kỳ.',
            'Spider Mites': 'Phun Abamectin. Tăng độ ẩm.',
            'Yellow Leaf Curl Virus': 'Kiểm soát bọ trĩ và bọ phấn trắng. Nhổ bỏ cây nhiễm nặng.'
        }
        return advice_mapping.get(yolo_class, 'Tham khảo ý kiến chuyên gia')

    def preprocess_image(self, image):
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        image = image.convert("RGB").resize((224, 224))
        img_array = np.asarray(image, dtype=np.float32)
        if len(img_array.shape) == 2:
            img_array = np.stack([img_array] * 3, axis=-1)
        elif img_array.shape[2] == 4:
            img_array = img_array[:, :, :3]
        img_array = preprocess_input(img_array)
        return np.expand_dims(img_array, axis=0)

    def predict(self, image):
        if self.model is None:
            return None

        processed_img = self.preprocess_image(image)
        inference_started = time.perf_counter()
        predictions = self.model(processed_img, training=False).numpy()[0]
        inference_time_ms = round((time.perf_counter() - inference_started) * 1000, 2)

        predicted_class_idx = np.argmax(predictions)
        confidence = float(predictions[predicted_class_idx] * 100)

        if len(self.class_names) != len(predictions):
            raise ValueError(
                f"Checkpoint output has {len(predictions)} classes, "
                f"but class_names.json has {len(self.class_names)}"
            )

        cnn_class = self.class_names[predicted_class_idx]
        yolo_class = self.map_to_yolo_class(cnn_class)

        # Top 3 predictions
        top_indices = np.argsort(predictions)[::-1][:5]
        top_predictions = []
        for idx in top_indices:
            top_cnn_class = self.class_names[idx]
            top_yolo_class = self.map_to_yolo_class(top_cnn_class)
            top_predictions.append({
                'class': top_yolo_class,
                'class_vi': self.get_vietnamese_name(top_yolo_class),
                'confidence': round(float(predictions[idx] * 100), 1)
            })

        return {
            'class': yolo_class,
            'class_vi': self.get_vietnamese_name(yolo_class),
            'confidence': round(confidence, 1),
            'advice': self.get_advice(yolo_class),
            'top_3': top_predictions[:3],
            'top_5': top_predictions,
            'cnn_original_class': cnn_class,
            'inference_time_ms': inference_time_ms,
            'input_tensor_shape': list(processed_img.shape),
        }
