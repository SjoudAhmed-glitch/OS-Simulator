def priority_scheduling(processes):
    remaining = [process.copy() for process in processes]

    current_time = 0
    results = []

    while remaining:
        available = [
            p for p in remaining
            if p["arrival"] <= current_time
        ]

        if not available:
            current_time = min(p["arrival"] for p in remaining)
            continue

        process = min(
            available,
            key=lambda p: (p["priority"], p["arrival"])
        )

        start_time = current_time
        completion = start_time + process["burst"]

        turnaround = completion - process["arrival"]
        waiting = turnaround - process["burst"]

        results.append({
            "pid": process["pid"],
            "start": start_time,
            "completion": completion,
            "turnaround": turnaround,
            "waiting": waiting
        })

        current_time = completion
        remaining.remove(process)

    return results
