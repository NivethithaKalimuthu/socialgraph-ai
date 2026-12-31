# Evaluation

**All numbers below come from synthetic data.** They show the pipelines work and say nothing about real-world accuracy.
Regenerate with `python -m training.train_all`.

## Behaviour
Data: synthetic (seeds 100-105)

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FPR | FNR |
|---|---|---|---|---|---|---|---|
| random_forest | 0.9934 | 1.0 | 0.9706 | 0.9851 | 0.9995 | 0.0 | 0.0294 |
| xgboost | not trained: xgboost is not installed |||||||
| isolation_forest | 0.882 | 0.6905 | 0.8529 | 0.7632 | 0.9375 | 0.1097 | 0.1471 |

## Text
Data: synthetic templates, held-out templates as test set

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FPR | FNR |
|---|---|---|---|---|---|---|---|
| majority_class | 0.2727 | 0.0545 | 0.2 | 0.0857 | - | 0.2 | 0.8 |
| tfidf_logreg | 0.4621 | 0.3416 | 0.4417 | 0.3621 | 0.7835 | 0.1324 | 0.5583 |
| distilbert | not trained: run python -m training.train_transformer |||||||
| bert | not trained: run python -m training.train_transformer --model bert-base-uncased |||||||

## Graph
Data: synthetic graphs: train seed 200, validation 201, test 202

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | FPR | FNR |
|---|---|---|---|---|---|---|---|
| features_only_logreg | 0.9951 | 0.9783 | 1.0 | 0.989 | 1.0 | 0.0063 | 0.0 |
| numpy_graphsage | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0.0 | 0.0 |
| pyg_graphsage | not trained: requires torch-geometric, run python -m training.train_pyg |||||||

Group level (5 synthetic graphs): pair_precision = 0.766, pair_recall = 1.0, nmi = 0.9885, benign_club_false_positive_rate = 1.0, graphs = 5

## Reading the results
- Behaviour and GNN scores are near perfect because synthetic classes are easy to separate.
- Text F1 is poor on held-out templates: with so little wording variety the baseline does not generalise. Train on real labelled text before relying on it.
- The benign fan club (same link, same time) was flagged in every test graph. Coordination is a lead for review, never a verdict.

Confusion matrices are in `backend/saved_models/*_metrics.json`.
