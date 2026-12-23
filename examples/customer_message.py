"""Example 2: rules first, then a judge. Model replies are scripted."""
import json
import re

from loop import Verdict, refine, route
from model import make_generate, make_judge

TASK = "Tell the customer their replacement card is late. Use 80 words at most."
CASE_NOTES = """Cause of delay: printing fault
New posting date: 14 January
Digital card: active, can be used for phone payments
Customer action needed: none"""
QUESTIONS = [
    "Does it say why the card is late?",
    "Does it say what the customer can do in the meantime?",
    "Does it say whether the customer needs to act?",
    "Is every claim supported by the source?",
]

BANNED = ("guarantee", "as soon as possible", "unfortunately")
MONTHS = ("January|February|March|April|May|June|July|August|"
          "September|October|November|December")


def check_rules(message: str) -> list[str]:
    issues = []
    words = len(message.split())
    if words > 80:
        issues.append(f"Message is {words} words; the limit is 80.")
    for phrase in BANNED:
        if phrase in message.lower():
            issues.append(f"Remove the phrase '{phrase}'.")
    if not re.search(rf"\b\d{{1,2}} ({MONTHS})\b", message):
        issues.append("Give a date for the next step, such as 3 March.")
    return issues


def evaluate_message(message: str, judge) -> Verdict:
    issues = check_rules(message)
    if issues:  # do not pay for a judge yet
        return Verdict(0.4 / len(issues), issues)
    issues = judge(message)
    return Verdict(1 - 0.5 * len(issues) / len(QUESTIONS), issues)


DRAFTS = [
    "Unfortunately your card replacement is delayed. "
    "We guarantee it will arrive as soon as possible.",
    "Your replacement card is delayed because of a printing fault. "
    "It will be posted on 14 January.",
    "Your replacement card is delayed because of a printing fault. "
    "It will be posted on 12 January. You can keep paying with your phone "
    "until it arrives, and you do not need to contact us.",
    "Your replacement card is delayed because of a printing fault. "
    "It will be posted on 14 January. You can keep paying with your phone "
    "until it arrives, and you do not need to contact us.",
]


def reply(**failures):
    return json.dumps({str(n): {"ok": f"q{n}" not in failures,
                                "reason": failures.get(f"q{n}", "")}
                       for n in range(1, 5)})


JUDGE_REPLIES = [
    reply(q2="Does not say how to pay in the meantime.",
          q3="Does not say whether the customer needs to act."),
    reply(q4="'12 January' contradicts the source, which says 14 January."),
    reply(),
]


def scripted_model(replies):
    queue = iter(replies)
    return lambda prompt: next(queue)


def run(drafts=DRAFTS, judge_replies=JUDGE_REPLIES, **options):
    judge = make_judge(scripted_model(judge_replies), QUESTIONS, CASE_NOTES)
    return refine(make_generate(scripted_model(drafts), CASE_NOTES),
                  lambda message: evaluate_message(message, judge), TASK, **options)


if __name__ == "__main__":
    result = run()
    for number, (_, verdict) in enumerate(result.history, 1):
        print(f"Round {number}: {verdict.score:.3f} {verdict.issues}")
    print("Exit:", result.reason)

    print("\nSame task with a budget of two rounds:")
    route(run(max_rounds=2),
          accept=lambda text: print("SEND", text),
          send_to_reviewer=lambda text, issues, reason: print("REVIEW", reason, issues))
