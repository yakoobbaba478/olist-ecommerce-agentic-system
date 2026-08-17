import json
import sys
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).parent.parent
    ),
)

from evaluation.cases import CASES
from src.agent import answer_question


def evaluate():

    results = []

    print("=" * 80)
    print("OLIST AGENT EVALUATION")
    print("=" * 80)

    for case in CASES:

        print(
            f"\n[{case['id']}]"
        )

        print(
            case["question"]
        )

        try:

            answer, trace = answer_question(
                case["question"]
            )

            result = {
                "id": case["id"],
                "type": case["type"],
                "answer": answer,
                "trace_id": trace.id,
                "status": "completed",
            }

            print(
                "\nANSWER:"
            )

            print(answer)

            print(
                f"\nTRACE: {trace.id}"
            )

        except Exception as exc:

            result = {
                "id": case["id"],
                "type": case["type"],
                "error": str(exc),
                "status": "error",
            }

        results.append(result)

        print("-" * 80)

    Path(
        "evaluation/results"
    ).mkdir(
        parents=True,
        exist_ok=True,
    )

    output = (
        Path("evaluation/results")
        / "results.json"
    )

    output.write_text(
        json.dumps(
            results,
            indent=2,
            default=str,
        )
    )

    print(
        f"\nResults saved to {output}"
    )


if __name__ == "__main__":
    evaluate()