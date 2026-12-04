"""Huấn luyện EfficientNetB0 theo notebookcnn.ipynb của đồ án Tien_DATN.

Cấu trúc dataset cần có:
    cnn_dataset/train/<ten_lop>/*.jpg
    cnn_dataset/val/<ten_lop>/*.jpg
    cnn_dataset/test/<ten_lop>/*.jpg

Ví dụ chạy trên Colab:
    python train_efficientnet_again.py \
      --data /content/Linh_train/cnn_dataset \
      --output /content/drive/MyDrive/Linh_train/efficientnet_output
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train head rồi fine-tune EfficientNetB0 theo notebook đồ án."
    )
    parser.add_argument(
        "--data",
        type=Path,
        default=ROOT / "cnn_dataset",
        help="Thư mục chứa train/, val/, test/; mỗi split có thư mục con theo lớp.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "efficientnet_output",
        help="Thư mục lưu model và kết quả.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataset = args.data.resolve()
    output = args.output.resolve()

    for split in ("train", "val", "test"):
        split_dir = dataset / split
        if not split_dir.is_dir():
            raise SystemExit(f"Không tìm thấy thư mục dữ liệu: {split_dir}")

    try:
        import numpy as np
        import tensorflow as tf
        from tensorflow.keras import callbacks, layers, models
        from tensorflow.keras.applications import EfficientNetB0
        from tensorflow.keras.applications.efficientnet import preprocess_input
        from tensorflow.keras.preprocessing.image import ImageDataGenerator
    except ImportError as exc:
        raise SystemExit("Môi trường cần có TensorFlow để train EfficientNetB0.") from exc

    output.mkdir(parents=True, exist_ok=True)
    img_size = 224
    batch_size = 32

    # Tăng cường ảnh chỉ áp dụng cho tập train, đúng theo notebook đồ án.
    train_datagen = ImageDataGenerator(
        preprocessing_function=preprocess_input,
        rotation_range=20,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.2,
        horizontal_flip=True,
        fill_mode="nearest",
    )
    val_datagen = ImageDataGenerator(preprocessing_function=preprocess_input)

    train_gen = train_datagen.flow_from_directory(
        str(dataset / "train"),
        target_size=(img_size, img_size),
        batch_size=batch_size,
        class_mode="categorical",
        shuffle=True,
    )
    val_gen = val_datagen.flow_from_directory(
        str(dataset / "val"),
        target_size=(img_size, img_size),
        batch_size=batch_size,
        class_mode="categorical",
        shuffle=False,
    )

    class_names = list(train_gen.class_indices.keys())
    if len(class_names) != 9:
        raise SystemExit(f"Notebook đồ án cấu hình 9 lớp, nhưng dataset có {len(class_names)} lớp.")
    if class_names != list(val_gen.class_indices.keys()):
        raise SystemExit("Tên lớp hoặc thứ tự lớp giữa train và val không khớp.")

    print("Lớp theo thứ tự đầu ra của model:", class_names)
    print(f"Số ảnh train: {train_gen.samples}; validation: {val_gen.samples}")

    # Dùng trọng số EfficientNetB0 pretrained trên ImageNet, đóng băng backbone ban đầu.
    base_model = EfficientNetB0(
        weights="imagenet",
        include_top=False,
        input_shape=(img_size, img_size, 3),
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(img_size, img_size, 3))
    x = base_model(inputs, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dense(512, activation="relu")(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(256, activation="relu")(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(len(class_names), activation="softmax")(x)
    model = models.Model(inputs, outputs)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    best_model_path = output / "best_model.keras"
    cb_list = [
        callbacks.ModelCheckpoint(
            str(best_model_path),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        callbacks.EarlyStopping(
            monitor="val_accuracy",
            patience=5,
            restore_best_weights=True,
            verbose=1,
        ),
        callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.3,
            patience=3,
            min_lr=1e-6,
            verbose=1,
        ),
    ]

    print("=== Giai đoạn 1: train các lớp phân loại mới (tối đa 10 epoch) ===")
    history1 = model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=10,
        callbacks=cb_list,
    )

    # Mở 30 layer cuối của backbone và fine-tune với learning rate nhỏ.
    base_model.trainable = True
    for layer in base_model.layers[:-30]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-5),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    print("=== Giai đoạn 2: fine-tune 30 layer cuối (tối đa 15 epoch) ===")
    history2 = model.fit(
        train_gen,
        validation_data=val_gen,
        epochs=15,
        callbacks=cb_list,
    )

    # Đánh giá trên validation và lưu model tốt nhất cùng danh sách lớp.
    best_model = tf.keras.models.load_model(best_model_path)
    val_gen.reset()
    val_loss, val_accuracy = best_model.evaluate(val_gen, verbose=1)
    best_model.save(output / "best_model.h5")
    (output / "class_names.json").write_text(
        json.dumps(class_names, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Lưu lịch sử train để xem diễn biến accuracy/loss của hai giai đoạn.
    import matplotlib.pyplot as plt

    accuracy = history1.history["accuracy"] + history2.history["accuracy"]
    val_accuracy_history = history1.history["val_accuracy"] + history2.history["val_accuracy"]
    loss = history1.history["loss"] + history2.history["loss"]
    val_loss_history = history1.history["val_loss"] + history2.history["val_loss"]
    phase_boundary = len(history1.history["accuracy"])

    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    axes[0].plot(accuracy, label="Train accuracy")
    axes[0].plot(val_accuracy_history, label="Validation accuracy")
    axes[0].axvline(phase_boundary, color="red", linestyle="--", label="Bắt đầu fine-tune")
    axes[0].set_title("Accuracy")
    axes[0].legend()
    axes[1].plot(loss, label="Train loss")
    axes[1].plot(val_loss_history, label="Validation loss")
    axes[1].axvline(phase_boundary, color="red", linestyle="--", label="Bắt đầu fine-tune")
    axes[1].set_title("Loss")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(output / "training_history.png")
    plt.close(fig)

    metrics = {"val_loss": float(val_loss), "val_accuracy": float(val_accuracy)}
    (output / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Validation accuracy: {val_accuracy:.4%}")
    print(f"Model tốt nhất: {best_model_path}")
    print(f"Kết quả đã lưu tại: {output}")


if __name__ == "__main__":
    main()
