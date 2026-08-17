import json

from src.agent import answer_question


def print_answer(result):
    """
    Nicely print the structured answer to stdout.

    Args:
        result (dict): The structured answer dict containing `answer`, `explanation`, `statistics`, and `caveats`.

    Returns:
        None
    """

    print()
    print("=" * 80)
    print("ANSWER")
    print("=" * 80)

    print(
        result.get(
            "answer",
            "No answer available.",
        )
    )

    print()
    print("EXPLANATION")
    print("=" * 80)

    print(
        result.get(
            "explanation",
            "",
        )
    )

    statistics = result.get(
        "statistics",
        {},
    )

    if statistics:

        print()
        print("STATISTICS")
        print("=" * 80)

        for key, value in statistics.items():

            label = (
                key
                .replace("_", " ")
                .title()
            )

            print(
                f"{label}: {value}"
            )

    caveats = result.get(
        "caveats",
        [],
    )

    if caveats:

        print()
        print("CAVEATS")
        print("=" * 80)

        for caveat in caveats:

            print(
                f"• {caveat}"
            )


def main():
    """
    Interactive REPL loop: prompt the user for questions and display answers and optional trace.

    Returns:
        None
    """

    print("=" * 80)
    print("OLIST ANALYTICS AGENT")
    print("=" * 80)

    while True:

        question = input(
            "\nAsk a question (or 'exit'): "
        ).strip()

        if question.lower() in {
            "exit",
            "quit",
        }:

            break

        if not question:

            continue

        answer, trace = answer_question(
            question
        )

        print_answer(answer)

        show_trace = input(
            "\nShow execution trace? [y/N]: "
        ).strip().lower()

        if show_trace == "y":

            trace.pretty_print()


if __name__ == "__main__":
    main()