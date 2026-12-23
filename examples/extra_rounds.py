"""What do extra rounds buy when the evaluator is imperfect?

A deliberately simple model. In each round the draft is right with a given
probability. Right drafts always pass. Wrong drafts slip through with
probability `false_pass`. The first draft to pass is shipped.
"""


def outcomes(right_by_round: list[float], false_pass: float) -> tuple[float, float, float]:
    """Return the shares of tasks shipped right, shipped wrong, sent to a person."""
    shipped_right, shipped_wrong, unresolved = 0.0, 0.0, 1.0
    for right in right_by_round:
        wrong_pass = (1 - right) * false_pass
        shipped_right += unresolved * right
        shipped_wrong += unresolved * wrong_pass
        unresolved *= 1 - right - wrong_pass
    return shipped_right, shipped_wrong, unresolved


SCENARIOS = [
    ("1 round", [0.30], 0.20),
    ("2 rounds", [0.30] * 2, 0.20),
    ("4 rounds", [0.30] * 4, 0.20),
    ("4 rounds, better evaluator", [0.30] * 4, 0.05),
    ("4 rounds, improving drafts", [0.30, 0.45, 0.60, 0.75], 0.20),
]

if __name__ == "__main__":
    print(f"{'scenario':<28}{'right':>7}{'wrong':>7}{'person':>8}{'wrong / shipped':>17}")
    for name, right_by_round, false_pass in SCENARIOS:
        right, wrong, person = outcomes(right_by_round, false_pass)
        print(f"{name:<28}{right:>7.0%}{wrong:>7.0%}{person:>8.0%}{wrong / (right + wrong):>17.0%}")
