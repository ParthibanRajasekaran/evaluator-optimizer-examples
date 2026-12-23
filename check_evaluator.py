"""Test the judge before the loop: compare an evaluator with human labels."""
import json
import sys
from typing import Callable

from loop import Verdict
from model import JudgeError


def check(evaluate: Callable[[dict], Verdict], rows: list[dict]) -> dict:
    """Sort rows by outcome. Each entry is (text, reasons the evaluator gave)."""
    report = {"agree": [], "false_pass": [], "false_alarm": [], "error": []}
    for row in rows:
        try:
            verdict = evaluate(row)
        except JudgeError as err:
            report["error"].append((row["text"], [str(err)]))
            continue
        if verdict.passed == row["should_pass"]:
            kind = "agree"
        else:
            kind = "false_pass" if verdict.passed else "false_alarm"
        report[kind].append((row["text"], verdict.issues))
    return report


def print_report(report: dict) -> None:
    total = sum(len(entries) for entries in report.values())
    print(f"Agree with people: {len(report['agree'])} of {total}")
    for kind in ("false_pass", "false_alarm", "error"):
        print(f"{kind}: {len(report[kind])}")
        for text, reasons in report[kind]:
            print("  -", text)
            for reason in reasons:
                print("    reason:", reason)


def load_rows(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


if __name__ == "__main__":
    from examples.customer_message import check_rules

    def rules_only(row):
        issues = check_rules(row["text"])
        return Verdict(0.0 if issues else 1.0, issues)

    path = sys.argv[1] if len(sys.argv) > 1 else "data/labelled_messages.jsonl"
    print_report(check(rules_only, load_rows(path)))
