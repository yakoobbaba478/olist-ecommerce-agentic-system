import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agent import answer_question
from src.search_baseline import PlainSearchBaseline


CASES = ROOT / "evaluation" / "connected_questions.json"


def main():

    with open(CASES) as f:
        cases = json.load(f)

    baseline = PlainSearchBaseline()

    print()
    print("=" * 80)
    print("3.2 CONNECTED DATA EVALUATION")
    print("=" * 80)

    for case in cases:

        question = case["question"]

        print()
        print("-" * 80)
        print(case["id"])
        print()
        print("QUESTION:")
        print(question)

        # ------------------------------------------------
        # Plain search
        # ------------------------------------------------

        print()
        print("PLAIN SEARCH BASELINE")
        print("-" * 40)

        try:
            baseline_answer = baseline.answer(
                question
            )

            print(baseline_answer)

        except Exception as exc:

            print(
                f"Baseline error: {exc}"
            )

        # ------------------------------------------------
        # Agentic system
        # ------------------------------------------------

        print()
        print("SQL / AGENTIC SYSTEM")
        print("-" * 40)

        try:
            answer, trace = answer_question(
                question
            )

            print(answer)

        except Exception as exc:

            print(
                f"Agent error: {exc}"
            )

        print()
        print("=" * 80)


if __name__ == "__main__":
    main()