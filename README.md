# Evaluator-optimizer examples

Runnable code for the article "Build the Judge Before the Loop". Python 3.10+, standard library only.
The examples use scripted model replies, so they need no API key and give the same result every time.

Run everything from the repo root:

```bash
python -m examples.code_with_tests
python -m check_evaluator
python -m examples.customer_message
python -m examples.incident_summary
python -m examples.extra_rounds
pip install pytest && python -m pytest
```

## Which file do I need?

| Your problem | Start from |
| --- | --- |
| Can I trust my evaluator? | `check_evaluator.check` with your own evaluator and labelled rows (the command line always uses the rules from Example 2) |
| Output can be executed or validated | `examples/code_with_tests.py` |
| Prose with house rules and known facts | `examples/customer_message.py` |
| A summary that must match its source | `examples/incident_summary.py` |
| Deciding whether to add rounds or improve the judge | `examples/extra_rounds.py` |
| Connecting a live model | `model.py` and `examples/real_model.py` |
| The loop, stall and hand-off logic | `loop.py` |

## Use it on your own task

1. Put 20 or 30 past outputs in a JSONL file, each with the facts it was written from:
   `{"text": "...", "source": "...", "should_pass": true}`.
2. Write the checks, then compare them with your labels using `check_evaluator.check`. Read the false passes first.
   Include any model judge, built from each row's own source. `check_judge` in `examples/real_model.py` shows how.
3. Write `call_model(prompt) -> str` for your provider.
4. Build the loop with `make_generate`, `make_judge` and `refine`.
5. Send everything that did not pass to a person with `route`.

## Limits

- `examples/real_model.py` calls a paid API. The offline tests cover the prompts and reply handling, not a live model.
- Example 1 uses `exec` on fixed strings in this repo. Run real model output in a separate container or VM with no
  network, no secrets, and time and memory limits. A subprocess timeout stops a hang but is not a security boundary.
