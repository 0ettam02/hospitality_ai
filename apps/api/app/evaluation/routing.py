"""Measure the learned rule independently of the probabilistic classifier."""
from app.agents.routing import catalog, learned_intent
from app.core.common import encode


def compare_expressions(repo, version_id, spec, additions):
    baseline = catalog(repo)
    updated = baseline | {spec.intent: spec}
    cases = []
    for phrase in additions:
        cases.extend([
            ("courtesy", f"Potrei avere {phrase}, per favore?", spec.intent),
            ("punctuation", f"{phrase.upper()}!", spec.intent),
            ("negation", f"Non procedere con {phrase}", None),
            ("different_request", f"Informazioni su {phrase} per domani", None),
        ])
    for key, active in baseline.items():
        for phrase in active.expressions:
            cases.append(("existing", f"Vorrei {phrase}, grazie", key))

    report = []
    for source, prompt, expected in cases:
        previous = learned_intent(prompt, baseline)
        actual = learned_intent(prompt, updated)
        case = {"source": source, "prompt": prompt, "expected": expected}
        repo.add("skill_test_cases", version_id=version_id, split="evaluation", sample=encode(case))
        report.append({"case": case, "before": previous == expected, "actual": actual, "passed": actual == expected})
    return report
