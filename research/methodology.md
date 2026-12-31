# Methodology

## Behaviour
15 features (`ml_engine/features.py`), median imputation, class weighting. Hyperparameters chosen by 3-fold CV on the
training split; the test split is used once. Isolation Forest is fitted on normal accounts only.
Explanations: SHAP when installed, otherwise median occlusion (not additive; correlated features can hide each other).

## Text
TF-IDF (1-2 grams) with logistic regression. Explanations are tf-idf times coefficient. The output is "uncertain" when
the top probability is below 0.5 or under half the words are known. This catches unfamiliar text, not every error.

## Coordination
Pair signals and weights: similar text 0.30, shared URL 0.25, synchronised posting 0.20, shared targets 0.15, similar
creation date 0.10. A link needs score >= 0.30 **and** at least two signals above their thresholds. Louvain forms groups;
DBSCAN on (1 - pair score) is a second opinion. Group score = mean pair score x (0.5 + 0.5 x cohesion) x size factor.
Weights and thresholds are hand-set, not learned.

## Risk
Weighted mean of behaviour (with 20% anomaly blend), content, graph and coordination; missing components are
re-normalised. Levels: critical >= .75, high >= .55, medium >= .35. "Evidence confidence" reflects component coverage and
agreement. Neither number is a probability of criminal activity.

## GNN
Two-layer mean-aggregator GraphSAGE (NumPy; PyG version provided). Inductive evaluation on an unseen graph. It is an
experiment for comparison and does **not** feed the live risk score.

## Research contribution
An inspectable multi-signal gate for coordination, a side-by-side individual vs group comparison, and a benign
hard-negative control that exposes false positives. This is an engineering study, not a claim of novelty.
