"""Compare two prompts using an offline demo or an optional real model.

Python 3.10+, standard library only. No network request unless --live is used.
"""

import argparse
import csv
import json
import os
from pathlib import Path
from urllib import error, request

BASE_DIR = Path(__file__).resolve().parent
CATEGORIES = {"billing", "technical", "account", "other"}
PROMPTS = {
    "basic": "Classify this support ticket as billing, technical, account or other. Return the category in JSON.",
    "structured": (
        "Choose exactly one category: billing (payments, invoices, receipts), "
        "technical (errors, crashes, bugs), account (sign-in or profile access), "
        "or other (general questions or feature requests). "
        'Return only a JSON object with one key, like {"category":"billing"}. '
        "Use lowercase labels. Do not include explanations or Markdown."
    ),
}

# These are invented response fixtures, not model-generated predictions.
# Fixed cases deliberately include invalid JSON, bad schema and wrong categories
# so the evaluator and report can be demonstrated without an API key.
MOCK_OUTPUTS = {
    "basic": {
        "T01": '{"category":"billing"}',
        "T02": 'Technical',
        "T03": '{"category":"account"}',
        "T04": '{"category":"technical"}',
        "T05": '{"category":"billing"}',
        "T06": '{"label":"technical"}',
        "T07": '{"category":"account"}',
        "T08": 'This is a feature request.',
    },
    "structured": {
        "T01": '{"category":"billing"}',
        "T02": '{"category":"technical"}',
        "T03": '{"category":"account"}',
        "T04": '{"category":"other"}',
        "T05": '{"category":"billing"}',
        "T06": '{"category":"technical"}',
        "T07": '{"category":"account"}',
        "T08": '{"category":"technical"}',
    },
}


def load_tickets(path):
    """Load and check a small labeled dataset."""
    with Path(path).open(encoding="utf-8") as file:
        tickets = json.load(file)
    if not isinstance(tickets, list) or not tickets:
        raise ValueError("Dataset must be a non-empty list.")
    seen = set()
    for ticket in tickets:
        if not isinstance(ticket, dict):
            raise ValueError("Each ticket must be an object.")
        if not all(isinstance(ticket.get(key), str) and ticket[key].strip()
                   for key in ("id", "text", "expected")):
            raise ValueError("Each ticket needs non-empty id, text and expected strings.")
        if ticket["expected"] not in CATEGORIES or ticket["id"] in seen:
            raise ValueError("Use unique IDs and one of the four expected categories.")
        seen.add(ticket["id"])
    return tickets


def reject_json_constant(value):
    """Python accepts NaN by default, but it is not standard JSON."""
    raise ValueError(f"Non-JSON constant: {value}")


def parse_response(raw):
    """Return (JSON valid, schema valid, category, failure reason)."""
    try:
        obj = json.loads(raw, parse_constant=reject_json_constant)
    except (ValueError, TypeError):
        return False, False, "", "invalid JSON"
    if not isinstance(obj, dict) or set(obj) != {"category"}:
        return True, False, "", "expected exactly one category key"
    category = obj["category"]
    if not isinstance(category, str) or category not in CATEGORIES:
        return True, False, "", "category not in allowed set"
    return True, True, category, ""


def call_openrouter(prompt, ticket_text, api_key, model):
    """Send one fictional ticket to the selected model, if explicitly requested."""
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": ticket_text},
        ],
        "temperature": 0,
        "max_tokens": 100,
    }
    req = request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}",
                 "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            data = json.load(response)
        content = data["choices"][0]["message"]["content"]
        if not isinstance(content, str):
            raise ValueError("Model returned no text.")
        return content
    except error.HTTPError as exc:
        raise RuntimeError(f"OpenRouter HTTP {exc.code}") from None
    except (error.URLError, TimeoutError):
        raise RuntimeError("OpenRouter connection failed or timed out.") from None
    except (KeyError, IndexError, TypeError, ValueError):
        raise RuntimeError("Unexpected OpenRouter response structure.") from None


def evaluate(tickets, get_response, mode):
    """Run the same tickets for each prompt and keep every success/failure."""
    rows = []
    for prompt_name, prompt in PROMPTS.items():
        for ticket in tickets:
            try:
                raw = get_response(prompt_name, prompt, ticket)
                json_ok, schema_ok, actual, reason = parse_response(raw)
                correct = schema_ok and actual == ticket["expected"]
                if schema_ok and not correct:
                    reason = "wrong category"
                status = "pass" if correct else "fail"
            except RuntimeError as exc:
                raw, actual, reason = "", "", str(exc)
                json_ok = schema_ok = correct = False
                status = "request error"
            rows.append({
                "mode": mode, "prompt": prompt_name, "ticket_id": ticket["id"],
                "ticket": ticket["text"], "expected": ticket["expected"],
                "actual": actual, "json_valid": json_ok, "schema_valid": schema_ok,
                "category_correct": correct, "status": status,
                "failure_reason": reason, "raw_output": raw,
            })
    return rows


def summarize(rows):
    """Divide correct predictions by ALL attempted tickets, not just valid ones."""
    summary = {}
    for prompt_name in PROMPTS:
        subset = [row for row in rows if row["prompt"] == prompt_name]
        total = len(subset)
        if total == 0:
            raise ValueError("No results to summarize.")
        summary[prompt_name] = {
            "total": total,
            "json_rate": sum(row["json_valid"] for row in subset) / total,
            "schema_rate": sum(row["schema_valid"] for row in subset) / total,
            "accuracy": sum(row["category_correct"] for row in subset) / total,
            "request_errors": sum(row["status"] == "request error" for row in subset),
        }
    return summary


def spreadsheet_value(value):
    """Prevent untrusted model text from being interpreted as an Excel formula."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(rows, path):
    """Save individual outcomes for Excel or another analysis tool."""
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(
            {key: spreadsheet_value(value) for key, value in row.items()}
            for row in rows
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true",
                        help="Send fictional tickets to OpenRouter with a free model.")
    parser.add_argument("--data", type=Path, default=BASE_DIR / "tickets.json")
    parser.add_argument("--output", type=Path, default=BASE_DIR / "results.csv")
    args = parser.parse_args(argv)

    try:
        tickets = load_tickets(args.data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if args.live:
        api_key = os.environ.get("OPENROUTER_API_KEY")
        model = os.environ.get("OPENROUTER_MODEL")
        if not api_key or not model:
            parser.error("--live needs OPENROUTER_API_KEY and OPENROUTER_MODEL.")
        # Reject paid model identifiers before making a network request.
        if not (model == "openrouter/free" or model.endswith(":free")):
            parser.error("--live accepts free model IDs ending in :free or openrouter/free.")
        mode = f"live ({model})"

        def get_response(_name, prompt, ticket):
            return call_openrouter(prompt, ticket["text"], api_key, model)
    else:
        mode = "mock (fixed invented responses; NOT model evaluation)"
        if any(ticket["id"] not in MOCK_OUTPUTS[prompt_name]
               for prompt_name in PROMPTS for ticket in tickets):
            parser.error("Mock mode needs a fixture for every ticket ID in MOCK_OUTPUTS.")

        def get_response(name, _prompt, ticket):
            return MOCK_OUTPUTS[name][ticket["id"]]

    rows = evaluate(tickets, get_response, mode)
    print(f"Mode: {mode}\n")
    print(f"{'Prompt':<12} {'N':>3} {'JSON valid':>12} {'Schema valid':>14} {'Accuracy':>10} {'Errors':>7}")
    for name, metrics in summarize(rows).items():
        print(f"{name:<12} {metrics['total']:>3} {metrics['json_rate']:>12.1%} "
              f"{metrics['schema_rate']:>14.1%} {metrics['accuracy']:>10.1%} "
              f"{metrics['request_errors']:>7}")
    print("\nFailed cases:")
    for row in rows:
        if not row["category_correct"]:
            print(f"  {row['prompt']:<10} {row['ticket_id']} | expected={row['expected']} "
                  f"actual={row['actual'] or '(none)'} | {row['failure_reason']}")
    try:
        write_csv(rows, args.output)
    except OSError as exc:
        parser.error(f"Could not write CSV: {exc}")
    print(f"\nSaved {len(rows)} attempts to {args.output}")
    # An unavailable API should not appear to be a successful live experiment.
    return 1 if args.live and any(row["status"] == "request error" for row in rows) else 0


if __name__ == "__main__":
    raise SystemExit(main())
