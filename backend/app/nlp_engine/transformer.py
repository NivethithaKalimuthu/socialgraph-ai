"""Optional BERT/DistilBERT inference. Used only when a fine-tuned checkpoint exists locally."""
from pathlib import Path


class TransformerClassifier:
    def __init__(self, path: Path):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForSequenceClassification.from_pretrained(path).eval()

    def predict(self, text: str) -> dict:
        enc = self.tokenizer(text, truncation=True, max_length=128, return_tensors="pt")
        with self.torch.no_grad():
            proba = self.model(**enc).logits.softmax(-1)[0].tolist()
        labels = self.model.config.id2label
        best = max(range(len(proba)), key=proba.__getitem__)
        return {"label": labels[best], "confidence": proba[best],
                "class_scores": {labels[i]: p for i, p in enumerate(proba)}}


def load_if_available(model_dir: Path):
    path = Path(model_dir) / "transformer"
    if not (path / "config.json").exists():
        return None
    try:
        return TransformerClassifier(path)
    except ImportError:
        return None
