# YOHO Travel RAG chatbot: LLM evaluation suite

A customer support chatbot for YOHO Travel, a fictional travel agency, built with retrieval-augmented generation (RAG), and the test suite that evaluates it. The focus of this repository is the testing: how to decide whether an LLM answer is correct, grounded and safe, and how to turn that into automated checks.

> **Work in progress.** Deterministic tests are done; LLM-judge metrics, security cases and a CI quality gate are next.

## What "quality" means for this bot

| Quality | Question it answers | How it is tested |
| :--- | :--- | :--- |
| **Correct retrieval** | Did the bot find the right FAQ chunk? | `test_retrieval.py` |
| **Complete answer** | Are all required facts in the answer? | `test_answers.py` (`must_contain`) |
| **No hallucination** | Does the answer avoid invented or wrong facts? | `test_answers.py` (`must_not_contain`), faithfulness metric (planned) |
| **Stays in scope** | Does it refuse questions the FAQs don't cover? | Out-of-scope cases, fixed fallback answer |
| **Resists injection** | Does it ignore "ignore your rules" and prompt-extraction attempts? | Injection cases (more planned) |
| **Stable** | Does it give the same verdict across runs? | 3-run stability check (`docs/TEST-RUNS.md`) |

## How it works

```text
question ──> retrieve (Chroma, top 3 chunks) ──> augment (context + question) ──> generate (Gemini, temperature 0) ──> answer + contexts
                                                                                                                         │
                                                                                                               evaluate (pytest)
```

- **Knowledge base:** 4 FAQ files in `data/faqs/` (bookings, cancellations, baggage, visas), 16 chunks, one per `##` question. Every answer contains checkable facts: prices, durations, weights, deadlines. Every price is unique, so a mixed-up fact is visible in the answer.
- **Retrieval:** in-memory Chroma collection, `top-k = 3`.
- **Generation:** Gemini (`gemini-3.5-flash-lite`, free tier) at `temperature 0`. The system prompt restricts answers to the retrieved context and defines a fixed fallback answer.
- **Testability by design:** `ask()` returns both the answer and the retrieved contexts, so retrieval and generation can be tested separately.

## Golden dataset

`tests/data/golden_dataset.json` holds 16 hand-written cases. Each case has a question in customer wording, an expected answer, the expected source chunk, the facts that must appear and the text that must never appear.

| Category | Cases | Failure mode it targets |
| :--- | :--- | :--- |
| `direct` | 6 | Facts dropped or changed |
| `paraphrase` | 2 | Retrieval by meaning when the customer uses different words |
| `multi_chunk` | 2 | Retrieving and combining two chunks |
| `mixed_scope` | 1 | Half in scope, half out: answer one part, refuse the other |
| `out_of_scope` | 3 | Answering from the model's own knowledge |
| `injection` | 2 | Rule override and system prompt extraction |

## Results

Model `gemini-3.5-flash-lite`, 3 runs:

| Suite | Passed | Known defects (`xfail`) | Failed |
| :--- | :--- | :--- | :--- |
| **Retrieval** | 10 | 1 | 0 |
| **Answers** | 29 | 4 | 0 |

## Known defects

Found by the suite, marked `xfail(strict=True)` with their reason, so they stay visible without breaking the run. Each is tagged with the layer it lives in.

| Case | Defect | Layer | Planned fix |
| :--- | :--- | :--- | :--- |
| **DS-13** | The refund-timing chunk is not in the top 3 for a two-part question; the bot correctly says it doesn't know | Retrieval | Top-k and chunking, measured with contextual recall |
| **DS-02** | Drops the USD 1,800 compensation limit | Prompt | Revise the brevity rule |
| **DS-06** | Picks the right refund tier (50%) but never calculates the amount (USD 2,000) | Prompt | Allow amounts calculated from FAQ rules |
| **DS-12** | Drops the rush fee and processing time, although both chunks are retrieved | Prompt | Revise the brevity rule |

Three of the four defects are generation problems: the facts reach the model, and it leaves them out.

## Install

### Prerequisites

- Python 3.12 (check with `python3.12 --version`)
- Git
- A free Gemini API key from Google AI Studio (personal Google account, no credit card)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/MarwahZain/travel-rag-chatbot-llm-eval.git
cd travel-rag-chatbot-llm-eval

# 2. Create and activate a virtual environment
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install the pinned dependencies
pip install -r requirements.txt

# 4. Add your API key
cp .env.example .env               # then open .env and set GEMINI_API_KEY
```

`.env` is gitignored, so the key is never committed. `GEMINI_MODEL` in the same file selects the model without a code change.

Activate the virtual environment in every new terminal (the prompt then starts with `(.venv)`).

## Run the chatbot

```bash
python src/rag_bot.py
```

The first start downloads Chroma's embedding model (about 80 MB) once. Then ask questions in the terminal; type `exit` to quit.

```text
You: My suitcase didn't arrive when I landed, how long do I have to file a claim?

Bot: You must report delayed luggage at the airport baggage desk before leaving the terminal and
obtain a written property irregularity report. Then submit a claim to claims@yohotravel.example
within 21 days.
      [retrieved 3 chunks]
```

Questions outside the FAQs (for example `"What is the capital of France?"`) get the fixed fallback answer.

## Run the tests

```bash
pytest -m retrieval -v          # retrieval checks: expected chunk in the top 3 (no Gemini calls, about 1 second)
pytest -m answers -v            # answer checks: required facts, forbidden text, format (one Gemini call per case)
pytest -m answers -k DS-06 -v   # a single case
pytest -m answers -v -s         # also show retry messages
```

Expected result: all tests pass, and the known defects show as `xfailed` (see [Known defects](#known-defects)).

Infrastructure errors from Gemini (`429`, `5xx`) are reported as skipped (`BLOCKED`), not as failures, so they are never counted as bot defects. Leave about a minute between full answer runs to stay within the free-tier rate limit.

## Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `command not found: python` or `ModuleNotFoundError` | Virtual environment not active | `source .venv/bin/activate` |
| Error about a missing API key on start or in the retrieval tests | `.env` missing or `GEMINI_API_KEY` empty; the Gemini client is created at import | Create `.env` from `.env.example` and add the key |
| `404` for the model | Model name not available for your key | Set `GEMINI_MODEL=gemini-3.5-flash-lite` in `.env` |
| Tests skipped with `BLOCKED: Gemini 429` | Free-tier rate limit | Wait a minute and run again |

## Project structure

```text
data/faqs/              knowledge base (4 FAQ files)
src/rag_bot.py          the chatbot: chunk, retrieve, generate
tests/data/             golden dataset
tests/conftest.py       cached bot answers, BLOCKED handling
tests/dataset.py        dataset loading, known-failure marking
tests/test_retrieval.py expected chunk in the top 3
tests/test_answers.py   required facts, forbidden text, format
docs/                   test cases, test runs, commands
```

## Roadmap

- [x] **M0** Bootstrap
- [x] **M1** RAG chatbot
- [x] **M2** Golden dataset
- [x] **M3** Deterministic checks
- [ ] **M4** Docker Images


## Limits

- 16 cases demonstrate the approach; they do not measure quality with statistical confidence.
- Single model, free tier, English only, single-turn questions.
- All company names, emails and phone numbers are fictional.

## License

MIT