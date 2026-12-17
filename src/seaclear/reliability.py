"""Metriche di affidabilità per un insieme fisso di pixel validi."""

import numpy as np


def binary_entropy(probability):
    p = np.asarray(probability, dtype=np.float32)
    q = np.float32(1) - p
    tiny = np.finfo(np.float32).tiny
    return -(p * np.log2(np.maximum(p, tiny)) + q * np.log2(np.maximum(q, tiny)))


def ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else None


def coverage_row(coverage, accepted, totals):
    kept, errors, debris, bio, bio_errors = accepted
    return {"target_coverage": float(coverage), "coverage": float(kept / totals[0]),
            "risk": ratio(errors, kept), "error_capture": ratio(totals[1] - errors, totals[1]),
            "debris_coverage": ratio(debris, totals[2]), "bio_coverage": ratio(bio, totals[3]),
            "bio_fp_rate_retained": ratio(bio_errors, bio)}


def rank_uncertainty(uncertainty, errors, debris, bio, coverages, operating_coverage):
    """Accetta prima i punteggi più bassi, integrando i pari merito senza ordine spaziale."""
    uncertainty = np.asarray(uncertainty)
    flags = tuple(np.asarray(flag, dtype=bool) for flag in (errors, debris, bio))
    size = uncertainty.size
    if uncertainty.ndim != 1 or size == 0 or any(f.shape != uncertainty.shape for f in flags):
        raise ValueError("Attesi punteggi e maschere 1D non vuoti e allineati.")
    if not np.isfinite(uncertainty).all() or any(not 0 < c <= 1 for c in (*coverages, operating_coverage)):
        raise ValueError("Punteggi non finiti o copertura fuori da (0, 1].")
    order = np.argsort(uncertainty)
    ordered = uncertainty[order]
    starts = np.r_[0, np.flatnonzero(ordered[1:] != ordered[:-1]) + 1]
    sizes = np.diff(starts, append=size)
    errors, debris, bio = flags
    grouped = np.vstack([sizes, *(np.add.reduceat(f[order], starts, dtype=np.int64)
                                  for f in (errors, debris, bio, errors & bio))])
    cumulative = grouped.cumsum(axis=1)
    totals = cumulative[:, -1]

    def at_coverage(coverage, include_entire_tie=False):
        target = max(1, round(coverage * size))
        group = np.searchsorted(cumulative[0], target)
        if include_entire_tie:
            row = coverage_row(coverage, cumulative[:, group], totals)
            row["max_retained_score"] = float(ordered[starts[group]])
            return row
        earlier = cumulative[:, group] - grouped[:, group]
        fraction = (target - earlier[0]) / sizes[group]
        return coverage_row(coverage, earlier + grouped[:, group] * fraction, totals)

    group_errors = grouped[1]
    positives = int(totals[1])
    negatives = size - positives
    group_correct = sizes - group_errors
    correct_before_midpoint = cumulative[0] - cumulative[1] - .5 * group_correct
    auroc = ratio(np.dot(group_errors, correct_before_midpoint), positives * negatives)
    precision = group_errors[::-1].cumsum() / sizes[::-1].cumsum()
    ap = ratio(np.dot(group_errors[::-1], precision), positives)
    expected_errors_by_rank = np.repeat(group_errors / sizes, sizes)
    np.cumsum(expected_errors_by_rank, out=expected_errors_by_rank)
    expected_errors_by_rank /= np.arange(1, size + 1)
    summary = {"auroc": auroc, "average_precision": ap, "aurc": float(expected_errors_by_rank.mean())}
    return summary, [at_coverage(c) for c in coverages], at_coverage(operating_coverage, include_entire_tie=True)
