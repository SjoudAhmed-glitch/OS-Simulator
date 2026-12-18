
import streamlit as st
from paging import create_page_mapping


# Page configuration
st.set_page_config(
    page_title="Memory Management",
    page_icon="💻",
    layout="wide"
)

st.title("Memory Management - Paging")
st.write("Paging and Page Table Mapping Simulation")

st.divider()

# Sidebar inputs
st.sidebar.header("Memory Settings")

num_pages = st.sidebar.number_input(
    "Number of Pages",
    min_value=1,
    max_value=100,
    value=5,
    step=1
)

num_frames = st.sidebar.number_input(
    "Number of Frames",
    min_value=1,
    max_value=100,
    value=5,
    step=1
)

page_size = st.sidebar.number_input(
    "Page Size",
    min_value=1,
    value=1000,
    step=100
)


# Generate mapping
if st.button("Generate Page Table"):

    # Remove previous results
    st.session_state.pop("mapping_result", None)

    if num_frames < num_pages:

        st.error(
            "Not enough frames! Please enter a number of frames "
            "equal to or greater than the number of pages."
        )

    else:

        result = create_page_mapping(
            num_pages,
            num_frames,
            page_size
        )

        st.session_state["mapping_result"] = result


# Display results only after generating the mapping
if "mapping_result" in st.session_state:

    pages, frames, mapped_frames, page_table = (
        st.session_state["mapping_result"]
    )

    st.success("Page Mapping Generated Successfully!")

    # Memory Overview
    st.subheader("Memory Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Pages", len(pages))
    col2.metric("Total Frames", len(frames))
    col3.metric("Mapped Pages", len(mapped_frames))

    st.divider()

    # Logical Pages
    st.subheader("Logical Pages")
    st.write(pages)

    # Physical Frames
    st.subheader("Physical Frames")

    frame_mapping = {
        int(frame): int(page)
        for page, frame in zip(pages, mapped_frames)
    }

    for frame in frames:

        if int(frame) in frame_mapping:

            st.write(
                f"Frame {frame} → Page {frame_mapping[int(frame)]}"
            )

        else:

            st.write(f"Frame {frame} → Empty / Unused")

    st.divider()

    # Visual Page Mapping
    st.subheader("Visual Page Mapping")

    st.write(
        "Each logical page is mapped to a physical frame."
    )

    for page, frame in zip(pages, mapped_frames):

        col1, col2, col3 = st.columns([2, 1, 2])

        with col1:
            st.info(f"Logical Page {page}")

        with col2:
            st.markdown(
                "<h3 style='text-align: center;'>→</h3>",
                unsafe_allow_html=True
            )

        with col3:
            st.success(f"Physical Frame {frame}")

    st.divider()

    # Page Table
    st.subheader("Page Table")

    st.dataframe(
        page_table,
        use_container_width=True,
        hide_index=True
    )
