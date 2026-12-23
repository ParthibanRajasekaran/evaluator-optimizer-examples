# Notification experiments

Run from the root with Python 3.10 or later. No API key needed.

```sh
python probe.py
python relabel.py
python -m examples.extra_rounds
```

The first command writes results.csv. Five sentence patterns crossed with twelve dates give 60 synthetic cases. The original rules admit 36 incorrect messages and reject 12 valid ones. Normalising Jan and requiring the correct date admits 24 incorrect messages. The posting phrase admits zero in this limited set, but a negated sentence containing the phrase would pass.

The second command writes reviews.csv. It compares the same deterministic rules with the original labels and two non-blind AI reviews. Notes alone omit the card type. All eight messages fail that review, making the set unsuitable for measuring acceptance of valid drafts. With the brief available, the first three pass. Neither command reproduces any historical live-model response.

For regression tests install pytest and run python -m pytest -q tests/test_examples.py probe.py. The upstream Python loader uses exec on fixed fixtures. Never feed untrusted code to it.
