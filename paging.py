
import numpy as np
import pandas as pd


def create_page_mapping(num_pages, num_frames, page_size):

    # Create logical pages
    pages = np.arange(num_pages)

    # Create physical frames
    frames = np.arange(num_frames)

    # Shuffle frame numbers to create page mapping
    rng = np.random.default_rng().permutation(frames)[:num_pages]

    # Create page table
    page_table = []

    for i in range(num_pages):
        page_table.append({
            "Page Number": pages[i],
            # pages without a free frame stay on disk (demand paging)
            "Frame Number": int(rng[i]) if i < len(rng) else None,
            "Page Size": page_size,
            "Status": "Mapped" if i < len(rng) else "Not Loaded"
        })

    # Convert page table into a DataFrame
    df = pd.DataFrame(page_table).astype({"Frame Number": "Int64"})

    return pages, frames, rng, df
