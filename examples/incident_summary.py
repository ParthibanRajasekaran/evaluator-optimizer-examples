"""Example 3: code finds suspect numbers, a judge rules on them."""
import json
import re

from loop import Verdict, refine
from model import make_generate, make_judge

TIMELINE = """09:12 Deploy 418 released to production
09:20 Checkout error rate reaches 14%
09:31 On-call engineer rolls back deploy 418
09:36 Error rate back to baseline"""
QUESTIONS = [
    "Is every number and time supported by the source, or correctly derived from it?",
    "Is each number attached to the right event?",
    "Does it avoid claiming a cause that the source does not establish?",
]


def unsupported_facts(summary: str, timeline: str) -> list[str]:
    pattern = r"\b\d{1,2}:\d{2}\b|\b\d+(?:\.\d+)?%?"
    known = set(re.findall(pattern, timeline))
    claimed = re.findall(pattern, summary)
    return [f"'{c}' is not in the timeline." for c in claimed if c not in known]


def evaluate_summary(summary: str, judge) -> Verdict:
    issues = judge(summary, hints=unsupported_facts(summary, TIMELINE))
    return Verdict(1 - len(issues) / len(QUESTIONS), issues)


DRAFTS = [
    "Deploy 418 caused checkout errors of 14% from 09:12. A rollback at 09:31 "
    "restored service within 5 minutes, affecting 2300 customers.",
    "Checkout errors reached 14% at 09:20, after deploy 418 went out at 09:12. "
    "The deploy was rolled back at 09:31 and errors were back to baseline "
    "within 5 minutes.",
]
JUDGE_REPLIES = [
    json.dumps({
        "1": {"ok": False, "reason": "'2300 customers' has no support in the source."},
        "2": {"ok": False, "reason": "The 14% rate is recorded at 09:20, not 09:12."},
        "3": {"ok": False, "reason": "'caused' is not established by the timeline."},
    }),
    json.dumps({str(n): {"ok": True, "reason": ""} for n in range(1, 4)}),
]


def scripted_model(replies):
    queue = iter(replies)
    return lambda prompt: next(queue)


if __name__ == "__main__":
    print("Code flags:", unsupported_facts(DRAFTS[0], TIMELINE))
    judge = make_judge(scripted_model(JUDGE_REPLIES), QUESTIONS, TIMELINE)
    result = refine(make_generate(scripted_model(DRAFTS), TIMELINE),
                    lambda s: evaluate_summary(s, judge), "Summarise the incident.")
    for number, (_, verdict) in enumerate(result.history, 1):
        print(f"Round {number}: {verdict.score:.2f} {verdict.issues}")
    print("Exit:", result.reason)
