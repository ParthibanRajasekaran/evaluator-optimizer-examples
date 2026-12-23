import json

import pytest

from check_evaluator import check
from examples import code_with_tests as code
from examples import customer_message as msg
from examples import incident_summary as inc
from loop import Verdict, refine, route
from model import JudgeError, make_generate, make_judge


def run_scores(scores, **options):
    values, seen = iter(scores), []

    def generate(task, previous, issues):
        seen.append(previous)
        return f"d{len(seen)}"

    result = refine(generate, lambda d: Verdict(next(values), ["x"]), "t", **options)
    return result, seen


def test_loop_passes_a_buggy_draft_and_held_out_case_catches_it():
    r = refine(code.scripted(code.DRAFT_1, code.DRAFT_2), code.evaluate_code, "t")
    assert (r.reason, len(r.history), r.history[0][1].score) == ("passed", 2, 0.75)
    assert code.pennies_wrong(r.output) == 573
    assert len(code.evaluate_code(r.output, code.HELD_OUT).issues) == 1


def test_hard_coded_draft_fails_held_out_cases():
    assert code.evaluate_code(code.HARD_CODED).passed
    assert not code.evaluate_code(code.HARD_CODED, code.HELD_OUT).passed


def test_decimal_correct_to_9999_99():
    assert code.evaluate_code(code.DRAFT_3, code.CASES + code.HELD_OUT).passed
    assert code.pennies_wrong(code.DRAFT_3, 1_000_000) == 0


def test_judge_not_called_until_rules_pass():
    def judge(_):
        raise AssertionError("judge called")
    assert len(msg.evaluate_message(msg.DRAFTS[0], judge).issues) == 4


def test_message_run():
    r = msg.run()
    assert [v.score for _, v in r.history] == [0.1, 0.75, 0.875, 1.0]
    assert r.reason == "passed" and "14 January" in r.output


def test_failed_run_goes_to_reviewer():
    sent = []
    route(msg.run(max_rounds=2), accept=lambda t: pytest.fail("accepted"),
          send_to_reviewer=lambda *a: sent.append(a))
    assert sent[0][2] == "budget" and len(sent[0][1]) == 2


@pytest.mark.parametrize("bad", ["", "looks fine!", "{}", "[]", "null",
                                 '{"1": {"ok": true}}', '{"1": {"ok": "yes", "reason": ""}}',
                                 '{"1": {"ok": false, "reason": ""}}',
                                 '{"1": {"ok": false, "reason": "  "}}',
                                 '{"1": {"ok": false, "ok": true, "reason": "x"}}',
                                 '{"1": {"ok": false, "reason": "x"}, "1": {"ok": true, "reason": ""}}'])
def test_unusable_judge_reply_never_passes(bad):
    with pytest.raises(JudgeError):
        make_judge(lambda p: bad, ["q?"], "s")("draft")


def test_judge_failure_keeps_best_draft():
    r = msg.run(judge_replies=[msg.JUDGE_REPLIES[0], "sorry, I can't"])
    assert r.reason == "error" and r.output == msg.DRAFTS[1] and "JudgeError" in r.error


def test_prompts_carry_source_draft_and_issues():
    prompts = []
    make_generate(lambda p: prompts.append(p) or "x", "FACTS")("T", "OLD", ["ISSUE"])
    ok = json.dumps({"1": {"ok": True, "reason": ""}})
    make_judge(lambda p: prompts.append(p) or ok, ["Q?"], "FACTS")("DRAFT", ["HINT"])
    assert all(w in prompts[0] for w in ("T", "FACTS", "OLD", "ISSUE"))
    assert all(w in prompts[1] for w in ("FACTS", "DRAFT", "Q?", "HINT"))


def test_summary_flags():
    out = inc.unsupported_facts(inc.DRAFTS[0], inc.TIMELINE)
    assert [i.split("'")[1] for i in out] == ["5", "2300"]


def test_check_evaluator():
    rows = [{"text": "a", "should_pass": False}, {"text": "b", "should_pass": True}]
    r = check(lambda row: Verdict(1.0) if row["text"] == "a" else Verdict(0.0, ["why"]), rows)
    assert r["false_pass"] == [("a", [])] and r["false_alarm"] == [("b", ["why"])]


def test_stall_patience_and_budget():
    r, _ = run_scores([0.4, 0.4])
    assert (r.output, r.reason) == ("d1", "stalled")
    r, seen = run_scores([0.4, 0.3, 0.5, 0.6], patience=2)
    assert (r.output, r.reason) == ("d4", "budget")
    assert seen == [None, "d1", "d1", "d3"]


def test_zero_score_without_issues_does_not_pass():
    assert not Verdict(0.0).passed


def test_bad_limits_rejected():
    with pytest.raises(ValueError):
        run_scores([], max_rounds=0)


def test_fenced_json_is_accepted():
    fenced = '```json\n{"1": {"ok": true, "reason": ""}}\n```'
    assert make_judge(lambda p: fenced, ["q?"], "s")("draft") == []


def test_clearing_the_rules_always_beats_failing_them():
    one_rule_broken = msg.evaluate_message(
        "We guarantee your card will be posted on 14 January.", lambda m: [])
    all_questions_failed = msg.evaluate_message(
        "Your card will be posted on 14 January.", lambda m: ["x"] * 4)
    assert all_questions_failed.score > one_rule_broken.score


def test_full_evaluator_can_be_checked_against_labels():
    ok = json.dumps({str(n): {"ok": True, "reason": ""} for n in range(1, 5)})
    judge = make_judge(lambda p: ok, msg.QUESTIONS, msg.CASE_NOTES)
    rows = [{"text": msg.DRAFTS[3], "should_pass": True}]
    r = check(lambda row: msg.evaluate_message(row["text"], judge), rows)
    assert len(r["agree"]) == 1


def test_full_check_with_a_correct_judge_and_one_bad_reply(capsys):
    from examples.real_model import check_judge

    def answer(prompt):
        draft = prompt.split("Draft:\n")[1].split("\n\nQuestions:")[0]
        good = "14 January" in draft and "hone" in draft
        return json.dumps({str(n): {"ok": good, "reason": "" if good else "x"}
                           for n in range(1, 5)})

    check_judge(answer)
    out = capsys.readouterr().out
    assert "Agree with people: 7 of 8" in out
    assert "false_pass: 0" in out and "false_alarm: 1" in out and "error: 0" in out
    assert "14 Jan." in out and "reason: Give a date" in out

    rows = [{"text": msg.DRAFTS[3], "should_pass": True}]
    judge = make_judge(lambda p: "oops", msg.QUESTIONS, msg.CASE_NOTES)
    report = check(lambda row: msg.evaluate_message(row["text"], judge), rows)
    assert report["error"][0][0] == msg.DRAFTS[3] and "unusable" in report["error"][0][1][0]


def test_extra_rounds_formula_matches_simulation():
    import random
    from examples.extra_rounds import outcomes

    rng, counts, trials = random.Random(1), [0, 0, 0], 100_000
    for _ in range(trials):
        for _ in range(4):
            right = rng.random() < 0.3
            if right or rng.random() < 0.2:
                counts[0 if right else 1] += 1
                break
        else:
            counts[2] += 1
    expected = outcomes([0.3] * 4, 0.2)
    assert all(abs(c / trials - e) < 0.01 for c, e in zip(counts, expected))


def test_extra_rounds_never_reduce_wrong_output():
    from examples.extra_rounds import outcomes

    improving = [0.30, 0.45, 0.60, 0.75]
    wrong = [outcomes(improving[:n], 0.2)[1] for n in range(1, 5)]
    assert wrong == sorted(wrong)
    assert [round(x, 2) for x in outcomes(improving, 0.2)] == [0.76, 0.23, 0.02]


def test_each_labelled_row_is_judged_against_its_own_source(tmp_path, monkeypatch, capsys):
    from examples import real_model

    rows = [{"text": f"Your card will be posted on {d}.", "source": d, "should_pass": True}
            for d in ("3 March", "9 April")]

    def answer(prompt):
        source = prompt.split("Source:\n")[1].split("\n")[0]
        ok = source in prompt.split("Draft:\n")[1]
        return json.dumps({str(n): {"ok": ok, "reason": "" if ok else "x"} for n in range(1, 5)})

    monkeypatch.setattr(real_model, "load_rows", lambda path: rows)
    real_model.check_judge(answer)
    assert "Agree with people: 2 of 2" in capsys.readouterr().out


def test_judge_issue_names_the_question_that_failed():
    judge = make_judge(lambda p: msg.JUDGE_REPLIES[1], msg.QUESTIONS, msg.CASE_NOTES)
    assert judge("draft")[0].startswith("Question 4: '12 January'")


def test_crash_is_reported_differently_from_a_wrong_value():
    assert " raised ValueError" in code.evaluate_code(code.DRAFT_1).issues[0]
    assert " returned 1998, expected 1999" in code.evaluate_code(code.DRAFT_2, code.HELD_OUT).issues[0]
