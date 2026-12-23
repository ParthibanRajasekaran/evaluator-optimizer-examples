"""Run python card_trial.py for an offline plan, or add --live for 40 paid calls."""
import argparse
import hashlib
import json
import os
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from check_evaluator import load_rows
from examples.customer_message import QUESTIONS, check_rules
from model import JudgeError, make_judge

DATA = Path(__file__).parent / "data/labelled_messages.jsonl"


def schedule():
    rows = load_rows(DATA)
    rng = random.Random(23122026)
    for block in range(1, 11):
        cells = [(i, present) for i in (1, 2) for present in (False, True)]
        rng.shuffle(cells)
        for i, present in cells:
            row = rows[i - 1]
            if check_rules(row["text"]) or "replacement" in row["source"].lower():
                raise ValueError("Unexpected baseline fixture")
            yield dict(block=block, row=i, present=present, text=row["text"],
                       source=row["source"] + ("\nCard type: replacement" if present else ""))


def evaluate(case, send):
    def record(prompt):
        case["prompt"] = prompt
        case["prompt_sha256"] = hashlib.sha256(prompt.encode()).hexdigest()
        reply = send(prompt, case)
        case["reply"] = reply
        return reply

    try:
        issues = make_judge(record, QUESTIONS, case["source"])(case["text"])
        case.update(issues=issues, status="reject" if issues else "accept",
                    q4_reject=any(i.startswith("Question 4:") for i in issues))
    except JudgeError as err:
        case.update(status="invalid", error=str(err))


def summary(rows):
    for i in (1, 2):
        for present in (False, True):
            group = [r for r in rows if (r["row"], r["present"]) == (i, present)]
            print(i, "present" if present else "absent", dict(Counter(r["status"] for r in group)),
                  "Q4 rejections", sum(bool(r.get("q4_reject")) for r in group))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", default="card-trial.jsonl")
    args = parser.parse_args()
    cases = list(schedule())
    if not args.live:
        print("Offline plan only. No calls.", Counter((c["row"], c["present"]) for c in cases))
        return
    if not all(os.getenv(k) for k in ("MODEL_NAME", "ANTHROPIC_API_KEY")):
        parser.error("Configure MODEL_NAME and ANTHROPIC_API_KEY locally first.")
    import anthropic

    client = anthropic.Anthropic(timeout=60, max_retries=0)
    model = os.environ["MODEL_NAME"]

    def send(prompt, case):
        response = client.messages.create(model=model, max_tokens=2000,
                                          messages=[{"role": "user", "content": prompt}])
        case["response"] = response.model_dump(mode="json")
        if response.stop_reason != "end_turn":
            raise JudgeError("Incomplete response")
        return "".join(b.text for b in response.content if b.type == "text")

    with open(args.output, "x", encoding="utf-8") as out:
        for case in cases:
            case.update(start=datetime.now(timezone.utc).isoformat(), model=model,
                        sdk=anthropic.__version__, max_tokens=2000, temperature="omitted",
                        status="interrupted")
            try:
                evaluate(case, send)
            except anthropic.APIError as err:
                case.update(status="api_error", error=type(err).__name__)
                raise
            finally:
                out.write(json.dumps(case, ensure_ascii=False) + "\n")
                out.flush()
    summary(cases)


if __name__ == "__main__":
    main()
