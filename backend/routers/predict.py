# backend/routers/predict.py
import io
import uuid
import os
import cv2
import json
import numpy as np
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
from sqlalchemy.orm import Session
from PIL import Image
from ultralytics import YOLO

from .. import models, auth
from ..cnn_model_tf import TomatoCNNClassifier
from ..database import get_db

# Tạo router - QUAN TRỌNG NHẤT
router = APIRouter(tags=["Prediction"])

# Khởi tạo model
MODEL_PATH = "runs/detect/runs/tomato_yolo26s/weights/best.pt"
yolo_model = YOLO(MODEL_PATH)

# Khởi tạo CNN
CNN_MODEL_PATH = "backend/best_model_fixed.keras"
CLASS_NAMES_PATH = "backend/class_names.json"

cnn_classifier = None
if os.path.exists(CNN_MODEL_PATH):
    try:
        cnn_classifier = TomatoCNNClassifier(
            model_path=CNN_MODEL_PATH,
            class_names_path=CLASS_NAMES_PATH
        )
        print("✅ CNN classifier ready")
    except Exception as e:
        print(f"⚠️ CNN not available: {e}")
else:
    print(f"⚠️ CNN model not found at {CNN_MODEL_PATH}")

DISEASE_INFO = {
    "Early Blight": {"vi": "Bệnh đốm sớm", "advice": "Phun Mancozeb hoặc Chlorothalonil. Cắt bỏ lá bệnh ngay.",
                     "color": "#f59e0b", "severity": "medium"},
    "Healthy": {"vi": "Lá khỏe mạnh", "advice": "Không phát hiện bệnh. Tiếp tục chăm sóc tốt!", "color": "#22c55e",
                "severity": "none"},
    "Late Blight": {"vi": "Bệnh mốc sương", "advice": "Nguy hiểm! Phun Metalaxyl ngay. Có thể lây lan nhanh.",
                    "color": "#ef4444", "severity": "high"},
    "Leaf Miner": {"vi": "Sâu vẽ bùa", "advice": "Phun thuốc Abamectin hoặc Spinosad. Loại bỏ lá bị hại.",
                   "color": "#f59e0b", "severity": "medium"},
    "Leaf Mold": {"vi": "Bệnh mốc lá", "advice": "Tăng thông gió, giảm độ ẩm. Phun Chlorothalonil.", "color": "#f59e0b",
                  "severity": "medium"},
    "Mosaic Virus": {"vi": "Virus khảm", "advice": "Không có thuốc trị! Nhổ bỏ cây bệnh. Kiểm soát rệp.",
                     "color": "#ef4444", "severity": "high"},
    "Septoria": {"vi": "Bệnh đốm Septoria", "advice": "Loại bỏ lá bệnh. Phun thuốc trừ nấm định kỳ.",
                 "color": "#f59e0b", "severity": "medium"},
    "Spider Mites": {"vi": "Nhện đỏ", "advice": "Phun Abamectin. Tăng độ ẩm.", "color": "#f59e0b",
                     "severity": "medium"},
    "Yellow Leaf Curl Virus": {"vi": "Virus xoăn vàng lá",
                               "advice": "Kiểm soát bọ trĩ và bọ phấn trắng. Nhổ bỏ cây nhiễm nặng.",
                               "color": "#ef4444", "severity": "high"},
}

os.makedirs("static/results", exist_ok=True)


@router.get("/cnn-status")
async def cnn_status():
    """Kiểm tra trạng thái CNN model"""
    return {
        "available": cnn_classifier is not None and cnn_classifier.model is not None,
        "model_path": CNN_MODEL_PATH if os.path.exists(CNN_MODEL_PATH) else None
    }


@router.post("/predict-cnn")
async def predict_cnn_only(
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """API riêng cho CNN classification"""
    if cnn_classifier is None or cnn_classifier.model is None:
        raise HTTPException(status_code=503, detail="CNN model not available")

    contents = await file.read()
    img = Image.open(io.BytesIO(contents)).convert("RGB")

    result = cnn_classifier.predict(img)

    # Lưu ảnh
    filename = f"cnn_{uuid.uuid4().hex}.jpg"
    save_path = f"static/results/{filename}"
    img.save(save_path)

    # Lưu history
    history = models.History(
        user_id=current_user.id,
        image_url=f"/static/results/{filename}",
        result=json.dumps(result, ensure_ascii=False),
        has_disease=result['class'] != 'Healthy'
    )
    db.add(history)
    db.commit()
    db.refresh(history)

    return {
        "success": True,
        "model": "cnn",
        "result": result,
        "history_id": history.id,
        "message": "Kết quả từ CNN (EfficientNet)"
    }


@router.post("/predict")
async def predict(
        file: UploadFile = File(...),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    contents = await file.read()
    img = Image.open(io.BytesIO(contents)).convert("RGB")
    img_np = np.array(img)

    results = yolo_model(img_np, conf=0.25, iou=0.45)[0]
    annotated = results.plot(line_width=2)

    yolo_detections = []
    for box in results.boxes:
        cls_id = int(box.cls[0])
        cls_name = yolo_model.names[cls_id]
        conf = float(box.conf[0])
        info = DISEASE_INFO.get(cls_name, {"vi": cls_name, "advice": "", "color": "#6b7280", "severity": "medium"})
        yolo_detections.append({
            "class": cls_name,
            "class_vi": info["vi"],
            "confidence": round(conf * 100, 1),
            "advice": info["advice"],
            "severity": info["severity"],
            "color": info["color"],
            "source": "yolo"
        })

    detections = yolo_detections.copy()
    detections.sort(key=lambda x: x["confidence"], reverse=True)
    has_disease = any(d["class"] != "Healthy" for d in detections)

    filename = f"{uuid.uuid4().hex}.jpg"
    save_path = f"static/results/{filename}"
    cv2.imwrite(save_path, cv2.cvtColor(annotated, cv2.COLOR_RGB2BGR))

    history = models.History(
        user_id=current_user.id,
        image_url=f"/static/results/{filename}",
        result=json.dumps(detections, ensure_ascii=False),
        has_disease=has_disease,
    )
    db.add(history)
    db.commit()
    db.refresh(history)

    return {
        "image_url": f"/static/results/{filename}",
        "detections": detections,
        "total": len(detections),
        "has_disease": has_disease,
        "history_id": history.id,
        "cnn_enabled": cnn_classifier is not None and cnn_classifier.model is not None
    }