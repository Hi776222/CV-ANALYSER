"""Precision, Recall et F1 pour l'évaluation du matching."""

from typing import Dict, List, Sequence


def precision_score(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> float:
    """Calculate precision."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")

    true_positives = sum(
        actual == 1 and predicted == 1
        for actual, predicted in zip(y_true, y_pred)
    )

    false_positives = sum(
        actual == 0 and predicted == 1
        for actual, predicted in zip(y_true, y_pred)
    )

    denominator = true_positives + false_positives
    return true_positives / denominator if denominator else 0.0


def recall_score(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> float:
    """Calculate recall."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")

    true_positives = sum(
        actual == 1 and predicted == 1
        for actual, predicted in zip(y_true, y_pred)
    )

    false_negatives = sum(
        actual == 1 and predicted == 0
        for actual, predicted in zip(y_true, y_pred)
    )

    denominator = true_positives + false_negatives
    return true_positives / denominator if denominator else 0.0


def f1_score(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> float:
    """Calculate F1-score."""
    precision = precision_score(y_true, y_pred)
    recall = recall_score(y_true, y_pred)

    if precision + recall == 0:
        return 0.0

    return 2 * precision * recall / (precision + recall)


def accuracy_score(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> float:
    """Calculate accuracy."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")

    if not y_true:
        return 0.0

    correct = sum(
        actual == predicted
        for actual, predicted in zip(y_true, y_pred)
    )

    return correct / len(y_true)


def evaluate_matching(
    y_true: Sequence[int],
    y_pred: Sequence[int],
) -> Dict[str, float]:
    """Return all main binary classification metrics."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length.")

    if any(value not in (0, 1) for value in list(y_true) + list(y_pred)):
        raise ValueError("Labels must be binary: 0 or 1.")

    return {
        "precision": round(precision_score(y_true, y_pred), 4),
        "recall": round(recall_score(y_true, y_pred), 4),
        "f1_score": round(f1_score(y_true, y_pred), 4),
        "accuracy": round(accuracy_score(y_true, y_pred), 4),
    }


def evaluate_match_scores(
    scores: Sequence[float],
    y_true: Sequence[int],
    threshold: float = 60.0,
) -> Dict[str, float]:
    """Convert match percentages to binary predictions and evaluate."""
    if len(scores) != len(y_true):
        raise ValueError("scores and y_true must have the same length.")

    if not 0 <= threshold <= 100:
        raise ValueError("threshold must be between 0 and 100.")

    predictions = [1 if score >= threshold else 0 for score in scores]

    return evaluate_matching(y_true, predictions)
