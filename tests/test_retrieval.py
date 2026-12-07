"""Retrieval tests: is the expected FAQ chunk among the top-k results? Deterministic and free: no LLM calls. """
import pytest 

from dataset import as_param, expected_headings, load_cases
from rag_bot import retrieve

# Known retrieval defects: the test still runs, a failure is expected.
# strict=True: if one starts passing after a fix, the test fails, as a reminder to move it here.
KNOWN_RETRIEVAL_FAILURES = {
    "DS-13":"Multi-chunk: the refund-timing chunk is not in the top-3; the refund policy and hold price chuck rank heigher. [Bot: Retrieval]",
}


IN_SCOPE = [as_param(c, KNOWN_RETRIEVAL_FAILURES) for c in load_cases() if c["expected_source"]]


def retrieved_headings(question):
    """headings of the chunks returned by the retriever (1st line of each chunk)."""
    return [chunk.splitlines()[0].strip() for chunk in retrieve(question)]


@pytest.mark.retrieval
@pytest.mark.parametrize("case", IN_SCOPE)
def test_expected_chunk_is_retrieved(case):
    found = retrieved_headings(case["question"])
    for heading in expected_headings(case):
        assert heading in found, (
            f"{case['id']}: expected chunk '{heading}' not in top-k {found}"
        )