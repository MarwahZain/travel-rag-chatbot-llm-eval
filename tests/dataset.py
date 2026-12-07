"""load golden dataset for tests."""
import json
from pathlib import Path

DATASET_PATH = Path(__file__).parent / "data" / "golden_dataset.json"

def load_cases(*categories):
    """Return all cases, or only those in the given cateies."""
    cases = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    if categories:
        cases = [c for c in cases if c["category"] in categories]
    return cases


def expected_headings(case):
    """Expected source(s) as FAQ headings, without the file name."""
    src = case["expected_source"]
    sources = [src] if isinstance(src, str) else (src or [])
    return [s.split("#", 1)[1] for s in sources]


def as_param(case, known_failures=None, flaky=None):
    """Wrap a case for parameterize, marking known failures:
    stable defects -> xfail(strict=True), an unexpected pass is reported as a failure.
    flaky: intermittent defects -> xfail(strict=False),
    pass or fail never breaks the run 
    """
    import pytest
    
    known_failures = known_failures or {}
    flaky = flaky or {}
    case_id = case["id"]
    
    if case_id in known_failures:
        marks = [pytest.mark.xfail(reason=known_failures[case_id], strict=True)]
    elif case_id in flaky:
        marks = [pytest.mark.xfail(reason=flaky[case_id], strict=False)]
    else:
        marks = []
        
    return pytest.param(case, id=case_id, marks=marks)