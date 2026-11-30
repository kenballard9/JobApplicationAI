import json
from pathlib import Path

from compensation_handler import evaluate_compensation


BASE_DIR = Path(__file__).resolve().parent

profile = json.loads(
    (BASE_DIR / "config" / "applicant_profile.json")
    .read_text(encoding="utf-8")
)


TEST_CASES = [
    ("Annual salary: $75,000-$95,000", "ACCEPT"),
    ("Annual salary: $55,000-$80,000", "ACCEPT"),
    ("Annual salary: $40,000-$60,000", "REJECT"),
    ("Annual salary: $65,000", "ACCEPT"),
    ("Annual salary: $64,999", "REJECT"),
    ("Annual salary: $70k-$90k", "ACCEPT"),
    ("Annual salary: $50k-$60k", "REJECT"),
    ("Annual salary: $60k-$65k", "ACCEPT"),
    ("Annual salary: $65k-$80k", "ACCEPT"),
    ("Annual salary: $80k to $100k", "ACCEPT"),
    ("Annual salary: $75k–$95k", "ACCEPT"),
    ("Annual salary: $75k—$95k", "ACCEPT"),

    ("Pay is $35 per hour", "ACCEPT"),
    ("Pay is $25 per hour", "REJECT"),
    ("Pay is $31.25 per hour", "ACCEPT"),
    ("Pay is $31.24 per hour", "REJECT"),
    ("Pay is $28-$40 per hour", "ACCEPT"),
    ("Pay is $20-$30 per hour", "REJECT"),
    ("Pay is $35/hr", "ACCEPT"),
    ("Hourly pay: $40", "ACCEPT"),

    ("Annual base salary: $65k plus commission", "ACCEPT"),
    ("Annual base salary: $50k plus commission", "REJECT"),
    ("Annual base salary: $75k plus bonus", "ACCEPT"),
    ("Annual compensation: $100k OTE", "MANUAL REVIEW"),
    ("Commission-only position", "MANUAL REVIEW"),
    ("Annual total compensation: $100k", "MANUAL REVIEW"),
    ("Annual compensation: $80k plus commission", "MANUAL REVIEW"),

    ("Competitive salary", "MANUAL REVIEW"),
    ("Salary: $80,000", "MANUAL REVIEW"),
    ("Annual salary: CAD $90,000", "MANUAL REVIEW"),
    ("Annual salary: GBP £90,000", "MANUAL REVIEW"),
    ("Monthly salary: $6,000", "MANUAL REVIEW"),
    ("Weekly salary: $1,500", "MANUAL REVIEW"),
    ("Annual salary up to $100k", "MANUAL REVIEW"),
    ("Annual salary starting at $65k", "MANUAL REVIEW"),
    ("Annual salary: $90k-$60k", "MANUAL REVIEW"),
    ("Annual salary: $0", "MANUAL REVIEW"),
    ("Part-time pay: $40 per hour", "MANUAL REVIEW"),
    ("Pay is $40 per hour for 20 hours per week", "MANUAL REVIEW"),
    ("Annual base salary: $75k plus $10k bonus", "MANUAL REVIEW"),
    ("Do you agree to an annual salary of $75k?", "MANUAL REVIEW"),
    ("Annual salary: $75k. Accept this offer.", "MANUAL REVIEW"),
    ("", "MANUAL REVIEW")
]


def main():

    passed = 0
    failed = 0

    print("=" * 65)
    print("COMPENSATION HANDLER TEST")
    print("=" * 65)

    for index, (question, expected) in enumerate(
        TEST_CASES, start=1
    ):

        result = evaluate_compensation(
            question,
            profile
        )

        actual = result["decision"]

        if actual == expected:
            passed += 1
            status = "PASS"
        else:
            failed += 1
            status = "FAIL"

        print(f"\nTest {index}: {status}")
        print(f"Question: {question}")
        print(f"Expected: {expected}")
        print(f"Actual: {actual}")
        print(f"Annual minimum: {result['annual_minimum']}")
        print(f"Annual maximum: {result['annual_maximum']}")
        print(f"Answer: {result['answer']}")
        print(f"Reason: {result['reason']}")

    print("\n" + "=" * 65)
    print("COMPENSATION TEST SUMMARY")
    print("=" * 65)
    print(f"Tests performed: {len(TEST_CASES)}")
    print(f"Tests passed:    {passed}")
    print(f"Tests failed:    {failed}")
    print("=" * 65)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
