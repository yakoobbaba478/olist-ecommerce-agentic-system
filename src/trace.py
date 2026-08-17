import json
from datetime import datetime


class Trace:

    def __init__(self, question):
        self.question = question
        self.steps = []
        self.final_answer = None
        self.started_at = datetime.now().isoformat()

    def add(self, step_type, data):
        self.steps.append(
            {
                "step": len(self.steps) + 1,
                "type": step_type,
                "timestamp": datetime.now().isoformat(),
                "data": data,
            }
        )

    def finish(self, answer):
        self.final_answer = answer

    def to_dict(self):
        return {
            "question": self.question,
            "started_at": self.started_at,
            "steps": self.steps,
            "final_answer": self.final_answer,
        }

    def pretty_print(self):
        print()
        print("=" * 80)
        print("                    AGENT EXECUTION TRACE")
        print("=" * 80)

        print()
        print("QUESTION")
        print("-" * 80)
        print(self.question)

        for step in self.steps:
            self._print_step(step)

        print()
        print("=" * 80)
        print("FINAL ANSWER")
        print("=" * 80)

        self._print_value(self.final_answer)

        print()
        print("=" * 80)

    def _print_step(self, step):

        step_number = step["step"]
        step_type = step["type"]
        data = step["data"]

        title = step_type.replace("_", " ").upper()

        if step_type in {
            "classification",
            "plan",
            "review",
            "decision",
        }:
            icon = "🔵"

        elif step_type in {
            "tool_call",
            "llm_call",
            "action",
        }:
            icon = "🟡"

        elif step_type in {
            "tool_result",
            "worker_results",
            "evidence",
        }:
            icon = "🟢"

        elif step_type in {
            "tool_error",
            "system_error",
            "failure",
        }:
            icon = "🔴"

        else:
            icon = "⚪"

        print()
        print(f"{icon} STEP {step_number} · {title}")
        print("-" * 80)

        if step_type == "classification":

            print(
                f"Decision : {data.get('category')}"
            )

            if data.get("reason"):
                print(
                    f"Why      : {data['reason']}"
                )

        elif step_type == "plan":

            print("Decision : Decompose the question")
            print()

            tasks = data.get("tasks", [])

            for index, task in enumerate(tasks, 1):
                print(
                    f"  Task {index}: {task}"
                )

        elif step_type == "tool_call":

            print(
                f"Tool     : {data.get('tool')}"
            )

            if data.get("purpose"):
                print(
                    f"Purpose  : {data['purpose']}"
                )

            if data.get("tables"):
                print("Tables   :")
                for table in data["tables"]:
                    print(f"  • {table}")

            if data.get("operation"):
                print("Operations:")
                for operation in data["operation"]:
                    print(f"  • {operation}")

            if data.get("sql"):
                print()
                print("SQL:")
                print(data["sql"])

            if data.get("result") is not None:
                print()
                print("Result:")
                self._print_value(data["result"])

        elif step_type == "tool_result":

            print("Evidence returned from database:")
            self._print_value(data)

        elif step_type == "worker_results":

            print("Worker evidence:")
            self._print_value(data)

        elif step_type == "review":

            print("Validation:")
            self._print_value(data)

        elif step_type == "evidence":

            print("Evidence summary:")
            self._print_value(data)

        elif step_type == "llm_call":

            if data.get("latency_ms") is not None:
                print(
                    f"Latency  : {data['latency_ms']} ms"
                )

            if data.get("tool_calls"):
                print(
                    f"Tool calls: {len(data['tool_calls'])}"
                )

        elif step_type in {
            "tool_error",
            "system_error",
            "failure",
        }:

            print("Status   : FAILED")

            if data.get("tool"):
                print(
                    f"Tool     : {data['tool']}"
                )

            if data.get("error"):
                print(
                    f"Error    : {data['error']}"
                )

        else:

            self._print_value(data)

    def _print_value(self, value):

        if value is None:
            print("None")
            return

        if isinstance(value, str):
            print(value)
            return

        print(
            json.dumps(
                value,
                indent=2,
                default=str,
            )
        )

# import json
# import time


# class Trace:

#     def __init__(self, question):

#         """
#         Initialize a Trace for a running question.

#         Args:
#             question (str): The user's question being traced.
#         """

#         self.question = question
#         self.events = []
#         self.started_at = time.time()
#         self.final_answer = None

#     def add(
#         self,
#         event_type,
#         data,
#     ):

#         """
#         Record an event in the trace.

#         Args:
#             event_type (str): A short label for the event.
#             data (any): Structured data associated with the event.
#         """

#         self.events.append(
#             {
#                 "timestamp": time.time(),
#                 "type": event_type,
#                 "data": data,
#             }
#         )

#     def finish(self, answer):

#         """
#         Mark the trace as finished with a final answer and record it.

#         Args:
#             answer (any): The final answer object to store.
#         """

#         self.final_answer = answer

#         self.add(
#             "final_answer",
#             {
#                 "answer": answer
#             },
#         )

#     def to_dict(self):

#         """
#         Serialize the Trace to a plain dictionary.

#         Returns:
#             dict: The trace as a serializable dictionary including duration and events.
#         """

#         return {
#             "question": self.question,
#             "duration_ms": round(
#                 (
#                     time.time()
#                     - self.started_at
#                 ) * 1000
#             ),
#             "events": self.events,
#             "final_answer": self.final_answer,
#         }

#     def pretty_print(self):

#         """
#         Pretty-print the trace to standard output for human inspection.

#         Returns:
#             None
#         """

#         print("\n")
#         print("=" * 80)
#         print("EXECUTION TRACE")
#         print("=" * 80)

#         for i, event in enumerate(
#             self.events,
#             start=1,
#         ):

#             print(
#                 f"\n[{i}] {event['type']}"
#             )

#             print(
#                 json.dumps(
#                     event["data"],
#                     indent=2,
#                     default=str,
#                 )
#             )