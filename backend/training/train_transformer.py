"""Fine-tune DistilBERT (default) or BERT. Requires requirements-ml.txt and model download access."""
import argparse
import json

import numpy as np
from sklearn.model_selection import train_test_split

from .adapters import text_file
from .common import MODELS, metrics


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True, help="SMSSpamCollection file or CSV with text,label")
    parser.add_argument("--model", default="distilbert-base-uncased")
    parser.add_argument("--epochs", type=int, default=3)
    args = parser.parse_args()
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments

    texts, labels = text_file(args.data)
    names = sorted(set(labels))
    y = [names.index(v) for v in labels]
    x_train, x_test, y_train, y_test = train_test_split(texts, y, test_size=0.2, stratify=y, random_state=42)
    x_train, x_val, y_train, y_val = train_test_split(x_train, y_train, test_size=0.1, stratify=y_train, random_state=42)
    tok = AutoTokenizer.from_pretrained(args.model)

    class Data(torch.utils.data.Dataset):
        def __init__(self, x, y):
            self.enc, self.y = tok(x, truncation=True, max_length=128, padding=True), y

        def __len__(self):
            return len(self.y)

        def __getitem__(self, i):
            return {**{k: torch.tensor(v[i]) for k, v in self.enc.items()}, "labels": torch.tensor(self.y[i])}

    model = AutoModelForSequenceClassification.from_pretrained(
        args.model, num_labels=len(names), id2label=dict(enumerate(names)), label2id={n: i for i, n in enumerate(names)})
    trainer = Trainer(model=model, train_dataset=Data(x_train, y_train), eval_dataset=Data(x_val, y_val),
                      args=TrainingArguments(output_dir=str(MODELS / "transformer_runs"), num_train_epochs=args.epochs,
                                             per_device_train_batch_size=16, learning_rate=2e-5, weight_decay=0.01,
                                             eval_strategy="epoch", save_strategy="epoch", load_best_model_at_end=True, seed=42))
    trainer.train()
    logits = trainer.predict(Data(x_test, y_test)).predictions
    p = np.exp(logits - logits.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    report = metrics(y_test, p.argmax(1), p[:, 1] if len(names) == 2 else p, list(range(len(names))))
    out = MODELS / "transformer"
    trainer.save_model(out)
    tok.save_pretrained(out)
    (MODELS / "transformer_metrics.json").write_text(
        json.dumps({"data_source": args.data, "selected_model": args.model, "models": {args.model: report}}, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
