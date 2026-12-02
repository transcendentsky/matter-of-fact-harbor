#!/usr/bin/env python3
"""Score one Matter-of-Fact claim from /app/answer.txt against the gold label."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def last_json_object(text: str) -> dict | None:
    """Return the last balanced {...} object that parses as JSON."""
    decoder = json.JSONDecoder()
    found: dict | None = None
    i = 0
    while True:
        start = text.find("{", i)
        if start < 0:
            break
        try:
            obj, end = decoder.raw_decode(text[start:])
        except json.JSONDecodeError:
            i = start + 1
            continue
        if isinstance(obj, dict):
            found = obj
        i = start + end
    return found


def coerce_bool(value) -> bool | None:
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"true", "feasible", "yes", "1"}:
            return True
        if text in {"false", "infeasible", "no", "0"}:
            return False
    return None


def parse_label(content: str) -> tuple[bool | None, str]:
    obj = last_json_object(content)
    if isinstance(obj, dict):
        for key in ("claim_true_or_false", "label", "prediction", "claim_label", "is_true", "feasible"):
            if key in obj:
                label = coerce_bool(obj[key])
                if label is not None:
                    return label, f"json:{key}"
    match = re.search(r'"?claim_true_or_false"?\s*:\s*(true|false)\b', content, re.IGNORECASE)
    if match:
        return match.group(1).lower() == "true", "regex"
    return None, "missing"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--answer", default="/app/answer.txt")
    ap.add_argument("--reference", default="/tests/reference.json")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    reference = json.loads(Path(args.reference).read_text(encoding="utf-8"))
    gold = bool(reference["gold_label"])
    answer_path = Path(args.answer)
    text = answer_path.read_text(encoding="utf-8", errors="replace") if answer_path.is_file() else ""
    label, source = parse_label(text)
    reward = 1.0 if (label is not None and label == gold) else 0.0
    if label is None:
        reason = "no parseable claim_true_or_false in answer.txt"
    elif label == gold:
        reason = f"parsed {label} from {source}; matches gold"
    else:
        reason = f"parsed {label} from {source}; gold is {gold}"
    payload = {
        "claim_id": reference.get("claim_id"),
        "split": reference.get("split"),
        "reward": reward,
        "gold_label": gold,
        "parsed_label": label,
        "label_source": source,
        "answer_present": answer_path.is_file(),
        "reason": reason,
    }
    Path(args.output).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
