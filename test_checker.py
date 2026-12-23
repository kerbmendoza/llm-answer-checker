import unittest

from checker import compare, extract_answer, grade, is_correct, make_mock_ask


class ExtractAnswerTests(unittest.TestCase):
    def test_reads_the_answer_line(self):
        self.assertEqual(extract_answer("3x = 15, so x = 5.\nANSWER: 5"), 5)

    def test_uses_the_last_answer_line(self):
        self.assertEqual(extract_answer("ANSWER: 4\nI made an error.\nANSWER: 5"), 5)

    def test_handles_decimals_negatives_and_commas(self):
        self.assertEqual(extract_answer("ANSWER: -0.576"), -0.576)
        self.assertEqual(extract_answer("ANSWER: 1,250.5"), 1250.5)

    def test_falls_back_to_the_last_number(self):
        self.assertEqual(extract_answer("The legs are 6 and 8, so it is 10"), 10)

    def test_returns_none_when_there_is_no_number(self):
        self.assertIsNone(extract_answer("I cannot work that out."))


class IsCorrectTests(unittest.TestCase):
    def test_within_tolerance(self):
        self.assertTrue(is_correct(28.274, 28.27, 0.01))

    def test_outside_tolerance(self):
        self.assertFalse(is_correct(28.3, 28.27, 0.01))

    def test_missing_answer_is_wrong(self):
        self.assertFalse(is_correct(None, 5))


class GradeTests(unittest.TestCase):
    questions = [
        {"id": "a", "question": "What is 2 + 2?", "answer": 4},
        {"id": "b", "question": "What is 3 x 3?", "answer": 9, "mock_wrong": True},
    ]

    def test_grades_each_question(self):
        results = grade(self.questions, make_mock_ask(self.questions))
        self.assertEqual([r["passed"] for r in results], [True, False])
        self.assertEqual(results[1]["given"], 10)


class CompareTests(unittest.TestCase):
    def test_finds_regressions_and_fixes(self):
        baseline = [{"id": "a", "passed": True}, {"id": "b", "passed": False}, {"id": "c", "passed": True}]
        current = [{"id": "a", "passed": False}, {"id": "b", "passed": True}, {"id": "c", "passed": True}]
        self.assertEqual(compare(baseline, current), (["a"], ["b"]))

    def test_new_questions_are_neither(self):
        self.assertEqual(compare([], [{"id": "new", "passed": False}]), ([], []))


if __name__ == "__main__":
    unittest.main()
