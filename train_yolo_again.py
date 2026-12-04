"""Huấn luyện lại YOLO theo cấu hình của project Tien_DATN.

Chạy từ thư mục gốc project:
    .venv\Scripts\python.exe train_yolo_again.py

Có thể chỉ định thiết bị:
    .venv\Scripts\python.exe train_yolo_again.py --device 0
    .venv\Scripts\python.exe train_yolo_again.py --device cpu
"""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent
CHECKPOINT = ROOT / "yolo26s.pt"
DATA_YAML = ROOT / "yolo_aug_data" / "data.yaml"
OUTPUT_PROJECT = ROOT / "runs" / "detect"


def main() -> None:
    parser = argparse.ArgumentParser(description="Huấn luyện lại YOLO theo cấu hình đồ án Tien_DATN.")
    parser.add_argument(
        "--device",
        default="auto",
        help="auto tự chọn GPU nếu có, nếu không dùng CPU; hoặc nhập 0/cpu.",
    )
    parser.add_argument("--epochs", type=int, default=100, help="Số epoch tối đa (đồ án: 100).")
    parser.add_argument(
        "--project",
        type=Path,
        default=OUTPUT_PROJECT,
        help=f"Thư mục lưu kết quả (mặc định: {OUTPUT_PROJECT}).",
    )
    args = parser.parse_args()

    if not CHECKPOINT.is_file():
        raise SystemExit(f"Không tìm thấy checkpoint pretrained: {CHECKPOINT}")
    if not DATA_YAML.is_file():
        raise SystemExit(f"Không tìm thấy cấu hình dataset: {DATA_YAML}")

    if args.device.lower() == "auto":
        device: int | str = 0 if torch.cuda.is_available() else "cpu"
    elif args.device.isdigit():
        device = int(args.device)
    else:
        device = args.device

    if device == "cpu":
        print("Đang dùng CPU; huấn luyện đủ 100 epoch có thể mất rất lâu.")
    else:
        print(f"Đang dùng thiết bị: {device}")

    print(f"Checkpoint pretrained: {CHECKPOINT}")
    print(f"Dataset tăng cường: {DATA_YAML}")
    print(f"Thư mục lưu lượt train mới: {args.project / 'tomato_yolo26s_retrain'}")

    model = YOLO(str(CHECKPOINT))
    model.train(
        data=str(DATA_YAML),
        epochs=args.epochs,
        patience=20,
        batch=8,
        imgsz=640,
        device=device,
        workers=8,
        project=str(args.project),
        name="tomato_yolo26s_retrain",
        exist_ok=False,
        pretrained=True,
        resume=False,
        optimizer="auto",
        seed=0,
        deterministic=True,
        close_mosaic=10,
        amp=True,
        val=True,
        plots=True,
        save=True,
    )


if __name__ == "__main__":
    main()
