# backend/routers/predict.py
import io
import uuid
import os
import cv2
import json
import time
import logging
import importlib.util
import numpy as np
from pathlib import Path
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException, Form
from sqlalchemy.orm import Session
from PIL import Image
from ultralytics import YOLO

from .. import models, auth
from ..cnn_model_tf import TomatoCNNClassifier
from ..database import get_db

router = APIRouter(tags=["Prediction"])
logger = logging.getLogger(__name__)

MODEL_PATH = "runs/detect/runs/tomato_yolo26s/weights/best.pt"
yolo_model = YOLO(MODEL_PATH)

BACKEND_DIR = Path(__file__).resolve().parents[1]
CLASS_NAMES_PATH = BACKEND_DIR / "class_names.json"
CNN_MODELS = {
    "efficientnet_b0": {"label": "EfficientNet-B0", "path": BACKEND_DIR / "best_model_fixed.keras", "framework": "tensorflow"},
    "efficientnetv2_b0": {"label": "EfficientNetV2-B0", "path": BACKEND_DIR / "efficientnetv2_b0.pth", "framework": "pytorch"},
    "efficientformer_l1": {"label": "EfficientFormer-L1", "path": BACKEND_DIR / "efficientformer_l1.pth", "framework": "pytorch"},
}
cnn_classifiers = {}


def get_cnn_classifier(model_name):
    config = CNN_MODELS[model_name]
    if not config["path"].is_file():
        return None
    if model_name not in cnn_classifiers:
        try:
            if config["framework"] == "pytorch":
                from ..cnn_model_torch import TomatoTorchCNNClassifier
                cnn_classifiers[model_name] = TomatoTorchCNNClassifier(
                    model_path=str(config["path"]), model_name=model_name
                )
            else:
                cnn_classifiers[model_name] = TomatoCNNClassifier(
                    model_path=str(config["path"]),
                    class_names_path=str(CLASS_NAMES_PATH),
                    model_name=model_name,
                )
            logger.info(
                "CNN checkpoint loaded: requested=%s architecture=%s path=%s parameters=%s",
                model_name,
                cnn_classifiers[model_name].architecture_name,
                cnn_classifiers[model_name].checkpoint_path,
                cnn_classifiers[model_name].parameter_count,
            )
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Could not load {config['label']}: {exc}") from exc
    else:
        logger.info("CNN model cache hit: requested=%s", model_name)
    classifier = cnn_classifiers[model_name]
    if classifier.model is None:
        raise HTTPException(status_code=503, detail=f"Checkpoint for {config['label']} is invalid or could not be loaded.")
    return classifier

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
    """Return availability and expected checkpoint path for each CNN architecture."""
    return {
        "models": {
            name: {
                "label": config["label"],
                "available": config["path"].is_file()
                and (config["framework"] != "pytorch" or importlib.util.find_spec("timm") is not None),
                "checkpoint_found": config["path"].is_file(),
                "reason": (
                    "Checkpoint file not found"
                    if not config["path"].is_file()
                    else "PyTorch dependency 'timm' is not installed"
                    if config["framework"] == "pytorch" and importlib.util.find_spec("timm") is None
                    else None
                ),
                "model_path": str(config["path"].relative_to(BACKEND_DIR.parent)) if config["path"].is_file() else None,
                "expected_path": str(config["path"].relative_to(BACKEND_DIR.parent)),
            }
            for name, config in CNN_MODELS.items()
        },
        "available": CNN_MODELS["efficientnet_b0"]["path"].is_file(),
    }


@router.post("/predict-cnn")
async def predict_cnn_only(
        file: UploadFile = File(...),
        model_name: str = Form("efficientnet_b0"),
        db: Session = Depends(get_db),
        current_user: models.User = Depends(auth.get_current_user)
):
    """Classify an image with the explicitly selected CNN checkpoint."""
    if model_name not in CNN_MODELS:
        raise HTTPException(status_code=400, detail=f"Invalid model_name. Choose one of: {', '.join(CNN_MODELS)}")
    logger.info("CNN prediction requested: model_name=%s", model_name)
    cnn_classifier = get_cnn_classifier(model_name)
    if cnn_classifier is None:
        expected = CNN_MODELS[model_name]["path"].relative_to(BACKEND_DIR.parent)
        raise HTTPException(status_code=503, detail=f"Missing checkpoint for {CNN_MODELS[model_name]['label']}: {expected}")

    contents = await file.read()
    try:
        img = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Uploaded file is not a valid image.") from exc

    started_at = time.perf_counter()
    result = cnn_classifier.predict(img)
    processing_time_ms = round((time.perf_counter() - started_at) * 1000, 2)
    result["processing_time_ms"] = processing_time_ms
    result["model_name"] = model_name
    result["model_label"] = CNN_MODELS[model_name]["label"]
    result["architecture_name"] = cnn_classifier.architecture_name
    result["checkpoint_path"] = str(cnn_classifier.checkpoint_path)
    result["parameter_count"] = cnn_classifier.parameter_count
    logger.info(
        "CNN prediction complete: requested=%s architecture=%s checkpoint=%s input_shape=%s parameters=%d inference_ms=%.2f total_ms=%.2f top5=%s",
        model_name,
        cnn_classifier.architecture_name,
        cnn_classifier.checkpoint_path,
        result.get("input_tensor_shape"),
        cnn_classifier.parameter_count,
        result.get("inference_time_ms", 0),
        processing_time_ms,
        json.dumps(result.get("top_5", []), ensure_ascii=False),
    )

    filename = f"cnn_{uuid.uuid4().hex}.jpg"
    save_path = f"static/results/{filename}"
    img.save(save_path)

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
        "model_name": model_name,
        "model_label": CNN_MODELS[model_name]["label"],
        "result": result,
        "history_id": history.id,
        "message": f"CNN result ({CNN_MODELS[model_name]['label']})"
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
        "cnn_enabled": CNN_MODELS["efficientnet_b0"]["path"].is_file()
    }
