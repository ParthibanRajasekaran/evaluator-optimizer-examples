"""Run Example 2 against a live model.

    pip install anthropic
    export ANTHROPIC_API_KEY=...  MODEL_NAME=...
    python -m examples.real_model --check   # test the judge first
    python -m examples.real_model

Using another provider? Replace call_model. Nothing else changes.
Each loop can make up to eight model calls and the check makes about five. They cost money.
"""
import os
import sys

from check_evaluator import check, load_rows
from examples.customer_message import CASE_NOTES, QUESTIONS, TASK, evaluate_message
from loop import refine, route
from model import make_generate, make_judge


def call_model(prompt: str) -> str:
    import anthropic

    response = anthropic.Anthropic(timeout=60).messages.create(
        model=os.environ["MODEL_NAME"],
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    if response.stop_reason != "end_turn":
        raise RuntimeError(f"incomplete reply: {response.stop_reason}")
    return "".join(b.text for b in response.content if b.type == "text")


def check_judge(call_model):
    def passes(row):
        judge = make_judge(call_model, QUESTIONS, row["source"])
        return evaluate_message(row["text"], judge).passed

    report = check(passes, load_rows("data/labelled_messages.jsonl"))
    for kind in ("false_pass", "false_alarm", "error"):
        print(kind, report[kind])


if __name__ == "__main__":
    if "--check" in sys.argv:
        check_judge(call_model)
        sys.exit()

    judge = make_judge(call_model, QUESTIONS, CASE_NOTES)
    result = refine(make_generate(call_model, CASE_NOTES),
                    lambda message: evaluate_message(message, judge), TASK)
    route(result,
          accept=lambda text: print("ACCEPTED\n" + text),
          send_to_reviewer=lambda text, issues, reason: print("REVIEW", reason, issues, text, sep="\n"))
    if result.error:
        print("Cause:", result.error)
