import json
from collections import Counter

from card_trial import evaluate, schedule


def test_design():
    cases = list(schedule())
    assert len(cases) == 40
    assert Counter((c["row"], c["present"]) for c in cases) == {
        (i, flag): 10 for i in (1, 2) for flag in (True, False)}
    calls = []

    def fixture(prompt, case):
        calls.append(prompt)
        return json.dumps({str(i): {"ok": i != 4, "reason": "fixture"} for i in range(1, 5)})

    for c in cases:
        evaluate(c, fixture)
        assert c["q4_reject"] and c["status"] == "reject"
    assert len(calls) == 40
    assert len(set(calls)) == 4
    for i in (1, 2):
        prompts = {c["prompt"].replace("\nCard type: replacement", "")
                   for c in cases if c["row"] == i}
        assert len(prompts) == 1


def test_invalid():
    case = next(schedule())
    evaluate(case, lambda *_: "malformed")
    assert case["status"] == "invalid" and "q4_reject" not in case
