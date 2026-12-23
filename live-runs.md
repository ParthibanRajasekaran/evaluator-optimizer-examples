# Live judge runs, 23 December 2026

Terminal output of `python -m examples.real_model --check` with `MODEL_NAME=claude-sonnet-5-6`.
Copied from the terminal at the time. The raw JSON replies from the model were not saved.
The eight labels in `data/labelled_messages.jsonl` were written by an AI assistant, not by a human reviewer.

## Run 1 (output captured by 21:30 UTC, commit 355d79d)

This version of the check did not print reasons or a total. No false passes and two false alarms means 6 of 8 agreed.

```text
false_pass []
false_alarm ['Your replacement card is delayed because of a printing fault. It will be posted on 14 January. Phone payments still work, and there is nothing you need to do.', 'Your replacement card is delayed because of a printing fault. It will be posted on 14 Jan. You can keep paying with your phone and do not need to contact us.']
error []
```

## Run 2 (output captured by 21:37 UTC, commit ddaa660)

```text
Agree with people: 5 of 8
false_pass: 0
false_alarm: 3
  - Your replacement card is delayed because of a printing fault. It will be posted on 14 January. You can keep paying with your phone and do not need to contact us.
    reason: Question 4: "Your replacement card": the source does not say the card is a replacement.
  - Your replacement card is delayed because of a printing fault. It will be posted on 14 January. Phone payments still work, and there is nothing you need to do.
    reason: Question 4: "Your replacement card": the source does not say the card is a replacement.
  - Your replacement card is delayed because of a printing fault. It will be posted on 14 Jan. You can keep paying with your phone and do not need to contact us.
    reason: Give a date for the next step, such as 3 March.
error: 0
```

The judge prompt, questions, messages and source notes were the same in both commits. The third message in run 2 was
rejected by the rules, so the judge never saw it.
