"""Example 1: generated code judged by running it. Drafts are scripted."""
from loop import Verdict, refine

CASES = [
    ("£1,234.50", 123450),
    ("£0.99", 99),
    ("£12", 1200),
    ("-£5.00", -500),
]
HELD_OUT = [("£19.99", 1999), ("£2,000.00", 200000)]

DRAFT_1 = '''def to_pence(text):
    return int(float(text.replace("£", "")) * 100)
'''
DRAFT_2 = '''def to_pence(text):
    return int(float(text.replace("£", "").replace(",", "")) * 100)
'''
DRAFT_3 = '''from decimal import Decimal

def to_pence(text):
    return int(Decimal(text.replace("£", "").replace(",", "")) * 100)
'''
HARD_CODED = f'''def to_pence(text):
    return {dict(CASES)!r}[text]
'''


def load(source):
    # Demo only. Run real model output in an isolated container or VM.
    scope: dict = {}
    exec(source, scope)
    return scope["to_pence"]


def evaluate_code(source: str, cases=CASES) -> Verdict:
    try:
        parse = load(source)
    except Exception as err:
        return Verdict(0.0, [f"Code did not load: {err!r}"])

    issues = []
    for text, expected in cases:
        try:
            actual = parse(text)
        except Exception as err:
            issues.append(f"to_pence({text!r}) raised {err!r}")
            continue
        if actual != expected:
            issues.append(f"to_pence({text!r}) returned {actual}, expected {expected}")
    return Verdict(1 - len(issues) / len(cases), issues)


def scripted(*drafts):
    queue = iter(drafts)
    return lambda task, previous, issues: next(queue)


def pennies_wrong(source, limit=10_000):
    parse = load(source)
    return sum(parse(f"£{p // 100:,}.{p % 100:02d}") != p for p in range(limit))


if __name__ == "__main__":
    result = refine(scripted(DRAFT_1, DRAFT_2), evaluate_code, "Parse prices")
    print(f"Loop: {result.reason} after {len(result.history)} rounds")
    print(f"Wrong amounts from £0.00 to £99.99: {pennies_wrong(result.output)} of 10,000")
    print("Held-out check:", evaluate_code(result.output, HELD_OUT).issues)
    print("Hard-coded draft passes the loop cases:", evaluate_code(HARD_CODED).passed)
    print("Hard-coded draft passes held-out cases:", evaluate_code(HARD_CODED, HELD_OUT).passed)
    print(f"Decimal version wrong amounts: {pennies_wrong(DRAFT_3)} of 10,000")
