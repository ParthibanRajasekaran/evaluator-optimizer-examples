# Does adding the card type change the verdict?

[Historical terminal output](live-runs.md) shows that the original rules plus judge agreed with AI labels on 6/8 then 5/8. Only row 1 flipped. Row 2 failed twice. Row 3 never reached the model. Run 2 recorded the same reason for rows 1 and 2.

> Question 4: "Your replacement card": the source does not say the card is a replacement.

The original console heading about people is misleading. Both the original labels and the later sensitivity review came from AI. The console records are not raw API replies.

## Protocol

Use the first two prewritten messages. In ten blocks, shuffle all four message and evidence combinations once each with a fixed seed. Hold each message fixed. Append only "Card type: replacement" to the notes in the treatment condition. Use the existing judge prompt and questions. Both messages pass the rules. No generator is involved.

Primary outcome for each message is the proportion of valid responses rejecting question 4, with the fact present minus absent. Report counts and denominators, whole-message verdicts and invalid responses separately. Inspect the reasons. Negative differences support the hypothesis for these messages. Zero or positive differences must also be reported. Repeated calls on two messages cannot establish a population error rate.

## Running

From the repository root, python card_trial.py previews the plan without calling a model. Run python -m pytest -q tests probe.py for offline tests. The 40 simulated responses test plumbing only.

For a paid run install the anthropic Python package and configure ANTHROPIC_API_KEY locally. Verify provider access to the historical model identifier first. Do not silently substitute another model.

```sh
MODEL_NAME=claude-sonnet-5-6 python card_trial.py --live
```

The script uses provider defaults for temperature, disables SDK retries, stops on provider errors and refuses to overwrite card-trial.jsonl. Each record includes the prompt, its digest, requested model, SDK version, response object when available and verdict. Review output before sharing. An interrupted or partial run must be marked incomplete.

See [offline experiments](EXPERIMENTS.md) for the separate 60-case and label replays.
