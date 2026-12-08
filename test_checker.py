import subprocess
import sys
import unittest
from pathlib import Path

from checker import check_answer


PROJECT = Path(__file__).resolve().parent
POLICY = PROJECT / "examples" / "policy.txt"


class CheckerTests(unittest.TestCase):
    def test_examples_through_cli(self):
        cases = (
            (
                "You have 30 days to return unopened items.",
                ["SUPPORTED"],
                "Unopened items can be returned within 30 days.",
            ),
            ("Return shipping is free.", ["UNSUPPORTED"], None),
            (
                "Refunds are sent to the original payment method, and return shipping is free.",
                ["SUPPORTED", "UNSUPPORTED"],
                "Refunds are sent to the original payment method.",
            ),
        )
        for answer, expected, evidence in cases:
            with self.subTest(answer=answer):
                result = subprocess.run(
                    [sys.executable, str(PROJECT / "checker.py"), str(POLICY), answer],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                lines = result.stdout.splitlines()
                labels = [line.split("\t", 1)[0] for line in lines if "\t" in line]
                self.assertEqual(labels, expected)
                evidence_lines = [line for line in lines if line.startswith("  Evidence: ")]
                self.assertEqual(evidence_lines, [f"  Evidence: {evidence}"] if evidence else [])

    def test_preserves_deadline_qualifiers_and_negation(self):
        reference = (
            "Accessories and unopened items can be returned within 14 days.\n"
            "Opened items cannot be returned within 14 days.\n"
            "Damaged items can be returned within 14 days?\n"
            "You can exchange items if they are defective."
        )
        cases = (
            ("You can return accessories and unopened items within 14 days.", True),
            ("You have 30 days to return accessories and unopened items.", False),
            ("You have 14 days to return items.", False),
            ("You have 14 days to return opened items.", False),
            ("You have 14 days to return damaged items.", False),
            ("YOU CAN EXCHANGE ITEMS IF THEY ARE DEFECTIVE!", True),
            ("You can exchange items.", False),
        )
        for answer, supported in cases:
            with self.subTest(answer=answer):
                verdict, = check_answer(reference, answer)
                self.assertEqual(verdict.supported, supported)


if __name__ == "__main__":
    unittest.main()
