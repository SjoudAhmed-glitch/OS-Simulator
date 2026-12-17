
from collections import deque


def round_robin(processes, quantum, return_gantt=False):
    if quantum <= 0:
        raise ValueError("Time Quantum must be greater than zero")

    remaining = [process.copy() for process in processes]

    for process in remaining:
        process["remaining"] = process["burst"]

    remaining.sort(key=lambda p: p["arrival"])

    ready_queue = deque()
    current_time = 0
    index = 0
    results = []
    gantt = []

    while index < len(remaining) or ready_queue:

        if not ready_queue and index < len(remaining):

            next_arrival = remaining[index]["arrival"]

            if current_time < next_arrival:
                gantt.append({
                    "pid": "IDLE",
                    "start": current_time,
                    "end": next_arrival
                })

            current_time = max(
                current_time,
                next_arrival
            )

        while (
            index < len(remaining)
            and remaining[index]["arrival"] <= current_time
        ):
            ready_queue.append(remaining[index])
            index += 1

        if not ready_queue:
            continue

        process = ready_queue.popleft()

        start_time = current_time
        execution_time = min(quantum, process["remaining"])

        current_time += execution_time
        process["remaining"] -= execution_time

        gantt.append({
            "pid": process["pid"],
            "start": start_time,
            "end": current_time
        })

        while (
            index < len(remaining)
            and remaining[index]["arrival"] <= current_time
        ):
            ready_queue.append(remaining[index])
            index += 1

        if process["remaining"] > 0:
            ready_queue.append(process)
        else:
            completion = current_time
            turnaround = completion - process["arrival"]
            waiting = turnaround - process["burst"]

            results.append({
                "pid": process["pid"],
                "start": start_time,
                "completion": completion,
                "turnaround": turnaround,
                "waiting": waiting
            })

    if return_gantt:
        return results, gantt

    return results
