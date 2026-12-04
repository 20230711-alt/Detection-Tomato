"""PyTorch inference adapters for the supplied timm checkpoints."""

import numpy as np
import time
from PIL import Image

from .cnn_model_tf import TomatoCNNClassifier


class TomatoTorchCNNClassifier(TomatoCNNClassifier):
    def __init__(self, model_path, model_name):
        import torch
        from torch import nn
        import timm

        checkpoint = torch.load(model_path, map_location="cpu", weights_only=True)
        self.model_name = model_name
        self.checkpoint_path = model_path
        self.class_names = checkpoint.get("class_names")
        if not self.class_names:
            raise ValueError("Checkpoint is missing its class_names metadata")

        if model_name == "efficientformer_l1":
            stored_name = checkpoint.get("model_name", "").lower()
            if "efficientformer_l1" not in stored_name:
                raise ValueError("Checkpoint metadata does not identify EfficientFormer-L1")
            model = timm.create_model(
                stored_name, pretrained=False, num_classes=len(self.class_names)
            )
            self.architecture_name = stored_name
        elif model_name == "efficientnetv2_b0":
            state = checkpoint.get("model_state_dict", {})
            stem = state.get("backbone.conv_stem.weight")
            if stem is None or tuple(stem.shape) != (32, 3, 3, 3):
                raise ValueError("Checkpoint does not match the expected EfficientNetV2-B0 stem")
            if not any("conv_exp.weight" in key for key in state):
                raise ValueError("Checkpoint is missing EfficientNetV2 fused expansion layers")

            num_classes = len(self.class_names)

            class EfficientNetV2B0Classifier(nn.Module):
                def __init__(self):
                    super().__init__()
                    self.backbone = timm.create_model(
                        "tf_efficientnetv2_b0",
                        pretrained=False,
                        num_classes=0,
                    )
                    self.head = nn.Sequential(
                        nn.BatchNorm1d(1280),
                        nn.Linear(1280, 512),
                        nn.ReLU(),
                        nn.Dropout(0.4),
                        nn.Linear(512, 256),
                        nn.ReLU(),
                        nn.Dropout(0.3),
                        nn.Linear(256, num_classes),
                    )

                def forward(self, inputs):
                    return self.head(self.backbone(inputs))

            model = EfficientNetV2B0Classifier()
            self.architecture_name = "tf_efficientnetv2_b0"
        else:
            raise ValueError(f"Unsupported PyTorch model: {model_name}")

        state_dict = checkpoint.get("model_state_dict")
        if not isinstance(state_dict, dict):
            raise ValueError("Checkpoint is missing model_state_dict")
        model.load_state_dict(state_dict, strict=True)
        self.model = model.cpu().eval()
        self._torch = torch
        self.parameter_count = sum(parameter.numel() for parameter in self.model.parameters())

    def predict(self, image):
        torch = self._torch
        image = image.convert("RGB").resize((224, 224))
        pixels = np.asarray(image, dtype=np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        pixels = (pixels - mean) / std
        batch = torch.from_numpy(pixels.transpose(2, 0, 1).copy()).unsqueeze(0)

        inference_started = time.perf_counter()
        with torch.inference_mode():
            logits = self.model(batch)
            if isinstance(logits, (tuple, list)):
                logits = sum(logits) / len(logits)
            probabilities = torch.softmax(logits.float(), dim=1)[0].cpu().numpy()
        inference_time_ms = round((time.perf_counter() - inference_started) * 1000, 2)

        if len(probabilities) != len(self.class_names):
            raise ValueError(
                f"Checkpoint output has {len(probabilities)} classes, "
                f"but checkpoint metadata has {len(self.class_names)}"
            )

        predicted_index = int(np.argmax(probabilities))
        predicted_class = self.class_names[predicted_index]
        top_indices = np.argsort(probabilities)[::-1][:5]
        top_predictions = [
            {
                "class": self.class_names[index],
                "class_vi": self.get_vietnamese_name(self.class_names[index]),
                "confidence": round(float(probabilities[index] * 100), 1),
            }
            for index in top_indices
        ]

        return {
            "class": predicted_class,
            "class_vi": self.get_vietnamese_name(predicted_class),
            "confidence": round(float(probabilities[predicted_index] * 100), 1),
            "advice": self.get_advice(predicted_class),
            "top_3": top_predictions[:3],
            "top_5": top_predictions,
            "cnn_original_class": predicted_class,
            "inference_time_ms": inference_time_ms,
            "input_tensor_shape": list(batch.shape),
        }
