"""Conteggi pixel e metriche binarie con denominatori espliciti."""

import numpy as np
from PIL import Image


def binary_counts(probability, target, valid, threshold=0.5):
    probability = np.asarray(probability)
    target, valid = np.asarray(target), np.asarray(valid)
    if probability.ndim != 2 or probability.shape != target.shape or target.shape != valid.shape:
        raise ValueError("Probabilita, target e validita devono essere mappe HW allineate.")
    if not np.isfinite(probability).all() or not ((probability >= 0) & (probability <= 1)).all():
        raise ValueError("Probabilita fuori [0,1] o non finite.")
    if not np.isin(target, (0, 1)).all() or not np.isin(valid, (0, 1)).all():
        raise ValueError("Target e validita devono avere valori 0/1.")
    if not np.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Soglia fuori [0,1].")
    prediction = probability >= threshold
    target, valid = target.astype(bool), valid.astype(bool)
    return {"tp": int((prediction & target & valid).sum()),
            "fp": int((prediction & ~target & valid).sum()),
            "fn": int((~prediction & target & valid).sum()),
            "tn": int((~prediction & ~target & valid).sum())}


def scores(counts):
    tp, fp, fn, tn = (counts[k] for k in ("tp", "fp", "fn", "tn"))
    def ratio(numerator, denominator):
        return numerator / denominator if denominator else None
    return {**counts, "valid_pixels": tp + fp + fn + tn,
            "iou": ratio(tp, tp + fp + fn), "dice": ratio(2 * tp, 2 * tp + fp + fn),
            "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn)}


def original_probability(probability, original_hw, resized_hw, padding_ltrb, size):
    """Accetta mappe originali o mappe quadrate, rimuove padding e riproietta."""
    probability = np.asarray(probability)
    if probability.ndim != 2 or not np.isfinite(probability).all():
        raise ValueError("Mappa di probabilita HW richiesta, con valori finiti.")
    if not ((probability >= 0) & (probability <= 1)).all():
        raise ValueError("Probabilita fuori intervallo.")
    if probability.shape == tuple(original_hw):
        return probability
    if probability.shape != (size, size):
        raise ValueError("La forma non corrisponde alla geometria dichiarata.")
    left, top, right, bottom = map(int, padding_ltrb)
    cropped = probability[top:size - bottom, left:size - right]
    if cropped.shape != tuple(resized_hw):
        raise ValueError("Padding e dimensioni ridimensionate incoerenti.")
    height, width = map(int, original_hw)
    return np.array(Image.fromarray(cropped.astype(np.float32)).resize(
        (width, height), Image.Resampling.BILINEAR))
