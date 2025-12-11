"""
This script provides helper functions to evaluate the accuracy of an invoice
information extraction system against a labelled ground‑truth dataset.  It
expects two directories: one containing the JSON outputs produced by your
extraction code and another containing the corresponding ground‑truth JSON
annotations.  Each JSON file should share the same filename in both
directories.  The script will compare values for a predefined set of invoice
fields and compute per‑field accuracy as well as an overall micro‑averaged
precision, recall and F1 score.

To run the evaluation, invoke the module as follows:

```bash
python evaluate_accuracy.py --pred-dir path/to/predictions --gt-dir path/to/ground_truth
```

The script prints the results to the console.  You can also import the
`evaluate_dataset` function into your own code for programmatic use.
"""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from typing import Dict, Iterable, List, Tuple


def load_json_files(directory: str) -> Dict[str, Dict[str, object]]:
    """Load all JSON files in a directory and return a mapping from filename to
    the parsed JSON dictionary.  The filenames are taken without the
    directory prefix (e.g., `invoice_001.json`).

    :param directory: Path to a directory containing JSON files.
    :return: Mapping of filename to loaded JSON data.
    """
    data: Dict[str, Dict[str, object]] = {}
    for entry in os.listdir(directory):
        if not entry.lower().endswith(".json"):
            continue
        file_path = os.path.join(directory, entry)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data[entry] = json.load(f)
        except Exception as exc:
            raise RuntimeError(f"Failed to read {file_path}: {exc}")
    return data


def compare_fields(
    pred: Dict[str, object], gt: Dict[str, object], fields: Iterable[str]
) -> Tuple[int, int]:
    """Compare the values of specific fields between a prediction and ground truth.

    :param pred: Dictionary of predicted invoice fields.
    :param gt: Dictionary of ground‑truth invoice fields.
    :param fields: Iterable of field names to compare.
    :return: Tuple (num_correct, num_total) counting how many fields match and
        the total number of fields compared.
    """
    correct = 0
    total = 0
    for field in fields:
        total += 1
        if pred.get(field) == gt.get(field):
            correct += 1
    return correct, total


def evaluate_dataset(
    pred_dir: str,
    gt_dir: str,
    fields: Iterable[str] | None = None,
) -> Dict[str, object]:
    """Evaluate predictions against ground truth across a dataset.

    :param pred_dir: Directory containing prediction JSON files.
    :param gt_dir: Directory containing ground‑truth JSON files.
    :param fields: Optional list of fields to evaluate.  If not provided,
        fields present in the first ground‑truth file will be used.
    :return: Dictionary containing per‑field accuracy and overall precision,
        recall and F1 score.
    """
    preds = load_json_files(pred_dir)
    gts = load_json_files(gt_dir)

    if not preds:
        raise ValueError(f"No JSON files found in prediction directory: {pred_dir}")
    if not gts:
        raise ValueError(f"No JSON files found in ground‑truth directory: {gt_dir}")

    # Determine which files we have in common
    common_files = set(preds.keys()) & set(gts.keys())
    if not common_files:
        raise ValueError(
            f"No matching JSON filenames between {pred_dir} and {gt_dir}" +
            f"\nPredictions: {sorted(preds.keys())}" +
            f"\nGround truth: {sorted(gts.keys())}"
        )

    # Determine the list of fields to evaluate
    if fields is None:
        # Use keys from the first ground‑truth file as field names
        sample_gt = next(iter(gts.values()))
        fields = list(sample_gt.keys())
    else:
        fields = list(fields)

    # Initialise counters
    per_field_correct: Dict[str, int] = {field: 0 for field in fields}
    per_field_total: Dict[str, int] = {field: 0 for field in fields}

    for filename in sorted(common_files):
        pred = preds[filename]
        gt = gts[filename]
        for field in fields:
            per_field_total[field] += 1
            if pred.get(field) == gt.get(field):
                per_field_correct[field] += 1

    # Compute per‑field accuracy
    per_field_accuracy: Dict[str, float] = {}
    for field in fields:
        total = per_field_total[field]
        correct = per_field_correct[field]
        per_field_accuracy[field] = correct / total if total > 0 else 0.0

    # Compute micro‑averaged precision, recall and F1
    total_correct = sum(per_field_correct.values())
    total_fields = sum(per_field_total.values())
    micro_precision = total_correct / total_fields
    micro_recall = micro_precision  # In this simple setup precision equals recall
    micro_f1 = micro_precision  # For exact matches F1 is the same as accuracy

    return {
        "per_field_accuracy": per_field_accuracy,
        "micro_precision": micro_precision,
        "micro_recall": micro_recall,
        "micro_f1": micro_f1,
        "num_documents": len(common_files),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate invoice extraction accuracy.")
    parser.add_argument(
        "--pred-dir",
        required=True,
        help="Directory containing JSON files predicted by your extraction system.",
    )
    parser.add_argument(
        "--gt-dir",
        required=True,
        help="Directory containing ground‑truth JSON annotation files.",
    )
    parser.add_argument(
        "--fields",
        nargs="*",
        default=None,
        help=(
            "List of invoice fields to evaluate.  If not provided, all fields from the first"
            " ground‑truth JSON will be used."
        ),
    )
    args = parser.parse_args()
    result = evaluate_dataset(args.pred_dir, args.gt_dir, args.fields)
    print("\nEvaluation summary:\n")
    print(f"Number of documents evaluated: {result['num_documents']}")
    print("\nPer‑field accuracy:")
    for field, acc in result["per_field_accuracy"].items():
        print(f"  {field}: {acc:.3f}")
    print("\nMicro‑averaged precision/recall/F1 (exact match across all fields):")
    print(f"  Precision: {result['micro_precision']:.3f}")
    print(f"  Recall:    {result['micro_recall']:.3f}")
    print(f"  F1-score:  {result['micro_f1']:.3f}")


if __name__ == "__main__":
    main()