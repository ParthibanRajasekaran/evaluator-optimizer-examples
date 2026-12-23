"""Controlled date-only regression cases. Run from the repository root."""
import csv
import re
from collections import Counter
from examples.customer_message import check_rules


def cases():
    for day in range(10, 22):
        due = f"{day} January"
        early = f"{day - 2} January"
        for variant, ok, sentence in [
            ("full", True, f"It will be posted on {due}."),
            ("short", True, f"It will be posted on {day} Jan."),
            ("wrong", False, f"It will be posted on {early}."),
            ("decoy", False, f"It will be posted on {early}. Check again on {due}."),
            ("arrival", False, f"It will arrive on {due}."),
        ]:
            text = (f"Your card is delayed because of a printing fault. {sentence} "
                    "You can keep paying with your phone and do not need to contact us.")
            normal = re.sub(r"\bJan\b", "January", text)
            yield dict(variant=variant, due=due, text=text, expected=ok,
                       rules=not check_rules(text),
                       contains=not check_rules(normal) and due in normal,
                       posting=not check_rules(normal) and f"posted on {due}." in normal)


def test_matrix():
    rows = list(cases())
    assert len(rows) == 60
    assert [sum(r[key] and not r["expected"] for r in rows)
            for key in ("rules", "contains", "posting")] == [36, 24, 0]
    assert [sum(not r[key] and r["expected"] for r in rows)
            for key in ("rules", "contains", "posting")] == [12, 0, 0]


if __name__ == "__main__":
    rows = list(cases())
    with open("results.csv", "w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for key in ("rules", "contains", "posting"):
        print(key, Counter((r["variant"], r[key]) for r in rows))
