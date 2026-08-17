from concurrent.futures import (
    ThreadPoolExecutor,
    as_completed,
)

from .sql_agent import run_sql_agent


def run_single_worker(
    task,
    trace=None,
):
    """
    Execute a single worker task by invoking the SQL agent for the task question.

    Args:
        task (dict): A task dict containing at least `id` and `question`.
        trace (Trace|None): Optional Trace object to record activity.

    Returns:
        dict: Result dict with `task_id`, `question`, and `result` (or error information).
    """

    task_id = task["id"]
    question = task["question"]
    trace.add(
                "action",
                {
                    "worker": worker_name,
                    "purpose": task,
                    "status": "started",
                },
            )
    result = run_sql_agent(
        question,
        trace,
    )
    trace.add(
            "evidence",
            {
                "worker": worker_name,
                "status": "completed",
                "result": result,
            },
        )

    return {
        "task_id": task_id,
        "question": question,
        "result": result,
    }


def run_workers(
    tasks,
    trace=None,
):
    """
    Run multiple worker tasks in parallel using a thread pool and collect results.

    Args:
        tasks (list): A list of task dicts to execute.
        trace (Trace|None): Optional Trace object to record worker-level events.

    Returns:
        list: A list of result dicts returned by each worker.
    """

    results = []

    with ThreadPoolExecutor(
        max_workers=min(
            len(tasks),
            4,
        )
    ) as executor:

        futures = {
            executor.submit(
                run_single_worker,
                task,
                trace,
            ): task
            for task in tasks
        }

        for future in as_completed(
            futures
        ):

            task = futures[future]

            try:

                result = future.result()

            except Exception as exc:

                result = {
                    "task_id": task["id"],
                    "question": task["question"],
                    "error": str(exc),
                }

            results.append(result)

    return results