"""Test the judge before the loop: compare an evaluator with human labels."""
import json
import sys
from typing import Callable

from model import JudgeError


def check(evaluate_passes: Callable[[dict], bool], rows: list[dict]) -> dict:
    report = {"agree": [], "false_pass": [], "false_alarm": [], "error": []}
    for row in rows:
        try:
            passed = evaluate_passes(row)
        except JudgeError:
            report["error"].append(row["text"])
            continue
        if passed == row["should_pass"]:
            report["agree"].append(row["text"])
        else:
            report["false_pass" if passed else "false_alarm"].append(row["text"])
    return report


def load_rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


if __name__ == "__main__":
    from examples.customer_message import check_rules

    path = sys.argv[1] if len(sys.argv) > 1 else "data/labelled_messages.jsonl"
    rows = load_rows(path)
    report = check(lambda row: not check_rules(row["text"]), rows)
    print(f"Agree with people: {len(report['agree'])} of {len(rows)}")
    for kind in ("false_pass", "false_alarm"):
        print(f"{kind}: {len(report[kind])}")
        for text in report[kind]:
            print("  -", text)
