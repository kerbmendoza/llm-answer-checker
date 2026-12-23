"""Check a language model's answers to maths questions against a reference set.

For each question the script asks the model, pulls the final number out of the
reply, and marks it right or wrong within a tolerance. It saves the results,
and if you give it an earlier results file it reports regressions: questions
that passed before and fail now.

Usage:
    python checker.py questions.json --mock                      # no API key needed
    python checker.py questions.json --model claude-opus-5-6     # real run
    python checker.py questions.json --mock --baseline baseline_results.json

The script exits with code 1 when there is a regression, so it can be used as
a check before changing a prompt or switching to a cheaper model.
"""
import argparse
import json
import re
import sys

SYSTEM_PROMPT = (
    "You are answering a maths question. Work it out, then finish with a line "
    "in exactly this form: ANSWER: <number>. Give the number only, with no units."
)
ANSWER_LINE = re.compile(r"ANSWER:\s*(-?\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
ANY_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def extract_answer(reply):
    """Return the number the model gave, or None if there is none.

    Prefers the 'ANSWER:' line. If the model ignored the format, falls back to
    the last number in the reply.
    """
    marked = ANSWER_LINE.findall(reply)
    candidates = marked or ANY_NUMBER.findall(reply)
    if not candidates:
        return None
    return float(candidates[-1].replace(",", ""))


def is_correct(given, expected, tolerance=0.01):
    """True when the answer is within the tolerance of the expected value."""
    return given is not None and abs(given - expected) <= tolerance


def grade(questions, ask):
    """Ask every question and return one result per question."""
    results = []
    for item in questions:
        reply = ask(item["question"])
        given = extract_answer(reply)
        results.append({
            "id": item["id"],
            "expected": item["answer"],
            "given": given,
            "passed": is_correct(given, item["answer"], item.get("tolerance", 0.01)),
        })
    return results


def compare(baseline, current):
    """Compare two result lists by question id.

    Returns (regressions, fixes): ids that went from pass to fail, and ids
    that went from fail to pass.
    """
    before = {r["id"]: r["passed"] for r in baseline}
    regressions, fixes = [], []
    for result in current:
        was = before.get(result["id"])
        if was is True and not result["passed"]:
            regressions.append(result["id"])
        elif was is False and result["passed"]:
            fixes.append(result["id"])
    return regressions, fixes


def make_mock_ask(questions):
    """A stand-in model for demos and tests: no network, no cost.

    It answers from the reference set, except that it gets every question
    marked "mock_wrong" wrong, so the report has a failure to show.
    """
    by_question = {q["question"]: q for q in questions}

    def ask(question):
        item = by_question[question]
        value = item["answer"] + (1 if item.get("mock_wrong") else 0)
        return f"Working through it step by step.\nANSWER: {value}"

    return ask


def make_claude_ask(model):
    """Ask a Claude model through the Anthropic API."""
    import anthropic

    # Reads credentials from the environment (ANTHROPIC_API_KEY).
    client = anthropic.Anthropic()

    def ask(question):
        response = client.messages.create(
            model=model,
            max_tokens=2000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": question}],
        )
        if response.stop_reason == "refusal":
            return ""
        return "".join(block.text for block in response.content if block.type == "text")

    return ask


def main():
    parser = argparse.ArgumentParser(description="Check model answers against a reference set.")
    parser.add_argument("questions_path", help="JSON file of questions with reference answers")
    parser.add_argument("--model", default="claude-opus-5-6", help="model ID for a real run")
    parser.add_argument("--mock", action="store_true", help="use the built-in stand-in model")
    parser.add_argument("--baseline", help="earlier results file to compare against")
    parser.add_argument("--out", default="results.json", help="where to save this run's results")
    args = parser.parse_args()

    with open(args.questions_path, encoding="utf-8") as handle:
        questions = json.load(handle)

    ask = make_mock_ask(questions) if args.mock else make_claude_ask(args.model)
    results = grade(questions, ask)

    passed = sum(r["passed"] for r in results)
    print(f"Model: {'mock' if args.mock else args.model}")
    print(f"Passed {passed} of {len(results)} ({passed / len(results):.0%})\n")
    for r in results:
        if not r["passed"]:
            print(f"  FAIL {r['id']}: expected {r['expected']}, got {r['given']}")

    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(results, handle, indent=2)
    print(f"\nSaved {args.out}")

    if args.baseline:
        with open(args.baseline, encoding="utf-8") as handle:
            regressions, fixes = compare(json.load(handle), results)
        print(f"\nCompared with {args.baseline}:")
        print(f"  Regressions (passed before, fail now): {', '.join(regressions) or 'none'}")
        print(f"  Fixes (failed before, pass now): {', '.join(fixes) or 'none'}")
        if regressions:
            sys.exit(1)


if __name__ == "__main__":
    main()
