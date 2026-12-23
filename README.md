# LLM answer checker

A Python script that checks a language model's answers to maths questions against a reference set, and reports regressions between runs.

## Why

A model that answers maths questions will be changed over time: a new prompt, a newer model, or a cheaper one. Each change can quietly break answers that used to be right. This script gives a repeatable check:

1. Ask the model every question in a reference set.
2. Pull the final number out of each reply and mark it within a tolerance.
3. Compare with an earlier run and list what got worse and what got better.

It exits with code 1 when anything regressed, so it can gate a change.

## Try it without an API key

The `--mock` flag uses a built-in stand-in model, so the whole flow runs offline at no cost. The stand-in deliberately gets one question wrong to show a failure.

```bash
python checker.py questions.json --mock --baseline baseline_results.json
```

```
Model: mock
Passed 11 of 12 (92%)

  FAIL vol-02: expected 0.576, got 1.576

Saved results.json

Compared with baseline_results.json:
  Regressions (passed before, fail now): vol-02
  Fixes (failed before, pass now): none
```

## Run it against a real model

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key
python checker.py questions.json --model claude-opus-5-6 --out opus.json
python checker.py questions.json --model claude-haiku-5-5 --baseline opus.json
```

The second command answers a practical question: does the cheaper model get the same questions right? A real run sends each question to the API and is billed to your account.

## Question format

`questions.json` is a list of objects:

```json
{"id": "geo-02", "question": "Find the area ...", "answer": 28.27, "tolerance": 0.01}
```

`tolerance` is optional and defaults to 0.01. `mock_wrong` is only used by the stand-in model.

## Design notes

- The model is told to end with `ANSWER: <number>`. If it ignores that, the script falls back to the last number in the reply. A reply with no number is marked wrong.
- The model is passed in as a plain function, `ask(question) -> reply`. That keeps grading and comparison testable without a network, and makes it easy to add another provider.
- Results are saved as JSON so any two runs can be compared later.

## Limits

- It handles questions with a single numeric answer. Algebraic expressions, fractions written as `3/8`, and worded answers need a different grader.
- A question set of 12 shows the method. A real check needs many more questions per topic before a pass rate means much.
- Models do not always give the same reply twice, so one failed question in one run is a signal to look, not proof.

## Tests

```bash
python -m unittest
```

## Author

Kerby Mendoza. The questions are my own and were written for this project.
