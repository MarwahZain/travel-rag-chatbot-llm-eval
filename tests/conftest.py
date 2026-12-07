"""Shared fixtures for the test suite."""
import pytest
from google.genai import errors

from rag_bot import ask, RETRYABLE_CODES


@pytest.fixture(scope="session")
def bot_answer():
    """Return a function that gives the bot's result for a case.
    
    The bot is called only once per case per test run; every test reuses 
    the cached result. This saves API calls and makes all tests judge the 
    same answer (LLM output can differ between calls).
    
    Infrastructure errors (429, 500, 503, 504 after retries) skip the test as BLOCKED instead of failing it, so they are never counted as bot defects.
    """
    cache = {}
    
    def get(case):
        case_id = case["id"]
        if case_id not in cache:
            try:
                cache[case_id] = ask(case["question"])
            except errors.APIError as e:
                if e.code not in RETRYABLE_CODES:
                    raise # 400/401/403: a real problem in our code or key, fail loudly  # throw e
                cache[case_id] = f"BLOCKED: Gemini {e.code} {e.status} after retries." 
        result = cache[case_id]
        if isinstance(result, str): # a string means that case was blocked    
            pytest.skip(result)
        return result

    return get