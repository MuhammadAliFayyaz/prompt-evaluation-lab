# Prompt Evaluation Lab

A small Python lab that tests two prompt templates on labeled support tickets. Instead of trusting an LLM answer because it *looks* right, evaluate it with a repeatable test suite.

> **Learning project:** AI-assisted educational prototype. The default run uses invented, fixed response fixtures. It does not measure a real LLM's performance, and no live API result is claimed.

## What you learn

- Prompt engineering and structured JSON output
- Comparing prompts on identical inputs
- Checking JSON syntax, schema and category correctness
- Inspecting failures instead of trusting a single accuracy number
- Saving evaluation outcomes as CSV and testing logic with unit tests

## How it works

```text
Labeled fictional tickets + two prompt templates
                        |
           mock responses or optional LLM API
                        |
              parse and validate the JSON
                        |
           compare category with expected label
                        |
       metrics + failures + CSV (Excel-readable)
```

### 1. Two prompts, one task

Both prompts classify a support ticket into one of four labels:

| Label | Meaning |
|---|---|
| billing | Payments, invoices, receipts |
| technical | Errors, crashes or bugs |
| account | Sign-in or profile access |
| other | General questions or feature requests |

The **basic** prompt names the categories and asks for JSON. The **structured** prompt defines the categories, shows the exact JSON shape and asks for only that shape.

For example:

```text
Ticket: The dashboard crashes when I export a report.
Expected class: technical
Example valid model output: {"category":"technical"}
```

The expected class is never sent to the live model. It is reserved for scoring.

### 2. How to run (Windows, VS Code)

Python 3.10+ only; there is nothing to install with pip. Open PowerShell in this project folder.

```powershell
py evaluate.py
py -m unittest -v
```

The default run makes **no API calls** and costs nothing. It saves 16 rows (8 tickets × 2 prompts) as `results.csv`. Open it in Excel or VS Code.

Expected console output from the fixed mock fixtures:

| Prompt | Tickets | JSON valid | Schema valid | Category accuracy |
|---|---:|---:|---:|---:|
| Basic | 8 | 75.0% | 62.5% | 50.0% |
| Structured | 8 | 100.0% | 100.0% | 87.5% |

**Important:** These percentages are intentionally constructed examples to verify the evaluator, not evidence that a structured prompt improves a real model by 37.5 percentage points. Open `example_results.csv` for the sample report.

### 3. Demo it in an interview

1. Open `tickets.json`: show eight fictional tickets and their human-assigned categories.
2. Open `PROMPTS` near the start of `evaluate.py` and compare the two instructions.
3. Run `py evaluate.py`; show the three metrics.
4. Find T06 in the failed cases: valid JSON with the key `"label"`, not the required key `"category"`.
5. Find T08 in the structured variant: the schema is correct but the answer is still wrong.
6. Run the tests and open `results.csv`. Explain why a bug can pass the format check and fail the correctness check.

### 4. Optional real API experiment

Only do this if you already have an authorized [OpenRouter API key](https://openrouter.ai/settings/keys). Choose a specific currently free model ID ending in `:free` from the [model directory](https://openrouter.ai/models), confirm its current availability and account limits, and use fictional data only. The CLI rejects paid model IDs; `openrouter/free` is allowed for exploration but may choose different models per request, so prefer a fixed free model when comparing prompts. Even free models can have rate limits. A full run attempts 16 requests with no retries.

In Windows PowerShell, enter the key privately using a secure prompt (don't put it in source code or your shell command history):

```powershell
$secret = Read-Host "OpenRouter key (private)" -AsSecureString
$env:OPENROUTER_API_KEY = [System.Net.NetworkCredential]::new("", $secret).Password
Remove-Variable secret
$env:OPENROUTER_MODEL = "replace-with-a-verified-model-id:free"
py evaluate.py --live --output live_results.csv
Remove-Item Env:OPENROUTER_API_KEY
Remove-Item Env:OPENROUTER_MODEL
```

The code uses the official [OpenRouter chat-completion endpoint](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion) with a Bearer authorization header and JSON request body. No keys are stored or printed. If an HTTP or parsing error occurs, the script reports the error for that ticket instead of silently dropping it. The real-call implementation has not been executed against a live model in this starter project.

## Code walkthrough (simple English)

Read `evaluate.py` from top to bottom.

**Step 1 — Imports and data**

- `import json`: read the dataset and convert model text into Python dictionaries.
- `import csv`: export one record per evaluation.
- `import os`: read credentials from environment variables.
- `from pathlib import Path`: create portable file paths.
- `from urllib import request`: optional HTTP client included in Python.

`CATEGORIES` is a set of allowed labels. `PROMPTS` contains two named prompt strings. `MOCK_OUTPUTS` contains responses that simulate success and failure; the program looks them up without calling an LLM.

**Step 2 — Validate the output**

```python
obj = json.loads(raw, parse_constant=reject_json_constant)
```

Convert the raw text into a Python object. If JSON is malformed (or contains nonstandard constants like NaN), parsing fails.

```python
if not isinstance(obj, dict) or set(obj) != {"category"}:
    return True, False, "", "expected exactly one category key"
```

The JSON may be valid yet have the wrong shape. A dictionary with exactly the `category` key is required.

```python
if not isinstance(category, str) or category not in CATEGORIES:
    return True, False, "", "category not in allowed set"
```

The category must be a string and match one of the four labels. This rejects invented labels.

**Step 3 — Test the prompts**

```python
for prompt_name, prompt in PROMPTS.items():
    for ticket in tickets:
```

The outer loop selects a prompt. The inner loop runs every ticket for that prompt. Both prompts use the same dataset and the same selected live model (if enabled).

```python
raw = get_response(prompt_name, prompt, ticket)
json_ok, schema_ok, actual, reason = parse_response(raw)
correct = schema_ok and actual == ticket["expected"]
```

1. Get the model response (or mock fixture).
2. Check its format.
3. Compare the actual label to the expected label only after the format is valid.

**Step 4 — Compute the metrics**

```python
accuracy = sum(row["category_correct"] for row in subset) / total
```

Python counts `True` as 1, `False` as 0. In the basic mock fixture, 4 of the 8 attempts are correct, so accuracy is 4 ÷ 8 = 50%.

- JSON validity rate = parseable JSON attempts / all attempts.
- Schema validity rate = attempts matching the expected structure / all attempts.
- Category accuracy = correct, schema-valid attempts / all attempts.

Use **all** attempts as the denominator. Failures count against the rates; otherwise, errors would inflate the score.

**Step 5 — Export**

`csv.DictWriter` writes dictionaries as spreadsheet rows. Formula-like text returned by a model is neutralized before writing to protect spreadsheet users. `writeheader()` writes column names. `writerows()` writes every attempt.

## Files

| File | Purpose |
|---|---|
| `evaluate.py` | Prompt templates, validation, optional API client, evaluation and reporting |
| `tickets.json` | Eight fictional labeled tickets |
| `test_evaluate.py` | Offline automated unit tests |
| `example_results.csv` | Generated mock demonstration output |
| `.gitignore` | Ignores secrets, caches and the default generated report |

## Interview questions

**Why do we need evaluation for LLMs?**  
A response can sound confident but still contain incorrect data. Evaluation checks outputs against expected behavior and detects regressions.

**What's the difference between JSON validity and schema validity?**  
`{"label":"billing"}` is valid JSON, but our schema requires `{"category":"billing"}`.

**Can structured valid JSON be wrong?**  
Yes. `{"category":"technical"}` is valid and schema-correct even if the ticket is about billing. We also need task accuracy.

**How would you test a new prompt fairly?**  
Keep the model, temperature, task and test cases constant. Compare results on the same unseen labeled examples. Look at failures as well as accuracy.

**Is 87.5% measured on a real LLM?**  
No. Those numbers are generated by deliberately fixed mock responses in the educational demonstration. The optional live mode lets you collect real outputs.

**How would an AI testing company use this?**  
Store representative test cases, measure whether prompts behave as expected, and run the checks again when prompts or models change to catch regressions.

## Limitations and follow-up exercises

- Eight synthetic cases demonstrate software logic only. They are not a statistically reliable benchmark.
- Templates and mock fixtures were manually written; editing a prompt does not change mock responses. Edit the fixtures to experiment with failure handling, or use optional live mode with a currently free model and your authorized key.
- Live outputs may change even with temperature 0. Hold model and parameters constant, track model/version, run multiple repetitions and use a larger held-out dataset before drawing conclusions.
- Our evaluator uses exact category matching. Real AI systems may need factuality, safety, semantic similarity, latency, cost and human quality checks.
- A production pipeline would add retries with limits, secret management, privacy controls and CI integration.

To rehearse, recreate the parsing function yourself, add a fictional dataset case and both corresponding mock fixtures, and predict the new rates before running the script. Describe this honestly as an AI-assisted learning project until you have implemented and tested your own changes.
