"""AI review of eight prewritten messages. Run python relabel.py.
Compare against the notes alone and against notes plus the task.
Labels are non-blind, not independent human annotations.
"""
import csv
from check_evaluator import check, load_rows
from examples.customer_message import check_rules
from loop import Verdict

NOTES_ONLY = [False] * 8
WITH_BRIEF = [True, True, True, False, False, False, False, False]
REASONS = [
    "Replacement appears only in the brief",
    "Replacement appears only in the brief",
    "Replacement appears only in the brief. Jan is unambiguous",
    "Wrong posting date",
    "Omits payment and action guidance",
    "Unnecessary address call and missing cause and payment option",
    "Vague arrival promise and missing guidance",
    "Unjustified guarantee and missing guidance",
]


def rules(row):
    issues = check_rules(row["text"])
    return Verdict(0.0 if issues else 1.0, issues)


def replay():
    rows = load_rows("data/labelled_messages.jsonl")
    assert len(rows) == len(REASONS)
    for name, labels in [("original", [r["should_pass"] for r in rows]),
                         ("notes", NOTES_ONLY), ("brief", WITH_BRIEF)]:
        result = check(rules, [dict(r, should_pass=v) for r, v in zip(rows, labels)])
        counts = {k: len(v) for k, v in result.items()}
        print(name, counts)
        assert counts["agree"] == (3 if name == "notes" else 4)
    with open("reviews.csv", "w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["row", "text", "original", "notes", "brief", "rules", "rationale"])
        for i, row in enumerate(rows):
            writer.writerow([i + 1, row["text"], row["should_pass"], NOTES_ONLY[i],
                             WITH_BRIEF[i], rules(row).passed, REASONS[i]])


if __name__ == "__main__":
    replay()
