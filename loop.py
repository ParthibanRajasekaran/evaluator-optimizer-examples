"""A small evaluator-optimizer loop. Standard library only, Python 3.10+."""
from dataclasses import dataclass, field
from typing import Callable


@dataclass
class Verdict:
    score: float  # 0.0 to 1.0
    issues: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return self.score == 1.0 and not self.issues


@dataclass
class Result:
    output: str
    verdict: Verdict
    reason: str  # "passed", "stalled", "budget" or "error"
    history: list[tuple[str, Verdict]]
    error: str = ""


def refine(
    generate: Callable[[str, str | None, list[str]], str],
    evaluate: Callable[[str], Verdict],
    task: str,
    max_rounds: int = 4,
    patience: int = 1,
) -> Result:
    if max_rounds < 1 or patience < 1:
        raise ValueError("max_rounds and patience must be at least 1")
    best, best_verdict = None, None
    history, stalls = [], 0

    for _ in range(max_rounds):
        try:
            issues = best_verdict.issues if best_verdict else []
            draft = generate(task, best, issues)
            verdict = evaluate(draft)
        except Exception as err:
            if best_verdict is None:
                raise
            return Result(best, best_verdict, "error", history, repr(err))

        history.append((draft, verdict))
        if verdict.passed:
            return Result(draft, verdict, "passed", history)
        if best_verdict is None or verdict.score > best_verdict.score:
            best, best_verdict, stalls = draft, verdict, 0
        else:
            stalls += 1
            if stalls == patience:
                return Result(best, best_verdict, "stalled", history)

    return Result(best, best_verdict, "budget", history)


def route(result: Result, accept: Callable, send_to_reviewer: Callable) -> None:
    if result.reason == "passed":
        accept(result.output)
    else:
        send_to_reviewer(result.output, result.verdict.issues, result.reason)
