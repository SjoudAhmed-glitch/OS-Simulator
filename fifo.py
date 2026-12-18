"""Demand paging and FIFO replacement module by Ethar Jehad."""
from collections import deque
import numpy as np
import pandas as pd


def parse_reference_string(text):
    """Accept comma- or space-separated nonnegative integer page IDs."""
    tokens = text.replace(',', ' ').split()
    if not tokens:
        raise ValueError('Enter at least one page number.')
    try:
        pages = [int(token) for token in tokens]
    except ValueError as exc:
        raise ValueError('Pages must be integers separated by commas or spaces.') from exc
    if any(page < 0 for page in pages):
        raise ValueError('Page numbers cannot be negative.')
    return pages


def fifo_page_replacement(reference_string, num_frames):
    """Return detailed demand-paging trace and summary for FIFO.

    FIFO order changes only on a fault, never on a hit.
    """
    if isinstance(reference_string, str):
        reference_string = parse_reference_string(reference_string)
    else:
        reference_string = list(reference_string)
    if not reference_string:
        raise ValueError('Reference string cannot be empty.')
    if not isinstance(num_frames, (int, np.integer)) or isinstance(num_frames, bool) or num_frames <= 0:
        raise ValueError('Number of frames must be a positive integer.')
    if any(not isinstance(page, (int, np.integer)) or isinstance(page, bool) or page < 0 for page in reference_string):
        raise ValueError('Page numbers must be nonnegative integers.')

    frames = [None] * int(num_frames)
    order = deque()  # oldest to newest
    rows = []
    faults = hits = 0
    for step, page in enumerate(reference_string, 1):
        evicted = None
        if page in frames:
            hits += 1
            result = 'Hit'
        else:
            faults += 1
            result = 'Fault'
            if None in frames:
                index = frames.index(None)
            else:
                evicted = order.popleft()
                index = frames.index(evicted)
            frames[index] = page
            order.append(page)
        row = {'Step': step, 'Requested Page': int(page)}
        row.update({f'Frame {i+1}': ('-' if value is None else int(value)) for i, value in enumerate(frames)})
        row.update({'Result': result, 'Evicted Page': '-' if evicted is None else int(evicted),
                    'FIFO Queue (Oldest to Newest)': ' -> '.join(map(str, order))})
        rows.append(row)
    total = len(reference_string)
    return {
        'trace': pd.DataFrame(rows),
        'hits': hits,
        'faults': faults,
        'hit_rate': float(np.round(hits / total * 100, 2)),
        'fault_rate': float(np.round(faults / total * 100, 2)),
        'final_frames': frames.copy(),
        'final_queue': list(order),
    }
