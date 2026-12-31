# Prompt Evaluation Lab

**Beginner edition · Python lists, loops and conditions**

A prompt is the instruction you give an AI model. Prompt evaluation means checking how well its answers match the answers we expect.

> This is an AI-assisted learning project. The beginner program uses fictional, prewritten responses. It does not call AI models, measure actual AI quality, or prove one prompt is better.

## Start here: a tiny example

Imagine a customer sends this message to a support team:

> I cannot log in

You want an AI assistant to classify it as an account, billing, technical or other issue.

You could write two instructions:

- **Basic:** "Classify the support ticket."
- **Detailed:** "Classify it as account, billing, technical or other. Return exactly one lowercase label."

In our fictional example, the first response is wrong (`technical`), while the second is correct (`account`). We need to test several examples instead of judging from one answer.

## Run this project

1. Download or clone this repository; open it in VS Code.
2. Open a terminal in the project folder.
3. Run:

```powershell
py beginner.py
```

If you use macOS or Linux, run `python3 beginner.py`.

Python 3 is all you need. No packages, subscriptions, API keys or model downloads.

## What the program shows

```text
I cannot log in
Expected: account | Basic: technical | Detailed: account
My invoice is wrong
Expected: billing | Basic: billing | Detailed: billing
The app crashes
Expected: technical | Basic: technical | Detailed: technical
Request a feature
Expected: other | Basic: technical | Detailed: technical

Mock results (correct / total):
Basic: 2 / 4
Detailed: 3 / 4
```

Both sets of responses are made up for practice. The detailed set gets 3 correct out of 4, but that does **not** mean a real detailed prompt achieves 75% accuracy.

## Understand every part of `beginner.py`

| Code | Meaning |
|---|---|
| `tickets = [...]` | A list of four fictional customer messages. |
| `expected = [...]` | The correct category for each message, in the same order. |
| `basic = [...]` | Fictional answers representing the basic prompt. |
| `detailed = [...]` | Fictional answers representing the detailed prompt. |
| `basic_correct = 0` | Start counting correct basic answers from zero. |
| `detailed_correct = 0` | Start counting correct detailed answers from zero. |
| `for i in range(len(tickets)):` | Visit the four tickets one at a time. The index `i` is 0, 1, 2, then 3. |
| `if basic[i] == expected[i]:` | Compare the basic answer to the correct answer for the same ticket. |
| `basic_correct += 1` | Add one only when the answer matches. |
| The next `if` and `+= 1` | Repeat that check for the detailed answer. |
| `print(tickets[i])` and the next print | Display each ticket along with its expected and fictional answers. |
| `total = len(tickets)` | Count all the tickets (4). |
| Final `print` lines | Show the number of correct answers out of the total. |

For the first ticket, `i = 0`:

- `expected[0]` is `"account"`.
- `basic[0]` is `"technical"`, so its count stays 0.
- `detailed[0]` is `"account"`, so its count becomes 1.

The loop then runs the same check on indexes 1, 2 and 3.

## Practice by yourself

1. Change `basic[0]` from `"technical"` to `"account"` (edit the first value in the list). Predict the new basic score before running it.
2. Change both incorrect final answers to `"other"`. What are the new scores?
3. Add a fifth ticket with its expected answer to all four lists. The loop adjusts automatically.

**Answers:** 1) 3/4. 2) 4/4 for each if you keep the change from exercise 1. 3) The total becomes 5 and the number of correct answers depends on what you add.

## Explain it in an interview

> "I used an AI-assisted learning exercise to understand prompt evaluation. I compared prewritten fictional responses against expected categories using Python lists, a loop, and conditions. I counted the exact matches and could see which answers failed. The numbers demonstrate the evaluation logic, not real model performance."

## Optional: when you're ready for more

The original, more detailed version is still included. Read [ADVANCED.md](ADVANCED.md) only after you understand the beginner script.

- `py evaluate.py` — larger offline mock evaluation with JSON checks, failure reports, and CSV output.
- `py -m unittest -v` — offline automated tests.
- `py evaluate.py --live` — optional real OpenRouter request, requiring an authorized key and a confirmed free model. See the advanced guide for setup and limitations. The beginner demo never calls it.

Start with `beginner.py`, then learn the advanced version at your own pace.
