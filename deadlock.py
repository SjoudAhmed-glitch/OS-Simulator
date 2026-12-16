
import numpy as np


def validate_inputs(allocation, maximum, available):
    """Validate all input matrices and vectors."""

    allocation = np.array(allocation, dtype=int)
    maximum = np.array(maximum, dtype=int)
    available = np.array(available, dtype=int)

    if allocation.ndim != 2 or allocation.size == 0:
        raise ValueError("Allocation must be a non-empty 2D matrix.")

    if maximum.shape != allocation.shape:
        raise ValueError("Maximum and Allocation dimensions must match.")

    if available.shape != (allocation.shape[1],):
        raise ValueError("Available vector has an incorrect size.")

    if np.any(allocation < 0):
        raise ValueError("Allocation cannot contain negative values.")

    if np.any(maximum < 0):
        raise ValueError("Maximum cannot contain negative values.")

    if np.any(available < 0):
        raise ValueError("Available resources cannot be negative.")

    if np.any(maximum < allocation):
        raise ValueError("Allocation cannot exceed Maximum.")

    return allocation, maximum, available


def calculate_need(maximum, allocation):
    """Calculate Need Matrix = Maximum - Allocation."""

    allocation = np.array(allocation, dtype=int)
    maximum = np.array(maximum, dtype=int)

    if allocation.ndim != 2 or maximum.shape != allocation.shape:
        raise ValueError("Invalid Allocation or Maximum dimensions.")

    if np.any(allocation < 0) or np.any(maximum < 0):
        raise ValueError("Resource values cannot be negative.")

    if np.any(maximum < allocation):
        raise ValueError("Allocation cannot exceed Maximum.")

    need = maximum - allocation

    return need


def safety_algorithm(allocation, maximum, available):
    """Check whether the system is in a safe state."""

    allocation, maximum, available = validate_inputs(
        allocation, maximum, available
    )

    need = calculate_need(maximum, allocation)

    work = available.copy()

    finished = [False] * len(allocation)

    safe_sequence = []

    while True:

        found = False

        for i in range(len(allocation)):

            if not finished[i] and np.all(need[i] <= work):

                work += allocation[i]

                finished[i] = True

                safe_sequence.append(f"P{i}")

                found = True

        if not found:
            break

    is_safe = all(finished)

    return {
        "need": need,
        "available": available,
        "is_safe": is_safe,
        "safe_sequence": safe_sequence,
        "work": work,
        "finished": finished
    }


def request_resources(process, request, allocation, maximum, available):
    """Check and process a resource request using Banker's Algorithm."""

    allocation, maximum, available = validate_inputs(
        allocation, maximum, available
    )

    if not isinstance(process, (int, np.integer)):
        raise ValueError("Process number must be an integer.")

    if not 0 <= process < len(allocation):
        raise ValueError("Invalid process number.")

    request = np.array(request, dtype=int)

    if request.shape != available.shape:
        raise ValueError("Request vector has an incorrect size.")

    if np.any(request < 0):
        return {
            "accepted": False,
            "reason": "Request cannot contain negative values."
        }

    need = calculate_need(maximum, allocation)

    # Check whether request exceeds remaining Need
    if np.any(request > need[process]):
        return {
            "accepted": False,
            "reason": "Request exceeds the process's remaining Need."
        }

    # Check whether enough resources are Available
    if np.any(request > available):
        return {
            "accepted": False,
            "reason": "Not enough Available resources."
        }

    # Temporarily allocate requested resources
    new_allocation = allocation.copy()
    new_available = available.copy()

    new_allocation[process] += request
    new_available -= request

    # Check the safety of the new system state
    result = safety_algorithm(
        new_allocation,
        maximum,
        new_available
    )

    if result["is_safe"]:

        return {
            "accepted": True,
            "reason": "Request accepted. The system remains SAFE.",
            "allocation": new_allocation,
            "available": new_available,
            "need": result["need"],
            "safe_sequence": result["safe_sequence"]
        }

    return {
        "accepted": False,
        "reason": "Request rejected because it leads to an UNSAFE state.",
        "allocation": allocation,
        "available": available,
        "safe_sequence": result["safe_sequence"]
    }
